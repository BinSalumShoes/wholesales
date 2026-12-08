from django.db import transaction
from apps.security.models import AuditLog, RoleCode, RolePermission

MODULES = [
    "dashboard",
    "inventory",
    "sales",
    "purchases",
    "expenses",
    "parties",
    "reports",
    "security",
]


def _default_matrix_for_role(role_code: str) -> dict[str, dict[str, bool]]:
    full = {"view": True, "create": True, "edit": True, "delete": True, "approve": True, "export": True}
    read_only = {"view": True, "create": False, "edit": False, "delete": False, "approve": False, "export": True}

    if role_code in (RoleCode.SUPER_ADMIN, RoleCode.BUSINESS_OWNER):
        return {m: dict(full) for m in MODULES}

    if role_code == RoleCode.BRANCH_MANAGER:
        return {
            m: {
                "view": True,
                "create": m != "security",
                "edit": m != "security",
                "delete": m in ("inventory", "sales", "purchases", "expenses", "parties"),
                "approve": m in ("expenses", "purchases", "sales"),
                "export": True,
            }
            for m in MODULES
        }

    if role_code == RoleCode.ACCOUNTANT:
        return {
            m: {
                "view": m != "security",
                "create": m in ("expenses", "sales", "purchases"),
                "edit": m in ("expenses",),
                "delete": False,
                "approve": m in ("expenses",),
                "export": True,
            }
            for m in MODULES
        }

    if role_code == RoleCode.SALES_REP:
        return {
            m: {
                "view": m in ("dashboard", "inventory", "sales", "parties"),
                "create": m in ("sales", "parties"),
                "edit": m in ("sales", "parties"),
                "delete": False,
                "approve": False,
                "export": False,
            }
            for m in MODULES
        }

    if role_code == RoleCode.CASHIER:
        return {
            m: {
                "view": m in ("dashboard", "inventory", "sales", "expenses"),
                "create": m in ("sales", "expenses"),
                "edit": False,
                "delete": False,
                "approve": False,
                "export": False,
            }
            for m in MODULES
        }

    if role_code == RoleCode.WAREHOUSE_STAFF:
        return {
            m: {
                "view": m in ("dashboard", "inventory", "purchases"),
                "create": m in ("inventory", "purchases"),
                "edit": m in ("inventory", "purchases"),
                "delete": False,
                "approve": False,
                "export": False,
            }
            for m in MODULES
        }

    # AUDITOR and fallback
    return {m: dict(read_only) for m in MODULES}


@transaction.atomic
def ensure_role_permissions_seeded(*, business) -> None:
    for role_code, _ in RoleCode.choices:
        matrix = _default_matrix_for_role(role_code)
        for mod in MODULES:
            cfg = matrix[mod]
            RolePermission.objects.get_or_create(
                business=business,
                role_code=role_code,
                module_name=mod,
                defaults={
                    "can_view": cfg["view"],
                    "can_create": cfg["create"],
                    "can_edit": cfg["edit"],
                    "can_delete": cfg["delete"],
                    "can_approve": cfg["approve"],
                    "can_export": cfg["export"],
                },
            )


def get_client_ip(request) -> str | None:
    if not request:
        return None
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def write_audit_log(
    *,
    business,
    action: str,
    resource_type: str,
    resource_id: str = "",
    actor=None,
    request=None,
    details: dict | None = None,
) -> AuditLog:
    target_business = business or getattr(actor, "business", None)
    return AuditLog.objects.create(
        business=target_business,
        actor=actor,
        actor_email=getattr(actor, "email", "") or "",
        actor_role=getattr(actor, "role", "") or "",
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        ip_address=get_client_ip(request),
        details=details or {},
    )
