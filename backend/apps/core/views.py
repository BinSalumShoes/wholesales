from datetime import datetime, timedelta
from decimal import Decimal
from django.apps import apps
from django.db.models import F, Q, Sum
from django.db.models.functions import Coalesce, TruncDate, TruncMonth, TruncWeek
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.core.models import Branch, SystemSetting, Warehouse
from apps.core.serializers import BranchSerializer, SystemSettingSerializer, WarehouseSerializer


def _get_user_business(user):
    if getattr(user, "business_id", None):
        return user.business
    return None


class BranchViewSet(viewsets.ModelViewSet):
    serializer_class = BranchSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["name", "code", "region"]
    filterset_fields = ["is_active", "is_main"]

    def get_queryset(self):
        business = _get_user_business(self.request.user)
        if not business:
            return Branch.objects.none()
        return Branch.objects.filter(business=business)

    def perform_create(self, serializer):
        serializer.save(business=_get_user_business(self.request.user))


class WarehouseViewSet(viewsets.ModelViewSet):
    serializer_class = WarehouseSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["name", "code", "location"]
    filterset_fields = ["branch", "is_active"]

    def get_queryset(self):
        business = _get_user_business(self.request.user)
        if not business:
            return Warehouse.objects.none()
        return Warehouse.objects.filter(business=business).select_related("branch")

    def perform_create(self, serializer):
        serializer.save(business=_get_user_business(self.request.user))


class BusinessSettingsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        business = _get_user_business(request.user)
        if not business:
            return Response({"detail": "No business linked to user."}, status=status.HTTP_404_NOT_FOUND)
        setting, _ = SystemSetting.objects.get_or_create(business=business)
        return Response(SystemSettingSerializer(setting).data)

    def patch(self, request):
        business = _get_user_business(request.user)
        if not business:
            return Response({"detail": "No business linked to user."}, status=status.HTTP_404_NOT_FOUND)
        setting, _ = SystemSetting.objects.get_or_create(business=business)
        serializer = SystemSettingSerializer(setting, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class GlobalSearchView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        q = (request.query_params.get("q") or "").strip()
        business = _get_user_business(request.user)
        if not business or len(q) < 2:
            return Response({"results": []})

        results = []
        for branch in Branch.objects.filter(business=business).filter(
            Q(name__icontains=q) | Q(code__icontains=q)
        )[:5]:
            results.append({
                "type": "Branch",
                "id": branch.id,
                "title": branch.name,
                "subtitle": branch.code,
                "href": "/settings",
            })

        if apps.is_installed("apps.inventory"):
            Product = apps.get_model("inventory", "Product")
            for p in Product.objects.filter(business=business).filter(
                Q(name__icontains=q) | Q(sku__icontains=q) | Q(barcode__icontains=q)
            )[:8]:
                results.append({
                    "type": "Product",
                    "id": p.id,
                    "title": p.name,
                    "subtitle": f"SKU: {p.sku} · Stock: {p.current_stock}",
                    "href": "/inventory",
                })

        if apps.is_installed("apps.partners"):
            Customer = apps.get_model("partners", "Customer")
            for c in Customer.objects.filter(business=business).filter(
                Q(name__icontains=q) | Q(business_name__icontains=q) | Q(phone__icontains=q)
            )[:5]:
                results.append({
                    "type": "Customer",
                    "id": c.id,
                    "title": c.business_name or c.name,
                    "subtitle": c.phone,
                    "href": "/customers",
                })

        return Response({"results": results})


class DashboardSummaryView(APIView):
    """
    Aggregates real database metrics for KPI cards, charts, and recent activity tables.
    Gracefully returns zeroed metrics for modules whose tables are added in subsequent phases.
    """

    permission_classes = [IsAuthenticated]

    def _parse_dates(self, request):
        now = timezone.localtime(timezone.now())
        today = now.date()
        start_str = request.query_params.get("start_date")
        end_str = request.query_params.get("end_date")
        try:
            start_date = datetime.strptime(start_str, "%Y-%m-%d").date() if start_str else today.replace(day=1)
        except ValueError:
            start_date = today.replace(day=1)
        try:
            end_date = datetime.strptime(end_str, "%Y-%m-%d").date() if end_str else today
        except ValueError:
            end_date = today
        return today, start_date, end_date

    def get(self, request):
        business = _get_user_business(request.user)
        if not business:
            return Response({"detail": "User is not assigned to a business."}, status=status.HTTP_400_BAD_REQUEST)

        today, start_date, end_date = self._parse_dates(request)
        branch_id = request.query_params.get("branch")
        period = request.query_params.get("period", "daily")  # daily | weekly | monthly

        zero = Decimal("0.00")
        kpis = {
            "total_sales_today": str(zero),
            "total_sales_month": str(zero),
            "total_purchases": str(zero),
            "gross_profit": str(zero),
            "net_profit": str(zero),
            "total_expenses": str(zero),
            "total_inventory_value": str(zero),
            "number_of_products": 0,
            "low_stock_products": 0,
            "outstanding_customer_debts": str(zero),
            "outstanding_supplier_payables": str(zero),
        }

        charts = {
            "sales_trends": [],
            "purchases_vs_sales": [],
            "profit_and_expense": [],
            "top_selling_products": [],
            "best_performing_categories": [],
            "stock_movement_analysis": [],
        }

        tables = {
            "recent_sales": [],
            "recent_purchases": [],
            "recent_expenses": [],
            "low_stock_products": [],
            "latest_customer_payments": [],
        }

        # 1. Inventory metrics (populated once apps.inventory is active in Phase 3)
        if apps.is_installed("apps.inventory"):
            Product = apps.get_model("inventory", "Product")
            StockMovement = apps.get_model("inventory", "StockMovement")
            products_qs = Product.objects.filter(business=business, is_active=True)

            kpis["number_of_products"] = products_qs.count()
            inv_val = products_qs.aggregate(
                val=Coalesce(Sum(F("current_stock") * F("weighted_avg_cost")), zero)
            )["val"]
            kpis["total_inventory_value"] = f"{inv_val:.2f}"

            low_qs = products_qs.filter(current_stock__lte=F("min_stock_level")).select_related("category")
            kpis["low_stock_products"] = low_qs.count()
            tables["low_stock_products"] = [
                {
                    "id": p.id,
                    "sku": p.sku,
                    "name": p.name,
                    "category": p.category.name if p.category else "Uncategorized",
                    "current_stock": str(p.current_stock),
                    "min_stock_level": str(p.min_stock_level),
                }
                for p in low_qs.order_by("current_stock")[:10]
            ]

            mv_qs = StockMovement.objects.filter(
                business=business,
                created_at__date__gte=start_date,
                created_at__date__lte=end_date,
            )
            if branch_id:
                mv_qs = mv_qs.filter(warehouse__branch_id=branch_id)
            mv_grouped = (
                mv_qs.annotate(day=TruncDate("created_at"))
                .values("day")
                .annotate(
                    stock_in=Coalesce(Sum("quantity_in"), zero),
                    stock_out=Coalesce(Sum("quantity_out"), zero),
                )
                .order_by("day")
            )
            charts["stock_movement_analysis"] = [
                {
                    "date": str(row["day"]),
                    "stock_in": float(row["stock_in"]),
                    "stock_out": float(row["stock_out"]),
                }
                for row in mv_grouped
            ]

        # 2. Sales & COGS metrics (populated once apps.sales is active in Phase 4)
        total_sales_period = zero
        total_cogs_period = zero
        if apps.is_installed("apps.sales"):
            Sale = apps.get_model("sales", "Sale")
            SaleItem = apps.get_model("sales", "SaleItem")
            CustomerPayment = apps.get_model("sales", "CustomerPayment")

            sales_base = Sale.objects.filter(business=business).exclude(status="voided")
            if branch_id:
                sales_base = sales_base.filter(branch_id=branch_id)

            sales_today = sales_base.filter(sale_date=today).aggregate(
                total=Coalesce(Sum("grand_total"), zero)
            )["total"]
            month_start = today.replace(day=1)
            sales_month = sales_base.filter(sale_date__gte=month_start, sale_date__lte=today).aggregate(
                total=Coalesce(Sum("grand_total"), zero)
            )["total"]

            period_sales_qs = sales_base.filter(sale_date__gte=start_date, sale_date__lte=end_date)
            total_sales_period = period_sales_qs.aggregate(
                total=Coalesce(Sum("grand_total"), zero)
            )["total"]

            kpis["total_sales_today"] = f"{sales_today:.2f}"
            kpis["total_sales_month"] = f"{sales_month:.2f}"

            trunc_fn = TruncDate("sale_date")
            if period == "weekly":
                trunc_fn = TruncWeek("sale_date")
            elif period == "monthly":
                trunc_fn = TruncMonth("sale_date")

            trend_rows = (
                period_sales_qs.annotate(bucket=trunc_fn)
                .values("bucket")
                .annotate(sales=Coalesce(Sum("grand_total"), zero))
                .order_by("bucket")
            )
            charts["sales_trends"] = [
                {"label": str(r["bucket"]), "sales": float(r["sales"])} for r in trend_rows
            ]

            items_qs = SaleItem.objects.filter(
                sale__in=period_sales_qs
            ).select_related("product", "product__category")
            total_cogs_period = items_qs.aggregate(
                cogs=Coalesce(Sum(F("quantity") * F("cost_price")), zero)
            )["cogs"]

            top_products = (
                items_qs.values("product__id", "product__name", "product__sku")
                .annotate(
                    qty_sold=Coalesce(Sum("quantity"), zero),
                    revenue=Coalesce(Sum("line_total"), zero),
                )
                .order_by("-revenue")[:10]
            )
            charts["top_selling_products"] = [
                {
                    "name": row["product__name"],
                    "sku": row["product__sku"],
                    "quantity": float(row["qty_sold"]),
                    "revenue": float(row["revenue"]),
                }
                for row in top_products
            ]

            top_cats = (
                items_qs.values("product__category__name")
                .annotate(revenue=Coalesce(Sum("line_total"), zero))
                .order_by("-revenue")[:8]
            )
            charts["best_performing_categories"] = [
                {
                    "category": row["product__category__name"] or "Uncategorized",
                    "revenue": float(row["revenue"]),
                }
                for row in top_cats
            ]

            tables["recent_sales"] = [
                {
                    "id": s.id,
                    "invoice_number": s.invoice_number,
                    "customer": s.customer.name if s.customer else "Walk-in Customer",
                    "sale_date": str(s.sale_date),
                    "grand_total": str(s.grand_total),
                    "amount_paid": str(s.amount_paid),
                    "status": s.status,
                }
                for s in sales_base.select_related("customer").order_by("-created_at")[:8]
            ]

            pay_qs = CustomerPayment.objects.filter(business=business).select_related("customer", "sale")
            if branch_id:
                pay_qs = pay_qs.filter(sale__branch_id=branch_id)
            tables["latest_customer_payments"] = [
                {
                    "id": p.id,
                    "reference": p.reference_number,
                    "customer": p.customer.name if p.customer else "Walk-in",
                    "payment_date": str(p.payment_date),
                    "method": p.payment_method,
                    "amount": str(p.amount),
                }
                for p in pay_qs.order_by("-created_at")[:8]
            ]

        # 3. Purchases metrics (populated once apps.purchases is active in Phase 5)
        total_purchases_period = zero
        if apps.is_installed("apps.purchases"):
            Purchase = apps.get_model("purchases", "Purchase")
            purch_base = Purchase.objects.filter(business=business).exclude(status="cancelled")
            if branch_id:
                purch_base = purch_base.filter(branch_id=branch_id)

            period_purch = purch_base.filter(purchase_date__gte=start_date, purchase_date__lte=end_date)
            total_purchases_period = period_purch.aggregate(
                total=Coalesce(Sum("total_cost"), zero)
            )["total"]
            kpis["total_purchases"] = f"{total_purchases_period:.2f}"

            tables["recent_purchases"] = [
                {
                    "id": p.id,
                    "reference_number": p.reference_number,
                    "supplier": p.supplier.name if p.supplier else "N/A",
                    "purchase_date": str(p.purchase_date),
                    "total_cost": str(p.total_cost),
                    "status": p.status,
                }
                for p in purch_base.select_related("supplier").order_by("-created_at")[:8]
            ]

        # 4. Expenses metrics (populated once apps.expenses is active in Phase 6)
        total_expenses_period = zero
        if apps.is_installed("apps.expenses"):
            Expense = apps.get_model("expenses", "Expense")
            exp_base = Expense.objects.filter(business=business, status="approved")
            if branch_id:
                exp_base = exp_base.filter(branch_id=branch_id)

            period_exp = exp_base.filter(expense_date__gte=start_date, expense_date__lte=end_date)
            total_expenses_period = period_exp.aggregate(
                total=Coalesce(Sum("amount"), zero)
            )["total"]
            kpis["total_expenses"] = f"{total_expenses_period:.2f}"

            tables["recent_expenses"] = [
                {
                    "id": e.id,
                    "expense_code": e.expense_code,
                    "category": e.category.name if e.category else "General",
                    "expense_date": str(e.expense_date),
                    "amount": str(e.amount),
                    "status": e.status,
                }
                for e in Expense.objects.filter(business=business).select_related("category").order_by("-created_at")[:8]
            ]

        # 5. Customer Debts & Supplier Payables (populated once apps.partners is active in Phase 7)
        if apps.is_installed("apps.partners"):
            Customer = apps.get_model("partners", "Customer")
            Supplier = apps.get_model("partners", "Supplier")
            debts = Customer.objects.filter(business=business, current_balance__gt=0).aggregate(
                total=Coalesce(Sum("current_balance"), zero)
            )["total"]
            payables = Supplier.objects.filter(business=business, current_balance__gt=0).aggregate(
                total=Coalesce(Sum("current_balance"), zero)
            )["total"]
            kpis["outstanding_customer_debts"] = f"{debts:.2f}"
            kpis["outstanding_supplier_payables"] = f"{payables:.2f}"

        gross_profit = total_sales_period - total_cogs_period
        net_profit = gross_profit - total_expenses_period
        kpis["gross_profit"] = f"{gross_profit:.2f}"
        kpis["net_profit"] = f"{net_profit:.2f}"

        charts["purchases_vs_sales"] = [
            {
                "period": f"{start_date} to {end_date}",
                "sales": float(total_sales_period),
                "purchases": float(total_purchases_period),
            }
        ]
        charts["profit_and_expense"] = [
            {"name": "Gross Profit", "value": float(gross_profit)},
            {"name": "Operating Expenses", "value": float(total_expenses_period)},
            {"name": "Net Profit", "value": float(net_profit)},
        ]

        branches = list(
            Branch.objects.filter(business=business, is_active=True).values("id", "name", "code")
        )

        return Response(
            {
                "currency": business.default_currency,
                "timezone": business.timezone,
                "filters": {
                    "start_date": str(start_date),
                    "end_date": str(end_date),
                    "branch": branch_id,
                    "period": period,
                },
                "branches": branches,
                "kpis": kpis,
                "charts": charts,
                "tables": tables,
            },
            status=status.HTTP_200_OK,
        )
