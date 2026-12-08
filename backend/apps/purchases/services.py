from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from apps.core.models import SystemSetting
from apps.inventory.models import Product, StockMovement
from apps.inventory.services import record_stock_movement
from apps.purchases.models import Purchase, PurchaseItem, PurchaseReturn, SupplierPayment


@transaction.atomic
def create_purchase_order(*, business, validated_data: dict, user=None) -> Purchase:
    """
    Creates a Purchase Order without increasing stock yet.
    Stock only increases when goods are confirmed received via receive_purchase_goods().
    """
    items_data = validated_data.pop("items", [])
    if not items_data:
        raise ValidationError("At least one product item is required on a purchase order.")

    ref = validated_data["reference_number"].strip()
    if Purchase.objects.filter(business=business, reference_number=ref).exists():
        raise ValidationError(f"Purchase reference '{ref}' already exists.")

    setting = SystemSetting.objects.filter(business=business).first()
    tax_enabled = bool(setting and setting.tax_enabled)
    default_tax_rate = setting.default_tax_rate if setting else Decimal("0.00")

    additional_costs = Decimal(str(validated_data.get("additional_costs", Decimal("0.00"))))
    discount_amount = Decimal(str(validated_data.get("discount_amount", Decimal("0.00"))))
    amount_paid = Decimal(str(validated_data.get("amount_paid", Decimal("0.00"))))

    purchase = Purchase.objects.create(
        business=business,
        branch=validated_data.get("branch") or getattr(user, "branch", None),
        warehouse=validated_data.get("warehouse"),
        reference_number=ref,
        supplier_invoice_number=(validated_data.get("supplier_invoice_number") or "").strip(),
        supplier_name=validated_data["supplier_name"].strip(),
        supplier_phone=(validated_data.get("supplier_phone") or "").strip(),
        purchase_date=validated_data["purchase_date"],
        expected_delivery_date=validated_data.get("expected_delivery_date"),
        payment_method=validated_data.get("payment_method", Purchase.PaymentMethod.CREDIT),
        additional_costs=additional_costs,
        discount_amount=discount_amount,
        amount_paid=amount_paid,
        status=Purchase.Status.PENDING,
        notes=(validated_data.get("notes") or "").strip(),
        created_by=user,
    )

    subtotal = Decimal("0.00")
    total_tax = Decimal("0.00")

    for row in items_data:
        product: Product = row["product"]
        qty_ordered = Decimal(str(row["quantity_ordered"]))
        unit_cost = Decimal(str(row["unit_cost"]))
        line_disc = Decimal(str(row.get("discount_amount", Decimal("0.00"))))

        gross = (qty_ordered * unit_cost) - line_disc
        if gross < Decimal("0.00"):
            raise ValidationError("Line discount cannot exceed item gross cost.")

        line_tax = (
            (gross * (default_tax_rate / Decimal("100.00"))).quantize(Decimal("0.01"))
            if tax_enabled
            else Decimal("0.00")
        )
        line_total = (gross + line_tax).quantize(Decimal("0.01"))

        PurchaseItem.objects.create(
            purchase=purchase,
            product=product,
            quantity_ordered=qty_ordered,
            quantity_received=Decimal("0.00"),
            unit_cost=unit_cost,
            discount_amount=line_disc,
            tax_amount=line_tax,
            line_total=line_total,
        )

        subtotal += gross
        total_tax += line_tax

    total_cost = max(
        Decimal("0.00"),
        (subtotal + total_tax + additional_costs - discount_amount).quantize(Decimal("0.01")),
    )
    outstanding = max(Decimal("0.00"), (total_cost - amount_paid).quantize(Decimal("0.01")))

    purchase.subtotal = subtotal.quantize(Decimal("0.01"))
    purchase.tax_amount = total_tax.quantize(Decimal("0.01"))
    purchase.total_cost = total_cost
    purchase.outstanding_balance = outstanding
    purchase.save(
        update_fields=[
            "subtotal",
            "tax_amount",
            "total_cost",
            "outstanding_balance",
            "updated_at",
        ]
    )

    if amount_paid > Decimal("0.00"):
        SupplierPayment.objects.create(
            business=business,
            purchase=purchase,
            reference_number=f"SPAY-{ref}-01",
            payment_date=purchase.purchase_date,
            amount=amount_paid,
            payment_method=purchase.payment_method,
            notes="Initial payment at purchase order creation",
            paid_by=user,
        )

    return purchase


