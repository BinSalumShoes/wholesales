from decimal import Decimal
from django.core.validators import MinValueValidator
from django.db import models


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Business(TimeStampedModel):
    name = models.CharField(max_length=200)
    legal_name = models.CharField(max_length=255, blank=True)
    registration_number = models.CharField(max_length=100, blank=True)
    tin_number = models.CharField(max_length=100, blank=True, verbose_name="TIN")
    vrn_number = models.CharField(max_length=100, blank=True, verbose_name="VRN")
    phone = models.CharField(max_length=30)
    email = models.EmailField()
    address = models.TextField()
    region = models.CharField(max_length=100, default="Dar es Salaam")
    country = models.CharField(max_length=100, default="Tanzania")
    logo = models.ImageField(upload_to="businesses/logos/", blank=True, null=True)
    default_currency = models.CharField(max_length=10, default="TZS")
    timezone = models.CharField(max_length=64, default="Africa/Dar_es_Salaam")
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Businesses"

    def __str__(self) -> str:
        return self.name


class Branch(TimeStampedModel):
    business = models.ForeignKey(
        Business,
        on_delete=models.CASCADE,
        related_name="branches",
    )
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=30)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    region = models.CharField(max_length=100, blank=True)
    is_main = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["-is_main", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["business", "code"],
                name="uq_branch_business_code",
            ),
            models.UniqueConstraint(
                fields=["business", "name"],
                name="uq_branch_business_name",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"


class Warehouse(TimeStampedModel):
    business = models.ForeignKey(
        Business,
        on_delete=models.CASCADE,
        related_name="warehouses",
    )
    branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="warehouses",
    )
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=30)
    location = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["business", "code"],
                name="uq_warehouse_business_code",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"


class SystemSetting(TimeStampedModel):
    business = models.OneToOneField(
        Business,
        on_delete=models.CASCADE,
        related_name="settings",
    )
    currency_code = models.CharField(max_length=10, default="TZS")
    currency_symbol = models.CharField(max_length=15, default="TZS")
    timezone = models.CharField(max_length=64, default="Africa/Dar_es_Salaam")
    tax_enabled = models.BooleanField(default=False)
    tax_name = models.CharField(max_length=50, default="VAT")
    default_tax_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    invoice_prefix = models.CharField(max_length=20, default="INV")
    purchase_prefix = models.CharField(max_length=20, default="PO")
    invoice_footer_note = models.TextField(blank=True)
    low_stock_alert_enabled = models.BooleanField(default=True)
    expiry_alert_days = models.PositiveIntegerField(default=30)
    allow_negative_stock = models.BooleanField(default=False)

    class Meta:
        verbose_name = "System Setting"
        verbose_name_plural = "System Settings"

    def __str__(self) -> str:
        return f"Settings - {self.business.name}"
