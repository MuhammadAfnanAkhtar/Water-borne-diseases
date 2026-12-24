from django.contrib import admin
from django.urls import include, path

from apps.core import views as core_views

handler403 = "apps.core.error_views.permission_denied"
handler404 = "apps.core.error_views.not_found"
handler500 = "apps.core.error_views.server_error"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", core_views.home, name="home"),
    path("dashboard/", core_views.dashboard, name="dashboard"),
    path("admin-dashboard/", core_views._redirect_dashboard),
    path("facility/dashboard/", core_views._redirect_dashboard),
    path("district/dashboard/", core_views._redirect_dashboard),
    path("central/dashboard/", core_views._redirect_dashboard),
    path("accounts/", include("apps.accounts.urls")),
    path("", include("apps.core.urls")),
    path("", include("apps.locations.urls")),
    path("", include("apps.diseases.urls")),
    path("", include("apps.surveillance.urls")),
    path("", include("apps.early_warning.urls")),
    path("", include("apps.analytics.urls")),
    path("", include("apps.notifications.urls")),
    path("", include("apps.audit.urls")),
    path("", include("apps.reporting.urls")),
]