@transaction.atomic
def receive_purchase_goods(*, purchase_id: int, business, received_items: list[dict], user=None) -> Purchase:
    """
    Confirms receipt of full or partial quantities on a Purchase Order,
    updates product stock and weighted average cost via StockMovement ledger,
    and transitions purchase status to PARTIAL_RECEIVED or RECEIVED.
    """
    purchase = (
        Purchase.objects.select_for_update()
        .prefetch_related("items__product")
        .get(id=purchase_id, business=business)
    )
    if purchase.status == Purchase.Status.CANCELLED:
        raise ValidationError("Cannot receive goods for a cancelled purchase.")
    if purchase.status == Purchase.Status.RECEIVED:
        raise ValidationError("All goods for this purchase order have already been received.")

    items_by_id = {item.id: item for item in purchase.items.all()}
    if not received_items:
        # Receive all remaining ordered quantities
        received_items = [
            {
                "item_id": item.id,
                "quantity_received": item.quantity_ordered - item.quantity_received,
            }
            for item in purchase.items.all()
            if item.quantity_ordered > item.quantity_received
        ]

    any_received = False
    for entry in received_items:
        item = items_by_id.get(entry["item_id"])
        if not item:
            raise ValidationError("Invalid purchase line item referenced during receipt.")

        qty_now = Decimal(str(entry["quantity_received"]))
        if qty_now <= Decimal("0.00"):
            continue
        if item.quantity_received + qty_now > item.quantity_ordered:
            raise ValidationError(
                f"Cannot receive {qty_now} of {item.product.name}; remaining ordered qty is "
                f"{item.quantity_ordered - item.quantity_received}."
            )

        any_received = True
        item.quantity_received = (item.quantity_received + qty_now).quantize(Decimal("0.01"))
        item.save(update_fields=["quantity_received", "updated_at"])

        # Distribute additional purchase costs proportionally if applicable
        extra_per_unit = (
            (purchase.additional_costs / purchase.subtotal) * item.unit_cost
            if purchase.subtotal > Decimal("0.00") and purchase.additional_costs > Decimal("0.00")
            else Decimal("0.00")
        )
        effective_unit_cost = (item.unit_cost + extra_per_unit).quantize(Decimal("0.0001"))

        record_stock_movement(
            business=business,
            product_id=item.product_id,
            movement_type=StockMovement.MovementType.PURCHASE_IN,
            quantity=qty_now,
            reference_number=purchase.reference_number,
            user=user,
            warehouse=purchase.warehouse,
            unit_cost=effective_unit_cost,
            reason=f"Goods received for PO {purchase.reference_number} ({purchase.supplier_name})",
        )

    if not any_received:
        raise ValidationError("No positive receiving quantities were provided.")

    all_done = all(it.quantity_received >= it.quantity_ordered for it in purchase.items.all())
    purchase.status = Purchase.Status.RECEIVED if all_done else Purchase.Status.PARTIAL_RECEIVED
    purchase.save(update_fields=["status", "updated_at"])
    return purchase


@transaction.atomic
def record_supplier_payment(*, business, validated_data: dict, user=None) -> SupplierPayment:
    purchase = Purchase.objects.select_for_update().get(id=validated_data["purchase"].id, business=business)
    if purchase.status == Purchase.Status.CANCELLED:
        raise ValidationError("Cannot record payment against a cancelled purchase.")

    ref = validated_data["reference_number"].strip()
    if SupplierPayment.objects.filter(business=business, reference_number=ref).exists():
        raise ValidationError(f"Supplier payment reference '{ref}' already exists.")

    amount = Decimal(str(validated_data["amount"]))
    if amount <= Decimal("0.00"):
        raise ValidationError("Payment amount must be greater than zero.")
    if amount > purchase.outstanding_balance:
        raise ValidationError(
            f"Payment ({amount}) exceeds outstanding supplier payable ({purchase.outstanding_balance})."
        )

    payment = SupplierPayment.objects.create(
        business=business,
        purchase=purchase,
        reference_number=ref,
        payment_date=validated_data["payment_date"],
        amount=amount,
        payment_method=validated_data.get("payment_method", Purchase.PaymentMethod.BANK_TRANSFER),
        notes=(validated_data.get("notes") or "").strip(),
        paid_by=user,
    )

    purchase.amount_paid = (purchase.amount_paid + amount).quantize(Decimal("0.01"))
    purchase.outstanding_balance = max(
        Decimal("0.00"), (purchase.total_cost - purchase.amount_paid).quantize(Decimal("0.01"))
    )
    purchase.save(update_fields=["amount_paid", "outstanding_balance", "updated_at"])
    return payment


@transaction.atomic
def create_purchase_return(*, business, validated_data: dict, user=None) -> PurchaseReturn:
    purchase = Purchase.objects.select_for_update().get(id=validated_data["purchase"].id, business=business)
    if purchase.status == Purchase.Status.CANCELLED:
        raise ValidationError("Cannot process a return on a cancelled purchase.")

    return_number = validated_data["return_number"].strip()
    if PurchaseReturn.objects.filter(business=business, return_number=return_number).exists():
        raise ValidationError(f"Purchase return number '{return_number}' already exists.")

    product = validated_data["product"]
    qty = Decimal(str(validated_data["quantity"]))
    p_item = purchase.items.filter(product=product).first()
    if not p_item:
        raise ValidationError("Selected product is not part of this purchase order.")
    if qty > p_item.quantity_received:
        raise ValidationError("Cannot return more stock than has been received into inventory.")

    refund_amount = validated_data.get("refund_amount")
    if refund_amount is None:
        refund_amount = (qty * p_item.unit_cost).quantize(Decimal("0.01"))
    else:
        refund_amount = Decimal(str(refund_amount)).quantize(Decimal("0.01"))

    record_stock_movement(
        business=business,
        product_id=product.id,
        movement_type=StockMovement.MovementType.PURCHASE_RETURN_OUT,
        quantity=qty,
        reference_number=return_number,
        user=user,
        warehouse=purchase.warehouse,
        unit_cost=p_item.unit_cost,
        reason=f"Purchase return {return_number} on PO {purchase.reference_number}: {validated_data['reason']}",
    )

    if purchase.outstanding_balance > Decimal("0.00"):
        reduction = min(purchase.outstanding_balance, refund_amount)
        purchase.outstanding_balance = (purchase.outstanding_balance - reduction).quantize(Decimal("0.01"))
        purchase.total_cost = max(Decimal("0.00"), (purchase.total_cost - refund_amount).quantize(Decimal("0.01")))
        purchase.save(update_fields=["outstanding_balance", "total_cost", "updated_at"])

    return PurchaseReturn.objects.create(
        business=business,
        purchase=purchase,
        product=product,
        return_number=return_number,
        return_date=validated_data["return_date"],
        quantity=qty,
        refund_amount=refund_amount,
        reason=validated_data["reason"].strip(),
        processed_by=user,
    )
