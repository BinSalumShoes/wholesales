from datetime import date, timedelta
from decimal import Decimal
from django.db.models import F, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone
from apps.expenses.models import Expense
from apps.inventory.models import Product
from apps.purchases.models import Purchase
from apps.sales.models import Sale, SaleItem


def parse_date_range(start_str: str | None, end_str: str | None) -> tuple[date, date]:
    today = timezone.localdate()
    default_start = today.replace(day=1)
    start_date = date.fromisoformat(start_str) if start_str else default_start
    end_date = date.fromisoformat(end_str) if end_str else today
    if start_date > end_date:
        start_date, end_date = end_date, start_date
    return start_date, end_date


def build_sales_report(*, business, start_date: date, end_date: date) -> dict:
    zero = Decimal("0.00")
    qs = Sale.objects.filter(
        business=business,
        sale_date__gte=start_date,
        sale_date__lte=end_date,
    ).exclude(status=Sale.Status.VOIDED)

    totals = qs.aggregate(
        invoice_count=Coalesce(Sum(Decimal("1")), zero),
        gross_sales=Coalesce(Sum("grand_total"), zero),
        total_paid=Coalesce(Sum("amount_paid"), zero),
        outstanding_credit=Coalesce(Sum("outstanding_balance"), zero),
        total_discount=Coalesce(Sum("discount_amount"), zero),
    )

    by_tier = list(
        qs.values("pricing_tier").annotate(
            total=Coalesce(Sum("grand_total"), zero),
        )
    )
    by_payment = list(
        qs.values("payment_method").annotate(
            total=Coalesce(Sum("amount_paid"), zero),
        )
    )

    rows = [
        {
            "invoice_number": s.invoice_number,
            "sale_date": s.sale_date.isoformat(),
            "customer_name": s.customer_name,
            "pricing_tier": s.pricing_tier,
            "payment_method": s.payment_method,
            "grand_total": f"{s.grand_total:.2f}",
            "amount_paid": f"{s.amount_paid:.2f}",
            "outstanding_balance": f"{s.outstanding_balance:.2f}",
            "status": s.status,
        }
        for s in qs.order_by("-sale_date", "-id")[:200]
    ]

    return {
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "total_invoices": qs.count(),
        "gross_sales": f"{totals['gross_sales']:.2f}",
        "total_paid": f"{totals['total_paid']:.2f}",
        "outstanding_credit": f"{totals['outstanding_credit']:.2f}",
        "total_discount": f"{totals['total_discount']:.2f}",
        "by_pricing_tier": [
            {"pricing_tier": r["pricing_tier"], "total": f"{r['total']:.2f}"} for r in by_tier
        ],
        "by_payment_method": [
            {"payment_method": r["payment_method"], "total": f"{r['total']:.2f}"} for r in by_payment
        ],
        "rows": rows,
    }


def build_inventory_report(*, business) -> dict:
    zero = Decimal("0.00")
    today = timezone.localdate()
    exp_cutoff = today + timedelta(days=30)

    qs = Product.objects.filter(business=business, is_active=True).select_related("category", "unit")
    agg = qs.aggregate(
        cost_value=Coalesce(Sum(F("current_stock") * F("weighted_avg_cost")), zero),
        wholesale_value=Coalesce(Sum(F("current_stock") * F("wholesale_price")), zero),
        retail_value=Coalesce(Sum(F("current_stock") * F("retail_price")), zero),
    )

    low_stock_items = qs.filter(current_stock__lte=F("min_stock_level")).count()
    expiring_items = qs.filter(expiry_date__isnull=False, expiry_date__lte=exp_cutoff).count()

    rows = [
        {
            "sku": p.sku,
            "name": p.name,
            "category": p.category.name if p.category else "-",
            "unit": p.unit.short_name if p.unit else "",
            "current_stock": f"{p.current_stock:.2f}",
            "min_stock_level": f"{p.min_stock_level:.2f}",
            "weighted_avg_cost": f"{p.weighted_avg_cost:.2f}",
            "stock_value": f"{(p.current_stock * p.weighted_avg_cost):.2f}",
            "wholesale_price": f"{p.wholesale_price:.2f}",
            "retail_price": f"{p.retail_price:.2f}",
            "expiry_date": p.expiry_date.isoformat() if p.expiry_date else None,
        }
        for p in qs.order_by("name")[:300]
    ]

    return {
        "total_products": qs.count(),
        "low_stock_items": low_stock_items,
        "expiring_within_30_days": expiring_items,
        "valuation_at_cost": f"{agg['cost_value']:.2f}",
        "valuation_at_wholesale": f"{agg['wholesale_value']:.2f}",
        "valuation_at_retail": f"{agg['retail_value']:.2f}",
        "rows": rows,
    }


