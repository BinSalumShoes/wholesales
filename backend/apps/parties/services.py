from decimal import Decimal
from django.db.models import Q, Sum
from django.db.models.functions import Coalesce
from apps.parties.models import Customer, Supplier
from apps.purchases.models import Purchase
from apps.sales.models import Sale


def _customer_sale_filter(customer: Customer) -> Q:
    q = Q(customer_name__iexact=customer.name.strip())
    if customer.phone and customer.phone.strip():
        q = q | Q(customer_phone=customer.phone.strip())
    return q


def get_customer_metrics(*, customer: Customer) -> dict:
    zero = Decimal("0.00")
    sales_qs = Sale.objects.filter(business=customer.business).filter(
        _customer_sale_filter(customer)
    ).exclude(status=Sale.Status.VOIDED)

    agg = sales_qs.aggregate(
        total_billed=Coalesce(Sum("grand_total"), zero),
        total_paid=Coalesce(Sum("amount_paid"), zero),
        invoice_balance=Coalesce(Sum("outstanding_balance"), zero),
    )

    outstanding_receivable = (
        customer.opening_balance + agg["invoice_balance"]
    ).quantize(Decimal("0.01"))
    available_credit = max(
        zero, (customer.credit_limit - outstanding_receivable).quantize(Decimal("0.01"))
    )

    return {
        "total_billed": f"{agg['total_billed']:.2f}",
        "total_paid": f"{agg['total_paid']:.2f}",
        "outstanding_balance": f"{outstanding_receivable:.2f}",
        "available_credit": f"{available_credit:.2f}",
        "invoice_count": sales_qs.count(),
    }


def get_customer_statement(*, customer: Customer) -> dict:
    sales_qs = (
        Sale.objects.filter(business=customer.business)
        .filter(_customer_sale_filter(customer))
        .exclude(status=Sale.Status.VOIDED)
        .order_by("sale_date", "id")
    )

    entries: list[dict] = []
    running = customer.opening_balance

    if customer.opening_balance > Decimal("0.00"):
        entries.append({
            "date": customer.created_at.date().isoformat(),
            "reference": f"OPN-{customer.customer_code}",
            "description": "Opening receivable balance",
            "debit": f"{customer.opening_balance:.2f}",
            "credit": "0.00",
            "balance": f"{running:.2f}",
        })

    for s in sales_qs:
        running = (running + s.grand_total).quantize(Decimal("0.01"))
        entries.append({
            "date": s.sale_date.isoformat(),
            "reference": s.invoice_number,
            "description": f"Sale Invoice ({s.pricing_tier})",
            "debit": f"{s.grand_total:.2f}",
            "credit": "0.00",
            "balance": f"{running:.2f}",
        })
        if s.amount_paid > Decimal("0.00"):
            running = (running - s.amount_paid).quantize(Decimal("0.01"))
            entries.append({
                "date": s.sale_date.isoformat(),
                "reference": f"PAY-{s.invoice_number}",
                "description": f"Payment ({s.payment_method.replace('_', ' ')})",
                "debit": "0.00",
                "credit": f"{s.amount_paid:.2f}",
                "balance": f"{running:.2f}",
            })

    return {
        "customer_id": customer.id,
        "customer_name": customer.name,
        "credit_limit": f"{customer.credit_limit:.2f}",
        "closing_balance": f"{running:.2f}",
        "entries": entries,
    }


def _supplier_purchase_filter(supplier: Supplier) -> Q:
    q = Q(supplier_name__iexact=supplier.name.strip())
    if supplier.phone and supplier.phone.strip():
        q = q | Q(supplier_phone=supplier.phone.strip())
    return q


def get_supplier_metrics(*, supplier: Supplier) -> dict:
    zero = Decimal("0.00")
    purch_qs = Purchase.objects.filter(business=supplier.business).filter(
        _supplier_purchase_filter(supplier)
    ).exclude(status=Purchase.Status.CANCELLED)

    agg = purch_qs.aggregate(
        total_purchased=Coalesce(Sum("total_cost"), zero),
        total_paid=Coalesce(Sum("amount_paid"), zero),
        po_balance=Coalesce(Sum("outstanding_balance"), zero),
    )

    outstanding_payable = (
        supplier.opening_balance + agg["po_balance"]
    ).quantize(Decimal("0.01"))

    return {
        "total_purchased": f"{agg['total_purchased']:.2f}",
        "total_paid": f"{agg['total_paid']:.2f}",
        "outstanding_balance": f"{outstanding_payable:.2f}",
        "order_count": purch_qs.count(),
    }


def get_supplier_statement(*, supplier: Supplier) -> dict:
    purch_qs = (
        Purchase.objects.filter(business=supplier.business)
        .filter(_supplier_purchase_filter(supplier))
        .exclude(status=Purchase.Status.CANCELLED)
        .order_by("purchase_date", "id")
    )

    entries: list[dict] = []
    running = supplier.opening_balance

    if supplier.opening_balance > Decimal("0.00"):
        entries.append({
            "date": supplier.created_at.date().isoformat(),
            "reference": f"OPN-{supplier.supplier_code}",
            "description": "Opening payable balance",
            "debit": "0.00",
            "credit": f"{supplier.opening_balance:.2f}",
            "balance": f"{running:.2f}",
        })

    for p in purch_qs:
        running = (running + p.total_cost).quantize(Decimal("0.01"))
        entries.append({
            "date": p.purchase_date.isoformat(),
            "reference": p.reference_number,
            "description": f"Purchase Order ({p.status.replace('_', ' ')})",
            "debit": "0.00",
            "credit": f"{p.total_cost:.2f}",
            "balance": f"{running:.2f}",
        })
        if p.amount_paid > Decimal("0.00"):
            running = (running - p.amount_paid).quantize(Decimal("0.01"))
            entries.append({
                "date": p.purchase_date.isoformat(),
                "reference": f"SPAY-{p.reference_number}",
                "description": f"Supplier Payment ({p.payment_method.replace('_', ' ')})",
                "debit": f"{p.amount_paid:.2f}",
                "credit": "0.00",
                "balance": f"{running:.2f}",
            })

    return {
        "supplier_id": supplier.id,
        "supplier_name": supplier.name,
        "payment_terms_days": supplier.payment_terms_days,
        "closing_balance": f"{running:.2f}",
        "entries": entries,
    }
