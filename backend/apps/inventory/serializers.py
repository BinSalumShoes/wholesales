from decimal import Decimal
from django.db import transaction
from rest_framework import serializers
from apps.inventory.models import (
    Category,
    Product,
    StockAdjustment,
    StockMovement,
    StockTransfer,
    Unit,
)
from apps.inventory.services import record_stock_movement


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "business", "name", "description", "is_active", "created_at"]
        read_only_fields = ["business", "created_at"]


class UnitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Unit
        fields = ["id", "business", "name", "short_name", "is_active", "created_at"]
        read_only_fields = ["business", "created_at"]


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True, default=None)
    unit_short_name = serializers.CharField(source="unit.short_name", read_only=True, default=None)
    opening_stock = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        write_only=True,
        required=False,
        default=Decimal("0.00"),
    )
    stock_value = serializers.SerializerMethodField()
    is_low_stock = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id",
            "business",
            "product_code",
            "name",
            "sku",
            "barcode",
            "category",
            "category_name",
            "unit",
            "unit_short_name",
            "brand",
            "description",
            "purchase_price",
            "wholesale_price",
            "retail_price",
            "weighted_avg_cost",
            "min_stock_level",
            "current_stock",
            "opening_stock",
            "stock_value",
            "is_low_stock",
            "expiry_date",
            "image",
            "status",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["business", "current_stock", "weighted_avg_cost", "created_at", "updated_at"]

    def get_stock_value(self, obj: Product) -> str:
        val = obj.current_stock * obj.weighted_avg_cost
        return f"{val:.2f}"

    def get_is_low_stock(self, obj: Product) -> bool:
        return obj.current_stock <= obj.min_stock_level

    @transaction.atomic
    def create(self, validated_data: dict) -> Product:
        opening_qty = validated_data.pop("opening_stock", Decimal("0.00"))
        business = self.context["business"]
        user = self.context["request"].user

        initial_cost = validated_data.get("purchase_price", Decimal("0.00"))
        product = Product.objects.create(
            business=business,
            current_stock=Decimal("0.00"),
            weighted_avg_cost=initial_cost.quantize(Decimal("0.0001")),
            **validated_data,
        )

        if opening_qty and Decimal(str(opening_qty)) > Decimal("0.00"):
            record_stock_movement(
                business=business,
                product_id=product.id,
                movement_type=StockMovement.MovementType.OPENING_STOCK,
                quantity=Decimal(str(opening_qty)),
                reference_number=f"OPN-{product.sku}",
                user=user,
                unit_cost=initial_cost,
                reason="Initial opening stock on product registration",
            )
            product.refresh_from_db()

        return product


class StockMovementSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True, default=None)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True, default=None)

    class Meta:
        model = StockMovement
        fields = [
            "id",
            "product",
            "product_name",
            "product_sku",
            "warehouse",
            "warehouse_name",
            "movement_type",
            "quantity_in",
            "quantity_out",
            "previous_balance",
            "new_balance",
            "unit_cost",
            "reference_number",
            "reason",
            "created_by",
            "created_by_name",
            "created_at",
        ]


class StockAdjustmentSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True, default=None)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True, default=None)

    class Meta:
        model = StockAdjustment
        fields = [
            "id",
            "product",
            "product_name",
            "product_sku",
            "warehouse",
            "warehouse_name",
            "adjustment_type",
            "quantity",
            "reference_number",
            "reason",
            "created_by",
            "created_by_name",
            "created_at",
        ]
        read_only_fields = ["created_by", "created_at"]


class StockTransferSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    source_warehouse_name = serializers.CharField(source="source_warehouse.name", read_only=True)
    destination_warehouse_name = serializers.CharField(source="destination_warehouse.name", read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True, default=None)

    class Meta:
        model = StockTransfer
        fields = [
            "id",
            "product",
            "product_name",
            "product_sku",
            "source_branch",
            "destination_branch",
            "source_warehouse",
            "source_warehouse_name",
            "destination_warehouse",
            "destination_warehouse_name",
            "quantity",
            "reference_number",
            "notes",
            "status",
            "created_by",
            "created_by_name",
            "created_at",
        ]
        read_only_fields = ["status", "created_by", "created_at"]
