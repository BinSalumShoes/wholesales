from django.urls import path
from apps.reports.views import (
    InventoryReportView,
    ProfitAndLossReportView,
    PurchaseReportView,
    SalesReportView,
)

urlpatterns = [
    path("sales/", SalesReportView.as_view(), name="report-sales"),
    path("inventory/", InventoryReportView.as_view(), name="report-inventory"),
    path("purchases/", PurchaseReportView.as_view(), name="report-purchases"),
    path("profit-and-loss/", ProfitAndLossReportView.as_view(), name="report-pnl"),
]
