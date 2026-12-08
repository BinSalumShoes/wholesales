from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from apps.core.models import SystemSetting
from apps.inventory.models import Product, StockMovement
from apps.inventory.services import record_stock_movement
from apps.sales.models import CustomerPayment, Sale, SaleItem, SalesReturn


def _derive_sale_status(grand_total: Decimal, amount_paid: Decimal) -> str:
    if amount_paid <= Decimal("0.00"):
        return Sale.Status.CREDIT
    if amount_paid < grand_total:
        return Sale.Status.PARTIAL
    return Sale.Status.COMPLETED


@transaction.atomic
def create_sale_invoice(*, business, validated_data: dict, user=None) -> Sale:
    """
    Atomically locks products with select_for_update(), validates stock,
    creates Sale & SaleItem records, deducts stock via StockMovement ledger,
    and records initial payment if paid > 0.
    """
    items_data = validated_data.pop("items", [])
    if not items_data:
        raise ValidationError("At least one product item is required on a sale invoice.")

    invoice_number = validated_data["invoice_number"].strip()
    if Sale.objects.filter(business=business, invoice_number=invoice_number).exists():
        raise ValidationError(f"Invoice number '{invoice_number}' already exists for this business.")

    setting = SystemSetting.objects.filter(business=business).first()
    tax_enabled = bool(setting and setting.tax_enabled)
    default_tax_rate = setting.default_tax_rate if setting else Decimal("0.00")

    pricing_tier = validated_data.get("pricing_tier", Sale.PricingTier.WHOLESALE)
    header_discount = Decimal(str(validated_data.get("discount_amount", Decimal("0.00"))))
    amount_paid = Decimal(str(validated_data.get("amount_paid", Decimal("0.00"))))

    # Lock all involved products in deterministic ID order to prevent deadlocks
    sorted_items = sorted(items_data, key=lambda x: x["product"].id)
    locked_products: dict[int, Product] = {}
    for row in sorted_items:
        p = Product.objects.select_for_update().get(id=row["product"].id, business=business)
        locked_products[p.id] = p

    sale = Sale.objects.create(
        business=business,
        branch=validated_data.get("branch") or getattr(user, "branch", None),
        warehouse=validated_data.get("warehouse"),
        invoice_number=invoice_number,
        sale_date=validated_data["sale_date"],
        customer_name=(validated_data.get("customer_name") or "Walk-in Customer").strip(),
        customer_phone=(validated_data.get("customer_phone") or "").strip(),
        pricing_tier=pricing_tier,
        payment_method=validated_data.get("payment_method", Sale.PaymentMethod.CASH),
        discount_amount=header_discount,
        amount_paid=amount_paid,
        notes=(validated_data.get("notes") or "").strip(),
        salesperson=user,
    )

    subtotal = Decimal("0.00")
    total_tax = Decimal("0.00")

    for row in items_data:
        product = locked_products[row["product"].id]
        qty = Decimal(str(row["quantity"]))
        if qty <= Decimal("0.00"):
            raise ValidationError("Item quantity must be greater than zero.")

        explicit_price = row.get("unit_price")
        if explicit_price is not None:
            unit_price = Decimal(str(explicit_price))
        else:
            unit_price = (
                product.wholesale_price
                if pricing_tier == Sale.PricingTier.WHOLESALE
                else product.retail_price
            )

        line_discount = Decimal(str(row.get("discount_amount", Decimal("0.00"))))
        gross_line = (qty * unit_price) - line_discount
        if gross_line < Decimal("0.00"):
            raise ValidationError("Line discount cannot exceed line gross amount.")

        line_tax = (
            (gross_line * (default_tax_rate / Decimal("100.00"))).quantize(Decimal("0.01"))
            if tax_enabled
            else Decimal("0.00")
        )
        line_total = (gross_line + line_tax).quantize(Decimal("0.01"))

        # Deduct stock & write permanent StockMovement ledger entry
        record_stock_movement(
            business=business,
            product_id=product.id,
            movement_type=StockMovement.MovementType.SALE_OUT,
            quantity=qty,
            reference_number=invoice_number,
            user=user,
            warehouse=sale.warehouse,
            unit_cost=product.weighted_avg_cost,
            reason=f"Sale invoice {invoice_number} ({sale.customer_name})",
        )

        SaleItem.objects.create(
            sale=sale,
            product=product,
            quantity=qty,
            unit_price=unit_price,
            cost_price=product.weighted_avg_cost,
            discount_amount=line_discount,
            tax_amount=line_tax,
            line_total=line_total,
        )

        subtotal += gross_line
        total_tax += line_tax

    grand_total = max(Decimal("0.00"), (subtotal + total_tax - header_discount).quantize(Decimal("0.01")))
    outstanding = max(Decimal("0.00"), (grand_total - amount_paid).quantize(Decimal("0.01")))

    sale.subtotal = subtotal.quantize(Decimal("0.01"))
    sale.tax_amount = total_tax.quantize(Decimal("0.01"))
    sale.grand_total = grand_total
    sale.outstanding_balance = outstanding
    sale.status = _derive_sale_status(grand_total, amount_paid)
    sale.save(
        update_fields=[
            "subtotal",
            "tax_amount",
            "grand_total",
            "outstanding_balance",
            "status",
            "updated_at",
        ]
    )

    if amount_paid > Decimal("0.00"):
        CustomerPayment.objects.create(
            business=business,
            sale=sale,
            reference_number=f"PAY-{invoice_number}-01",
            payment_date=sale.sale_date,
            amount=amount_paid,
            payment_method=sale.payment_method,
            notes="Initial payment at sale checkout",
            received_by=user,
        )

    return sale


