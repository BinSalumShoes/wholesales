from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.core.views import (
    BranchViewSet,
    BusinessSettingsView,
    DashboardSummaryView,
    GlobalSearchView,
    WarehouseViewSet,
)

router = DefaultRouter()
router.register("branches", BranchViewSet, basename="branch")
router.register("warehouses", WarehouseViewSet, basename="warehouse")

urlpatterns = [
    path("", include(router.urls)),
    path("settings/", BusinessSettingsView.as_view(), name="business-settings"),
    path("search/", GlobalSearchView.as_view(), name="global-search"),
    path("dashboard/summary/", DashboardSummaryView.as_view(), name="dashboard-summary"),
]
