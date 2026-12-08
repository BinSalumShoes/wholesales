from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from apps.sales.models import CustomerPayment, Sale, SalesReturn
from apps.sales.serializers import (
    CustomerPaymentSerializer,
    SaleSerializer,
    SalesReturnSerializer,
)
from apps.sales.services import (
    create_sale_invoice,
    create_sales_return,
    record_customer_payment,
    void_sale_invoice,
)


class SaleViewSet(viewsets.ModelViewSet):
    serializer_class = SaleSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["invoice_number", "customer_name", "customer_phone"]
    filterset_fields = ["branch", "warehouse", "pricing_tier", "payment_method", "status", "sale_date"]
    ordering_fields = ["sale_date", "grand_total", "created_at"]

    def get_queryset(self):
        business = getattr(self.request.user, "business", None)
        if not business:
            return Sale.objects.none()
        qs = Sale.objects.filter(business=business).select_related(
            "branch", "warehouse", "salesperson"
        ).prefetch_related("items__product")
        if self.request.query_params.get("unpaid_only") == "true":
            qs = qs.filter(outstanding_balance__gt=0).exclude(status=Sale.Status.VOIDED)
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
            sale = create_sale_invoice(
                business=business,
                validated_data=payload,
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages})

        out = self.get_serializer(sale)
        return Response(out.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="void")
    def void_invoice(self, request, pk=None):
        business = getattr(request.user, "business", None)
        sale = self.get_object()
        reason = (request.data.get("reason") or "").strip()
        try:
            updated = void_sale_invoice(
                sale_id=sale.id,
                business=business,
                reason=reason,
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages})
        return Response(self.get_serializer(updated).data, status=status.HTTP_200_OK)


class CustomerPaymentViewSet(viewsets.ModelViewSet):
    serializer_class = CustomerPaymentSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["reference_number", "sale__invoice_number", "sale__customer_name"]
    filterset_fields = ["payment_method", "payment_date", "sale"]

    def get_queryset(self):
        business = getattr(self.request.user, "business", None)
        if not business:
            return CustomerPayment.objects.none()
        return CustomerPayment.objects.filter(business=business).select_related("sale", "received_by")

    def create(self, request, *args, **kwargs):
        business = getattr(request.user, "business", None)
        if not business:
            return Response({"detail": "User is not linked to a business."}, status=status.HTTP_400_BAD_REQUEST)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            payment = record_customer_payment(
                business=business,
                validated_data=serializer.validated_data,
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages})
        return Response(self.get_serializer(payment).data, status=status.HTTP_201_CREATED)


class SalesReturnViewSet(viewsets.ModelViewSet):
    serializer_class = SalesReturnSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["return_number", "sale__invoice_number", "product__name", "product__sku"]
    filterset_fields = ["return_date", "sale", "product"]

    def get_queryset(self):
        business = getattr(self.request.user, "business", None)
        if not business:
            return SalesReturn.objects.none()
        return SalesReturn.objects.filter(business=business).select_related(
            "sale", "product", "processed_by"
        )

    def create(self, request, *args, **kwargs):
        business = getattr(request.user, "business", None)
        if not business:
            return Response({"detail": "User is not linked to a business."}, status=status.HTTP_400_BAD_REQUEST)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            ret = create_sales_return(
                business=business,
                validated_data=serializer.validated_data,
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages})
        return Response(self.get_serializer(ret).data, status=status.HTTP_201_CREATED)
