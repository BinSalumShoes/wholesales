from decimal import Decimal
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from apps.core.models import Branch, Business, TimeStampedModel, Warehouse


class Category(TimeStampedModel):
    business = models.ForeignKey(
        Business,
        on_delete=models.CASCADE,
        related_name="categories",
    )
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Categories"
        constraints = [
            models.UniqueConstraint(
                fields=["business", "name"],
                name="uq_category_business_name",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class Unit(TimeStampedModel):
    business = models.ForeignKey(
        Business,
        on_delete=models.CASCADE,
        related_name="units",
    )
    name = models.CharField(max_length=80)
    short_name = models.CharField(max_length=20)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["business", "short_name"],
                name="uq_unit_business_short",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.short_name})"


class Product(TimeStampedModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"
        DISCONTINUED = "discontinued", "Discontinued"

    business = models.ForeignKey(
        Business,
        on_delete=models.CASCADE,
        related_name="products",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
    )
    unit = models.ForeignKey(
        Unit,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="products",
    )
    product_code = models.CharField(max_length=60, db_index=True)
    name = models.CharField(max_length=220, db_index=True)
    sku = models.CharField(max_length=100, db_index=True)
    barcode = models.CharField(max_length=120, blank=True, null=True, db_index=True)
    brand = models.CharField(max_length=120, blank=True, db_index=True)
    description = models.TextField(blank=True)

    purchase_price = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    wholesale_price = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    retail_price = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    weighted_avg_cost = models.DecimalField(
        max_digits=14,
        decimal_places=4,
        default=Decimal("0.0000"),
        validators=[MinValueValidator(Decimal("0.0000"))],
    )

    min_stock_level = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    current_stock = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    expiry_date = models.DateField(null=True, blank=True, db_index=True)
    image = models.ImageField(upload_to="products/", blank=True, null=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["business", "sku"],
                name="uq_product_business_sku",
            ),
            models.UniqueConstraint(
                fields=["business", "product_code"],
                name="uq_product_business_code",
            ),
        ]
        indexes = [
            models.Index(fields=["business", "barcode"]),
            models.Index(fields=["business", "expiry_date"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} [{self.sku}]"


class StockMovement(TimeStampedModel):
    class MovementType(models.TextChoices):
        OPENING_STOCK = "opening_stock", "Opening Stock"
        PURCHASE_IN = "purchase_in", "Purchase In"
        SALE_OUT = "sale_out", "Sale Out"
        SALE_RETURN_IN = "sale_return_in", "Sale Return In"
        PURCHASE_RETURN_OUT = "purchase_return_out", "Purchase Return Out"
        ADJUSTMENT_IN = "adjustment_in", "Adjustment In"
        ADJUSTMENT_OUT = "adjustment_out", "Adjustment Out"
        TRANSFER_IN = "transfer_in", "Transfer In"
        TRANSFER_OUT = "transfer_out", "Transfer Out"

    business = models.ForeignKey(
        Business,
        on_delete=models.CASCADE,
        related_name="stock_movements",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="stock_movements",
    )
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_movements",
    )
    movement_type = models.CharField(max_length=30, choices=MovementType.choices, db_index=True)
    quantity_in = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    quantity_out = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    previous_balance = models.DecimalField(max_digits=14, decimal_places=2)
    new_balance = models.DecimalField(max_digits=14, decimal_places=2)
    unit_cost = models.DecimalField(
        max_digits=14,
        decimal_places=4,
        default=Decimal("0.0000"),
    )
    reference_number = models.CharField(max_length=100, db_index=True)
    reason = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_movements",
    )

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["business", "product", "created_at"]),
            models.Index(fields=["business", "reference_number"]),
        ]

    def __str__(self) -> str:
        return f"{self.reference_number} · {self.product.sku} ({self.movement_type})"


class StockAdjustment(TimeStampedModel):
    class AdjustmentType(models.TextChoices):
        INCREASE = "increase", "Increase Stock"
        DECREASE = "decrease", "Decrease Stock"
        DAMAGED = "damaged", "Damaged / Spoilage"
        EXPIRED = "expired", "Expired Stock Write-off"

    business = models.ForeignKey(
        Business,
        on_delete=models.CASCADE,
        related_name="stock_adjustments",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="stock_adjustments",
    )
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_adjustments",
    )
    adjustment_type = models.CharField(max_length=20, choices=AdjustmentType.choices)
    quantity = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    reference_number = models.CharField(max_length=100, db_index=True)
    reason = models.TextField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_adjustments",
    )

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["business", "reference_number"],
                name="uq_adjustment_business_ref",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.reference_number} - {self.product.sku}"


class StockTransfer(TimeStampedModel):
    class Status(models.TextChoices):
        COMPLETED = "completed", "Completed"

    business = models.ForeignKey(
        Business,
        on_delete=models.CASCADE,
        related_name="stock_transfers",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="stock_transfers",
    )
    source_branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="outgoing_transfers",
    )
    destination_branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="incoming_transfers",
    )
    source_warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="outgoing_warehouse_transfers",
    )
    destination_warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="incoming_warehouse_transfers",
    )
    quantity = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    reference_number = models.CharField(max_length=100, db_index=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.COMPLETED)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_transfers",
    )

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["business", "reference_number"],
                name="uq_transfer_business_ref",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.reference_number} · {self.quantity} {self.product.sku}"