@transaction.atomic
def record_customer_payment(*, business, validated_data: dict, user=None) -> CustomerPayment:
    sale = Sale.objects.select_for_update().get(id=validated_data["sale"].id, business=business)
    if sale.status == Sale.Status.VOIDED:
        raise ValidationError("Cannot record payment against a voided invoice.")

    ref = validated_data["reference_number"].strip()
    if CustomerPayment.objects.filter(business=business, reference_number=ref).exists():
        raise ValidationError(f"Payment reference '{ref}' already exists.")

    amount = Decimal(str(validated_data["amount"]))
    if amount <= Decimal("0.00"):
        raise ValidationError("Payment amount must be greater than zero.")
    if amount > sale.outstanding_balance:
        raise ValidationError(
            f"Payment ({amount}) exceeds outstanding balance ({sale.outstanding_balance})."
        )

    payment = CustomerPayment.objects.create(
        business=business,
        sale=sale,
        reference_number=ref,
        payment_date=validated_data["payment_date"],
        amount=amount,
        payment_method=validated_data.get("payment_method", Sale.PaymentMethod.CASH),
        notes=(validated_data.get("notes") or "").strip(),
        received_by=user,
    )

    sale.amount_paid = (sale.amount_paid + amount).quantize(Decimal("0.01"))
    sale.outstanding_balance = max(
        Decimal("0.00"), (sale.grand_total - sale.amount_paid).quantize(Decimal("0.01"))
    )
    sale.status = _derive_sale_status(sale.grand_total, sale.amount_paid)
    sale.save(update_fields=["amount_paid", "outstanding_balance", "status", "updated_at"])
    return payment


@transaction.atomic
def create_sales_return(*, business, validated_data: dict, user=None) -> SalesReturn:
    sale = Sale.objects.select_for_update().get(id=validated_data["sale"].id, business=business)
    if sale.status == Sale.Status.VOIDED:
        raise ValidationError("Cannot process a return on a voided sale.")

    return_number = validated_data["return_number"].strip()
    if SalesReturn.objects.filter(business=business, return_number=return_number).exists():
        raise ValidationError(f"Return number '{return_number}' already exists.")

    product = validated_data["product"]
    qty = Decimal(str(validated_data["quantity"]))
    sold_item = sale.items.filter(product=product).first()
    if not sold_item:
        raise ValidationError("Selected product does not belong to this sale invoice.")

    already_returned = (
        SalesReturn.objects.filter(sale=sale, product=product)
        .values_list("quantity", flat=True)
    )
    returned_total = sum((Decimal(str(q)) for q in already_returned), Decimal("0.00"))
    if returned_total + qty > sold_item.quantity:
        raise ValidationError(
            f"Return quantity ({qty}) exceeds remaining sold quantity ({sold_item.quantity - returned_total})."
        )

    refund_amount = validated_data.get("refund_amount")
    if refund_amount is None:
        refund_amount = (qty * sold_item.unit_price).quantize(Decimal("0.01"))
    else:
        refund_amount = Decimal(str(refund_amount)).quantize(Decimal("0.01"))

    # Restore stock & record SALE_RETURN_IN movement
    record_stock_movement(
        business=business,
        product_id=product.id,
        movement_type=StockMovement.MovementType.SALE_RETURN_IN,
        quantity=qty,
        reference_number=return_number,
        user=user,
        warehouse=sale.warehouse,
        unit_cost=sold_item.cost_price,
        reason=f"Sales return {return_number} from invoice {sale.invoice_number}: {validated_data['reason']}",
    )

    # Adjust invoice balance if credit/partial unpaid balance exists
    if sale.outstanding_balance > Decimal("0.00"):
        reduction = min(sale.outstanding_balance, refund_amount)
        sale.outstanding_balance = (sale.outstanding_balance - reduction).quantize(Decimal("0.01"))
        sale.grand_total = max(Decimal("0.00"), (sale.grand_total - refund_amount).quantize(Decimal("0.01")))
        sale.status = _derive_sale_status(sale.grand_total, sale.amount_paid)
        sale.save(update_fields=["outstanding_balance", "grand_total", "status", "updated_at"])

    return SalesReturn.objects.create(
        business=business,
        sale=sale,
        product=product,
        return_number=return_number,
        return_date=validated_data["return_date"],
        quantity=qty,
        refund_amount=refund_amount,
        reason=validated_data["reason"].strip(),
        processed_by=user,
    )


@transaction.atomic
def void_sale_invoice(*, sale_id: int, business, reason: str, user=None) -> Sale:
    sale = Sale.objects.select_for_update().prefetch_related("items").get(id=sale_id, business=business)
    if sale.status == Sale.Status.VOIDED:
        raise ValidationError("Sale invoice is already voided.")
    if not reason or not reason.strip():
        raise ValidationError("A void reason is required.")

    for item in sale.items.all():
        record_stock_movement(
            business=business,
            product_id=item.product_id,
            movement_type=StockMovement.MovementType.SALE_RETURN_IN,
            quantity=item.quantity,
            reference_number=f"VOID-{sale.invoice_number}",
            user=user,
            warehouse=sale.warehouse,
            unit_cost=item.cost_price,
            reason=f"Voided invoice {sale.invoice_number}: {reason.strip()}",
        )

    sale.status = Sale.Status.VOIDED
    sale.outstanding_balance = Decimal("0.00")
    sale.void_reason = reason.strip()
    sale.voided_at = timezone.now()
    sale.voided_by = user
    sale.save(
        update_fields=[
            "status",
            "outstanding_balance",
            "void_reason",
            "voided_at",
            "voided_by",
            "updated_at",
        ]
    )
    return sale
