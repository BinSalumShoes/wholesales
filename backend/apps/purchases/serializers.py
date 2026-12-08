from decimal import Decimal
from rest_framework import serializers
from apps.inventory.models import Product
from apps.purchases.models import Purchase, PurchaseItem, PurchaseReturn, SupplierPayment


class PurchaseItemInputSerializer(serializers.Serializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.all())
    quantity_ordered = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0.01"))
    unit_cost = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0.00"))
    discount_amount = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=Decimal("0.00"), required=False, default=Decimal("0.00")
    )


class PurchaseItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)

    class Meta:
        model = PurchaseItem
        fields = [
            "id",
            "product",
            "product_name",
            "product_sku",
            "quantity_ordered",
            "quantity_received",
            "unit_cost",
            "discount_amount",
            "tax_amount",
            "line_total",
        ]


class PurchaseSerializer(serializers.ModelSerializer):
    items = PurchaseItemSerializer(many=True, read_only=True)
    items_input = PurchaseItemInputSerializer(many=True, write_only=True, required=False)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True, default=None)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True, default=None)

    class Meta:
        model = Purchase
        fields = [
            "id",
            "business",
            "branch",
            "warehouse",
            "warehouse_name",
            "reference_number",
            "supplier_invoice_number",
            "supplier_name",
            "supplier_phone",
            "purchase_date",
            "expected_delivery_date",
            "payment_method",
            "subtotal",
            "additional_costs",
            "discount_amount",
            "tax_amount",
            "total_cost",
            "amount_paid",
            "outstanding_balance",
            "status",
            "notes",
            "created_by",
            "created_by_name",
            "items",
            "items_input",
            "created_at",
        ]
        read_only_fields = [
            "business",
            "subtotal",
            "tax_amount",
            "total_cost",
            "outstanding_balance",
            "status",
            "created_by",
            "created_at",
        ]


class SupplierPaymentSerializer(serializers.ModelSerializer):
    purchase_reference = serializers.CharField(source="purchase.reference_number", read_only=True)
    supplier_name = serializers.CharField(source="purchase.supplier_name", read_only=True)
    paid_by_name = serializers.CharField(source="paid_by.full_name", read_only=True, default=None)

    class Meta:
        model = SupplierPayment
        fields = [
            "id",
            "purchase",
            "purchase_reference",
            "supplier_name",
            "reference_number",
            "payment_date",
            "amount",
            "payment_method",
            "notes",
            "paid_by",
            "paid_by_name",
            "created_at",
        ]
        read_only_fields = ["paid_by", "created_at"]


class PurchaseReturnSerializer(serializers.ModelSerializer):
    purchase_reference = serializers.CharField(source="purchase.reference_number", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    processed_by_name = serializers.CharField(source="processed_by.full_name", read_only=True, default=None)

    class Meta:
        model = PurchaseReturn
        fields = [
            "id",
            "purchase",
            "purchase_reference",
            "product",
            "product_name",
            "return_number",
            "return_date",
            "quantity",
            "refund_amount",
            "reason",
            "processed_by",
            "processed_by_name",
            "created_at",
        ]
        read_only_fields = ["processed_by", "created_at"]
