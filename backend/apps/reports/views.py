import csv
from django.http import HttpResponse
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.reports.services import (
    build_inventory_report,
    build_profit_and_loss,
    build_purchase_report,
    build_sales_report,
    parse_date_range,
)


def _get_business(request):
    return getattr(request.user, "business", None)


class SalesReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        business = _get_business(request)
        if not business:
            return Response({"detail": "No business linked."}, status=status.HTTP_400_BAD_REQUEST)
        start_date, end_date = parse_date_range(
            request.query_params.get("start_date"),
            request.query_params.get("end_date"),
        )
        data = build_sales_report(business=business, start_date=start_date, end_date=end_date)
        if request.query_params.get("export") == "csv":
            resp = HttpResponse(content_type="text/csv")
            resp["Content-Disposition"] = f'attachment; filename="sales_report_{start_date}_{end_date}.csv"'
            writer = csv.writer(resp)
            writer.writerow(["Invoice", "Date", "Customer", "Tier", "Payment", "Total", "Paid", "Balance", "Status"])
            for r in data["rows"]:
                writer.writerow([
                    r["invoice_number"], r["sale_date"], r["customer_name"],
                    r["pricing_tier"], r["payment_method"], r["grand_total"],
                    r["amount_paid"], r["outstanding_balance"], r["status"],
                ])
            return resp
        return Response(data)


class InventoryReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        business = _get_business(request)
        if not business:
            return Response({"detail": "No business linked."}, status=status.HTTP_400_BAD_REQUEST)
        data = build_inventory_report(business=business)
        if request.query_params.get("export") == "csv":
            resp = HttpResponse(content_type="text/csv")
            resp["Content-Disposition"] = 'attachment; filename="inventory_valuation_report.csv"'
            writer = csv.writer(resp)
            writer.writerow(["SKU", "Name", "Category", "Stock", "WAC", "Stock Value", "Wholesale", "Retail"])
            for r in data["rows"]:
                writer.writerow([
                    r["sku"], r["name"], r["category"], r["current_stock"],
                    r["weighted_avg_cost"], r["stock_value"], r["wholesale_price"], r["retail_price"],
                ])
            return resp
        return Response(data)


class PurchaseReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        business = _get_business(request)
        if not business:
            return Response({"detail": "No business linked."}, status=status.HTTP_400_BAD_REQUEST)
        start_date, end_date = parse_date_range(
            request.query_params.get("start_date"),
            request.query_params.get("end_date"),
        )
        data = build_purchase_report(business=business, start_date=start_date, end_date=end_date)
        if request.query_params.get("export") == "csv":
            resp = HttpResponse(content_type="text/csv")
            resp["Content-Disposition"] = f'attachment; filename="purchase_report_{start_date}_{end_date}.csv"'
            writer = csv.writer(resp)
            writer.writerow(["PO Ref", "Date", "Supplier", "Status", "Total Cost", "Paid", "Balance"])
            for r in data["rows"]:
                writer.writerow([
                    r["reference_number"], r["purchase_date"], r["supplier_name"],
                    r["status"], r["total_cost"], r["amount_paid"], r["outstanding_balance"],
                ])
            return resp
        return Response(data)


class ProfitAndLossReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        business = _get_business(request)
        if not business:
            return Response({"detail": "No business linked."}, status=status.HTTP_400_BAD_REQUEST)
        start_date, end_date = parse_date_range(
            request.query_params.get("start_date"),
            request.query_params.get("end_date"),
        )
        return Response(
            build_profit_and_loss(business=business, start_date=start_date, end_date=end_date)
        )
