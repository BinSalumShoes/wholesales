from django.conf import settings
from django.db import models
from apps.core.models import Business, TimeStampedModel


class RoleCode(models.TextChoices):
    SUPER_ADMIN = "super_admin", "Super Admin"
    BUSINESS_OWNER = "business_owner", "Business Owner"
    BRANCH_MANAGER = "branch_manager", "Branch Manager"
    SALES_REP = "sales_rep", "Sales Representative"
    WAREHOUSE_STAFF = "warehouse_staff", "Warehouse Staff"
    ACCOUNTANT = "accountant", "Accountant"
    AUDITOR = "auditor", "Auditor"
    CASHIER = "cashier", "Cashier"


class RolePermission(TimeStampedModel):
    """
    Configurable permissions per business and role across ERP modules.
    """

    business = models.ForeignKey(
        Business,
        on_delete=models.CASCADE,
        related_name="role_permissions",
    )
    role_code = models.CharField(max_length=30, choices=RoleCode.choices, db_index=True)
    module_name = models.CharField(max_length=60, db_index=True)
    can_view = models.BooleanField(default=True)
    can_create = models.BooleanField(default=False)
    can_edit = models.BooleanField(default=False)
    can_delete = models.BooleanField(default=False)
    can_approve = models.BooleanField(default=False)
    can_export = models.BooleanField(default=False)

    class Meta:
        ordering = ["role_code", "module_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["business", "role_code", "module_name"],
                name="uq_role_perm_business_role_module",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.role_code} · {self.module_name}"


class AuditLog(models.Model):
    """
    Immutable audit trail recording security, financial, and operational actions.
    Records cannot be updated or deleted once written.
    """

    business = models.ForeignKey(
        Business,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    actor_email = models.CharField(max_length=255, blank=True)
    actor_role = models.CharField(max_length=30, blank=True)
    action = models.CharField(max_length=80, db_index=True)
    resource_type = models.CharField(max_length=80, db_index=True)
    resource_id = models.CharField(max_length=100, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["business", "created_at"]),
            models.Index(fields=["business", "action"]),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            raise PermissionError("AuditLog entries are immutable and cannot be modified.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError("AuditLog entries are permanent and cannot be deleted.")

    def __str__(self) -> str:
        return f"{self.action} · {self.resource_type} ({self.created_at:%Y-%m-%d %H:%M})"
