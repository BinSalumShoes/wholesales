from rest_framework.permissions import BasePermission
from apps.security.models import RoleCode, RolePermission
from apps.security.services import ensure_role_permissions_seeded


class HasBusinessContext(BasePermission):
    message = "Authenticated user must belong to a valid business."

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if getattr(user, "role", "") == RoleCode.SUPER_ADMIN and user.is_superuser:
            return True
        return getattr(user, "business_id", None) is not None


class ModulePermission(BasePermission):
    """
    Checks dynamic RolePermission matrix for the authenticated user's role and module.
    Views can declare `module_name = 'inventory'`, `'sales'`, etc.
    """

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False

        role = getattr(user, "role", "")
        if role in (RoleCode.SUPER_ADMIN, RoleCode.BUSINESS_OWNER) or user.is_superuser:
            return True

        business = getattr(user, "business", None)
        if not business:
            return False

        module_name = getattr(view, "module_name", None)
        if not module_name:
            return True

        ensure_role_permissions_seeded(business=business)
        perm = RolePermission.objects.filter(
            business=business,
            role_code=role,
            module_name=module_name,
        ).first()
        if not perm:
            return False

        if request.method in ("GET", "HEAD", "OPTIONS"):
            return perm.can_view
        if request.method == "POST":
            return perm.can_create
        if request.method in ("PUT", "PATCH"):
            return perm.can_edit
        if request.method == "DELETE":
            return perm.can_delete
        return perm.can_view
