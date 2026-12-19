from django.urls import include, path
from django.views.generic import RedirectView

from apps.accounts import views
from core.views import healthcheck

urlpatterns = [
    path("health/physical-activity/", include("apps.physical_activity.urls")),
    path("health/hydration/", include("apps.hydration.urls")),
    path("health/nutrition/", include("apps.nutrition.urls")),
    path("health/blood-pressure/", include("apps.blood_pressure.urls")),
    path("health/glucose/", include("apps.glucose.urls")),
    path("health/", include("apps.body_metrics.urls")),
    path("dashboard/", views.dashboard_entry, name="dashboard"),
    path("profile/", views.profile, name="profile"),
    path("profile/history/", views.history, name="history"),
    path("accounts/deletion/", views.deletion, name="deletion"),
    path("", RedirectView.as_view(pattern_name="account")),
    path("healthz/", healthcheck, name="healthcheck"),
    path("accounts/", views.account, name="account"),
    path("accounts/register/", views.register, name="register"),
    path("accounts/login/", views.login_view, name="login"),
    path("accounts/logout/", views.logout_view, name="logout"),
    path("accounts/reset/issue/", views.issue, name="issue"),
    path("accounts/reset/", views.reset, name="reset"),
    path("professional/grants/", views.grants, name="grants"),
    path("professional/grants/<int:pk>/revoke/", views.revoke, name="revoke"),
]
