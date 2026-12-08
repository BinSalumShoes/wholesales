from datetime import timedelta
from decimal import Decimal
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import F, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.inventory.models import (
    Category,
    Product,
    StockAdjustment,
    StockMovement,
    StockTransfer,
    Unit,
)
from apps.inventory.serializers import (
    CategorySerializer,
    ProductSerializer,
    StockAdjustmentSerializer,
    StockMovementSerializer,
    StockTransferSerializer,
    UnitSerializer,
)
from apps.inventory.services import create_stock_adjustment, create_stock_transfer


class BusinessScopedMixin:
    permission_classes = [IsAuthenticated]

    def get_business(self):
        return getattr(self.request.user, "business", None)

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["business"] = self.get_business()
        return ctx


class CategoryViewSet(BusinessScopedMixin, viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    search_fields = ["name", "description"]
    filterset_fields = ["is_active"]

    def get_queryset(self):
        business = self.get_business()
        if not business:
            return Category.objects.none()
        return Category.objects.filter(business=business)

    def perform_create(self, serializer):
        serializer.save(business=self.get_business())


class UnitViewSet(BusinessScopedMixin, viewsets.ModelViewSet):
    serializer_class = UnitSerializer
    search_fields = ["name", "short_name"]
    filterset_fields = ["is_active"]

    def get_queryset(self):
        business = self.get_business()
        if not business:
            return Unit.objects.none()
        return Unit.objects.filter(business=business)

    def perform_create(self, serializer):
        serializer.save(business=self.get_business())


class ProductViewSet(BusinessScopedMixin, viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    search_fields = ["name", "sku", "barcode", "brand", "product_code"]
    filterset_fields = ["category", "brand", "status", "is_active"]
    ordering_fields = ["name", "current_stock", "wholesale_price", "retail_price", "created_at"]

    def get_queryset(self):
        business = self.get_business()
        if not business:
            return Product.objects.none()
        qs = Product.objects.filter(business=business).select_related("category", "unit")
        if self.request.query_params.get("low_stock") == "true":
            qs = qs.filter(current_stock__lte=F("min_stock_level"))
        if self.request.query_params.get("expiring_soon") == "true":
            today = timezone.localdate()
            cutoff = today + timedelta(days=30)
            qs = qs.filter(expiry_date__isnull=False, expiry_date__lte=cutoff)
        return qs

    def destroy(self, request, *args, **kwargs):
        product = self.get_object()
        has_history = StockMovement.objects.filter(product=product).exists()
        if has_history:
            product.is_active = False
            product.status = Product.Status.DISCONTINUED
            product.save(update_fields=["is_active", "status", "updated_at"])
            return Response(
                {"detail": "Product has movement history; deactivated instead of deleted."},
                status=status.HTTP_200_OK,
            )
        return super().destroy(request, *args, **kwargs)

    @action(detail=False, methods=["get"], url_path="lookup-barcode")
    def lookup_barcode(self, request):
        code = (request.query_params.get("code") or "").strip()
        if not code:
            return Response({"detail": "Barcode or SKU code is required."}, status=status.HTTP_400_BAD_REQUEST)
        product = self.get_queryset().filter(barcode__iexact=code).first() or self.get_queryset().filter(sku__iexact=code).first()
        if not product:
            return Response({"detail": "Product not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(ProductSerializer(product, context=self.get_serializer_context()).data)


class StockMovementViewSet(BusinessScopedMixin, viewsets.ReadOnlyModelViewSet):
    """Permanent read-only stock movement ledger."""

    serializer_class = StockMovementSerializer
    search_fields = ["reference_number", "product__name", "product__sku", "reason"]
    filterset_fields = ["product", "warehouse", "movement_type"]

    def get_queryset(self):
        business = self.get_business()
        if not business:
            return StockMovement.objects.none()
        return StockMovement.objects.filter(business=business).select_related(
            "product", "warehouse", "created_by"
        )


class StockAdjustmentViewSet(BusinessScopedMixin, viewsets.ModelViewSet):
    serializer_class = StockAdjustmentSerializer
    search_fields = ["reference_number", "product__name", "product__sku", "reason"]
    filterset_fields = ["product", "warehouse", "adjustment_type"]

    def get_queryset(self):
        business = self.get_business()
        if not business:
            return StockAdjustment.objects.none()
        return StockAdjustment.objects.filter(business=business).select_related(
            "product", "warehouse", "created_by"
        )

    def perform_create(self, serializer):
        try:
            instance = create_stock_adjustment(
                business=self.get_business(),
                validated_data=serializer.validated_data,
                user=self.request.user,
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages})
        serializer.instance = instance


class StockTransferViewSet(BusinessScopedMixin, viewsets.ModelViewSet):
    serializer_class = StockTransferSerializer
    search_fields = ["reference_number", "product__name", "product__sku", "notes"]
    filterset_fields = ["product", "source_warehouse", "destination_warehouse", "status"]

    def get_queryset(self):
        business = self.get_business()
        if not business:
            return StockTransfer.objects.none()
        return StockTransfer.objects.filter(business=business).select_related(
            "product",
            "source_branch",
            "destination_branch",
            "source_warehouse",
            "destination_warehouse",
            "created_by",
        )

    def perform_create(self, serializer):
        try:
            instance = create_stock_transfer(
                business=self.get_business(),
                validated_data=serializer.validated_data,
                user=self.request.user,
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages})
        serializer.instance = instance


class InventorySummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        business = getattr(request.user, "business", None)
        if not business:
            return Response({"detail": "No business linked."}, status=status.HTTP_400_BAD_REQUEST)

        zero = Decimal("0.00")
        qs = Product.objects.filter(business=business, is_active=True)
        total_products = qs.count()
        low_stock_count = qs.filter(current_stock__lte=F("min_stock_level")).count()
        out_of_stock_count = qs.filter(current_stock__lte=zero).count()

        today = timezone.localdate()
        near_expiry_count = qs.filter(
            expiry_date__isnull=False,
            expiry_date__lte=today + timedelta(days=30),
        ).count()

        valuation = qs.aggregate(
            cost_val=Coalesce(Sum(F("current_stock") * F("weighted_avg_cost")), zero),
            wholesale_val=Coalesce(Sum(F("current_stock") * F("wholesale_price")), zero),
            retail_val=Coalesce(Sum(F("current_stock") * F("retail_price")), zero),
        )

        return Response({
            "total_products": total_products,
            "low_stock_count": low_stock_count,
            "out_of_stock_count": out_of_stock_count,
            "near_expiry_count": near_expiry_count,
            "valuation_at_cost": f"{valuation['cost_val']:.2f}",
            "valuation_at_wholesale": f"{valuation['wholesale_val']:.2f}",
            "valuation_at_retail": f"{valuation['retail_val']:.2f}",
        })
