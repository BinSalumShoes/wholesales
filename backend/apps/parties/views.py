from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from apps.parties.models import Customer, Supplier
from apps.parties.serializers import CustomerSerializer, SupplierSerializer
from apps.parties.services import get_customer_statement, get_supplier_statement


class CustomerViewSet(viewsets.ModelViewSet):
    serializer_class = CustomerSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["customer_code", "name", "phone", "email"]
    filterset_fields = ["preferred_tier", "is_active"]
    ordering_fields = ["name", "credit_limit", "created_at"]

    def get_queryset(self):
        business = getattr(self.request.user, "business", None)
        if not business:
            return Customer.objects.none()
        return Customer.objects.filter(business=business)

    def perform_create(self, serializer):
        serializer.save(business=getattr(self.request.user, "business", None))

    @action(detail=True, methods=["get"], url_path="statement")
    def statement(self, request, pk=None):
        customer = self.get_object()
        return Response(get_customer_statement(customer=customer))


class SupplierViewSet(viewsets.ModelViewSet):
    serializer_class = SupplierSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["supplier_code", "name", "contact_person", "phone", "email"]
    filterset_fields = ["is_active"]
    ordering_fields = ["name", "payment_terms_days", "created_at"]

    def get_queryset(self):
        business = getattr(self.request.user, "business", None)
        if not business:
            return Supplier.objects.none()
        return Supplier.objects.filter(business=business)

    def perform_create(self, serializer):
        serializer.save(business=getattr(self.request.user, "business", None))

    @action(detail=True, methods=["get"], url_path="statement")
    def statement(self, request, pk=None):
        supplier = self.get_object()
        return Response(get_supplier_statement(supplier=supplier))
