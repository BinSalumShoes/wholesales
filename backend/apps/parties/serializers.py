from rest_framework import serializers
from apps.parties.models import Customer, Supplier
from apps.parties.services import get_customer_metrics, get_supplier_metrics


class CustomerSerializer(serializers.ModelSerializer):
    metrics = serializers.SerializerMethodField()

    class Meta:
        model = Customer
        fields = [
            "id",
            "business",
            "customer_code",
            "name",
            "phone",
            "email",
            "address",
            "tax_id",
            "preferred_tier",
            "credit_limit",
            "opening_balance",
            "notes",
            "is_active",
            "metrics",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["business", "created_at", "updated_at"]

    def get_metrics(self, obj: Customer) -> dict:
        return get_customer_metrics(customer=obj)


class SupplierSerializer(serializers.ModelSerializer):
    metrics = serializers.SerializerMethodField()

    class Meta:
        model = Supplier
        fields = [
            "id",
            "business",
            "supplier_code",
            "name",
            "contact_person",
            "phone",
            "email",
            "address",
            "tax_id",
            "payment_terms_days",
            "credit_limit",
            "opening_balance",
            "notes",
            "is_active",
            "metrics",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["business", "created_at", "updated_at"]

    def get_metrics(self, obj: Supplier) -> dict:
        return get_supplier_metrics(supplier=obj)
