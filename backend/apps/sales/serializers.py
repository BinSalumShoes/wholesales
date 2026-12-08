from decimal import Decimal
from rest_framework import serializers
from apps.inventory.models import Product
from apps.sales.models import CustomerPayment, Sale, SaleItem, SalesReturn


class SaleItemInputSerializer(serializers.Serializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.all())
    quantity = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0.01"))
    unit_price = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=Decimal("0.00"), required=False, allow_null=True
    )
    discount_amount = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=Decimal("0.00"), required=False, default=Decimal("0.00")
    )


class SaleItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)

    class Meta:
        model = SaleItem
        fields = [
            "id",
            "product",
            "product_name",
            "product_sku",
            "quantity",
            "unit_price",
            "cost_price",
            "discount_amount",
            "tax_amount",
            "line_total",
        ]


class SaleSerializer(serializers.ModelSerializer):
    items = SaleItemSerializer(many=True, read_only=True)
    items_input = SaleItemInputSerializer(many=True, write_only=True, required=False)
    salesperson_name = serializers.CharField(source="salesperson.full_name", read_only=True, default=None)
    branch_name = serializers.CharField(source="branch.name", read_only=True, default=None)

    class Meta:
        model = Sale
        fields = [
            "id",
            "business",
            "branch",
            "branch_name",
            "warehouse",
            "invoice_number",
            "sale_date",
            "customer_name",
            "customer_phone",
            "pricing_tier",
            "payment_method",
            "subtotal",
            "discount_amount",
            "tax_amount",
            "grand_total",
            "amount_paid",
            "outstanding_balance",
            "status",
            "notes",
            "void_reason",
            "salesperson",
            "salesperson_name",
            "items",
            "items_input",
            "created_at",
        ]
        read_only_fields = [
            "business",
            "subtotal",
            "tax_amount",
            "grand_total",
            "outstanding_balance",
            "status",
            "void_reason",
            "salesperson",
            "created_at",
        ]


class CustomerPaymentSerializer(serializers.ModelSerializer):
    invoice_number = serializers.CharField(source="sale.invoice_number", read_only=True)
    customer_name = serializers.CharField(source="sale.customer_name", read_only=True)
    received_by_name = serializers.CharField(source="received_by.full_name", read_only=True, default=None)

    class Meta:
        model = CustomerPayment
        fields = [
            "id",
            "sale",
            "invoice_number",
            "customer_name",
            "reference_number",
            "payment_date",
            "amount",
            "payment_method",
            "notes",
            "received_by",
            "received_by_name",
            "created_at",
        ]
        read_only_fields = ["received_by", "created_at"]


class SalesReturnSerializer(serializers.ModelSerializer):
    invoice_number = serializers.CharField(source="sale.invoice_number", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    processed_by_name = serializers.CharField(source="processed_by.full_name", read_only=True, default=None)

    class Meta:
        model = SalesReturn
        fields = [
            "id",
            "sale",
            "invoice_number",
            "product",
            "product_name",
            "product_sku",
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