def build_purchase_report(*, business, start_date: date, end_date: date) -> dict:
    zero = Decimal("0.00")
    qs = Purchase.objects.filter(
        business=business,
        purchase_date__gte=start_date,
        purchase_date__lte=end_date,
    ).exclude(status=Purchase.Status.CANCELLED)

    agg = qs.aggregate(
        total_cost=Coalesce(Sum("total_cost"), zero),
        total_paid=Coalesce(Sum("amount_paid"), zero),
        outstanding_payable=Coalesce(Sum("outstanding_balance"), zero),
    )

    rows = [
        {
            "reference_number": p.reference_number,
            "purchase_date": p.purchase_date.isoformat(),
            "supplier_name": p.supplier_name,
            "status": p.status,
            "total_cost": f"{p.total_cost:.2f}",
            "amount_paid": f"{p.amount_paid:.2f}",
            "outstanding_balance": f"{p.outstanding_balance:.2f}",
        }
        for p in qs.order_by("-purchase_date", "-id")[:200]
    ]

    return {
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "total_orders": qs.count(),
        "total_purchase_cost": f"{agg['total_cost']:.2f}",
        "total_paid": f"{agg['total_paid']:.2f}",
        "outstanding_payable": f"{agg['outstanding_payable']:.2f}",
        "rows": rows,
    }


def build_profit_and_loss(*, business, start_date: date, end_date: date) -> dict:
    zero = Decimal("0.00")

    sales_qs = Sale.objects.filter(
        business=business,
        sale_date__gte=start_date,
        sale_date__lte=end_date,
    ).exclude(status=Sale.Status.VOIDED)

    revenue = sales_qs.aggregate(
        rev=Coalesce(Sum("grand_total"), zero),
        disc=Coalesce(Sum("discount_amount"), zero),
    )
    gross_revenue = revenue["rev"]

    # Cost of Goods Sold (COGS) computed from sold line items' cost_price * quantity
    sold_items = SaleItem.objects.filter(sale__in=sales_qs)
    cogs = sum(
        (Decimal(str(it.quantity)) * Decimal(str(it.cost_price)) for it in sold_items),
        zero,
    ).quantize(Decimal("0.01"))

    gross_profit = (gross_revenue - cogs).quantize(Decimal("0.01"))

    operating_expenses = Expense.objects.filter(
        business=business,
        expense_date__gte=start_date,
        expense_date__lte=end_date,
        approval_status=Expense.ApprovalStatus.APPROVED,
    ).aggregate(exp=Coalesce(Sum("amount"), zero))["exp"].quantize(Decimal("0.01"))

    net_profit = (gross_profit - operating_expenses).quantize(Decimal("0.01"))
    gross_margin_pct = (
        ((gross_profit / gross_revenue) * Decimal("100.00")).quantize(Decimal("0.01"))
        if gross_revenue > zero
        else zero
    )
    net_margin_pct = (
        ((net_profit / gross_revenue) * Decimal("100.00")).quantize(Decimal("0.01"))
        if gross_revenue > zero
        else zero
    )

    return {
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "gross_revenue": f"{gross_revenue:.2f}",
        "discounts_given": f"{revenue['disc']:.2f}",
        "cost_of_goods_sold": f"{cogs:.2f}",
        "gross_profit": f"{gross_profit:.2f}",
        "gross_margin_percent": f"{gross_margin_pct:.2f}",
        "operating_expenses": f"{operating_expenses:.2f}",
        "net_profit": f"{net_profit:.2f}",
        "net_margin_percent": f"{net_margin_pct:.2f}",
    }
