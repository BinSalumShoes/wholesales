from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.inventory.views import (
    CategoryViewSet,
    InventorySummaryView,
    ProductViewSet,
    StockAdjustmentViewSet,
    StockMovementViewSet,
    StockTransferViewSet,
    UnitViewSet,
)

router = DefaultRouter()
router.register("categories", CategoryViewSet, basename="category")
router.register("units", UnitViewSet, basename="unit")
router.register("products", ProductViewSet, basename="product")
router.register("movements", StockMovementViewSet, basename="stock-movement")
router.register("adjustments", StockAdjustmentViewSet, basename="stock-adjustment")
router.register("transfers", StockTransferViewSet, basename="stock-transfer")

urlpatterns = [
    path("", include(router.urls)),
    path("summary/", InventorySummaryView.as_view(), name="inventory-summary"),
]
