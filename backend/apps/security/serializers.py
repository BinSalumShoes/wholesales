from rest_framework import serializers
from apps.security.models import AuditLog, RolePermission


class RolePermissionSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source="get_role_code_display", read_only=True)

    class Meta:
        model = RolePermission
        fields = [
            "id",
            "role_code",
            "role_display",
            "module_name",
            "can_view",
            "can_create",
            "can_edit",
            "can_delete",
            "can_approve",
            "can_export",
            "updated_at",
        ]
        read_only_fields = ["role_code", "module_name", "updated_at"]


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor",
            "actor_email",
            "actor_role",
            "action",
            "resource_type",
            "resource_id",
            "ip_address",
            "details",
            "created_at",
        ]
