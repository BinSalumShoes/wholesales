from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.security.models import AuditLog, RoleCode, RolePermission
from apps.security.serializers import AuditLogSerializer, RolePermissionSerializer
from apps.security.services import ensure_role_permissions_seeded, write_audit_log


class RolePermissionViewSet(viewsets.ModelViewSet):
    serializer_class = RolePermissionSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "patch", "put", "head", "options"]
    filterset_fields = ["role_code", "module_name"]
    search_fields = ["role_code", "module_name"]

    def get_queryset(self):
        business = getattr(self.request.user, "business", None)
        if not business:
            return RolePermission.objects.none()
        ensure_role_permissions_seeded(business=business)
        return RolePermission.objects.filter(business=business)

    def perform_update(self, serializer):
        instance = serializer.save()
        write_audit_log(
            business=instance.business,
            action="PERMISSION_UPDATED",
            resource_type="RolePermission",
            resource_id=instance.id,
            actor=self.request.user,
            request=self.request,
            details={
                "role_code": instance.role_code,
                "module_name": instance.module_name,
                "can_view": instance.can_view,
                "can_create": instance.can_create,
                "can_edit": instance.can_edit,
                "can_delete": instance.can_delete,
                "can_approve": instance.can_approve,
            },
        )


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Strictly read-only immutable audit trail.
    """

    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ["actor_email", "action", "resource_type", "resource_id"]
    filterset_fields = ["action", "resource_type", "actor_role"]

    def get_queryset(self):
        business = getattr(self.request.user, "business", None)
        if not business:
            return AuditLog.objects.none()
        return AuditLog.objects.filter(business=business)


class SecurityOverviewView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        business = getattr(request.user, "business", None)
        if not business:
            return Response({"detail": "No business linked."}, status=status.HTTP_400_BAD_REQUEST)
        ensure_role_permissions_seeded(business=business)
        roles = [{"code": code, "label": label} for code, label in RoleCode.choices]
        logs_count = AuditLog.objects.filter(business=business).count()
        return Response({
            "business_id": business.id,
            "business_name": business.name,
            "roles_count": len(roles),
            "roles": roles,
            "audit_events_count": logs_count,
            "data_isolation": "strict_business_scoped",
        })
