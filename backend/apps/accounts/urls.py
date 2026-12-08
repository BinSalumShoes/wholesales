from django.urls import path
from apps.accounts.views import (
    BusinessRegisterView,
    CurrentUserView,
    HealthCheckView,
    LoginView,
    LogoutView,
    RefreshView,
)

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="health-check"),
    path("auth/register-business/", BusinessRegisterView.as_view(), name="register-business"),
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("auth/me/", CurrentUserView.as_view(), name="auth-me"),
]
