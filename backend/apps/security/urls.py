from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.security.views import AuditLogViewSet, RolePermissionViewSet, SecurityOverviewView

router = DefaultRouter()
router.register("permissions", RolePermissionViewSet, basename="role-permission")
router.register("audit-logs", AuditLogViewSet, basename="audit-log")

urlpatterns = [
    path("", include(router.urls)),
    path("overview/", SecurityOverviewView.as_view(), name="security-overview"),
]
