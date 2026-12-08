from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from apps.purchases.models import Purchase, PurchaseReturn, SupplierPayment
from apps.purchases.serializers import (
    PurchaseReturnSerializer,
    PurchaseSerializer,
    SupplierPaymentSerializer,
)
from apps.purchases.services import (
    create_purchase_order,
    create_purchase_return,
    receive_purchase_goods,
    record_supplier_payment,
)


class PurchaseViewSet(viewsets.ModelViewSet):
    serializer_class = PurchaseSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["reference_number", "supplier_invoice_number", "supplier_name", "supplier_phone"]
    filterset_fields = ["branch", "warehouse", "payment_method", "status", "purchase_date"]
    ordering_fields = ["purchase_date", "total_cost", "created_at"]

    def get_queryset(self):
        business = getattr(self.request.user, "business", None)
        if not business:
            return Purchase.objects.none()
        qs = Purchase.objects.filter(business=business).select_related(
            "branch", "warehouse", "created_by"
        ).prefetch_related("items__product")
        if self.request.query_params.get("pending_only") == "true":
            qs = qs.filter(status__in=[Purchase.Status.PENDING, Purchase.Status.PARTIAL_RECEIVED])
        return qs

    def create(self, request, *args, **kwargs):
        business = getattr(request.user, "business", None)
        if not business:
            return Response({"detail": "User is not linked to a business."}, status=status.HTTP_400_BAD_REQUEST)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        payload = dict(serializer.validated_data)
        payload["items"] = serializer.validated_data.get("items_input", [])

        try:
            purchase = create_purchase_order(
                business=business,
                validated_data=payload,
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages})

        return Response(self.get_serializer(purchase).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="receive")
    def receive_goods(self, request, pk=None):
        business = getattr(request.user, "business", None)
        purchase = self.get_object()
        received_items = request.data.get("items") or []
        try:
            updated = receive_purchase_goods(
                purchase_id=purchase.id,
                business=business,
                received_items=received_items,
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages})
        return Response(self.get_serializer(updated).data, status=status.HTTP_200_OK)


class SupplierPaymentViewSet(viewsets.ModelViewSet):
    serializer_class = SupplierPaymentSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["reference_number", "purchase__reference_number", "purchase__supplier_name"]
    filterset_fields = ["payment_method", "payment_date", "purchase"]

    def get_queryset(self):
        business = getattr(self.request.user, "business", None)
        if not business:
            return SupplierPayment.objects.none()
        return SupplierPayment.objects.filter(business=business).select_related("purchase", "paid_by")

    def create(self, request, *args, **kwargs):
        business = getattr(request.user, "business", None)
        if not business:
            return Response({"detail": "User is not linked to a business."}, status=status.HTTP_400_BAD_REQUEST)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            payment = record_supplier_payment(
                business=business,
                validated_data=serializer.validated_data,
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages})
        return Response(self.get_serializer(payment).data, status=status.HTTP_201_CREATED)


class PurchaseReturnViewSet(viewsets.ModelViewSet):
    serializer_class = PurchaseReturnSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["return_number", "purchase__reference_number", "product__name"]
    filterset_fields = ["return_date", "purchase", "product"]

    def get_queryset(self):
        business = getattr(self.request.user, "business", None)
        if not business:
            return PurchaseReturn.objects.none()
        return PurchaseReturn.objects.filter(business=business).select_related(
            "purchase", "product", "processed_by"
        )

    def create(self, request, *args, **kwargs):
        business = getattr(request.user, "business", None)
        if not business:
            return Response({"detail": "User is not linked to a business."}, status=status.HTTP_400_BAD_REQUEST)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            ret = create_purchase_return(
                business=business,
                validated_data=serializer.validated_data,
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages})
        return Response(self.get_serializer(ret).data, status=status.HTTP_201_CREATED)
