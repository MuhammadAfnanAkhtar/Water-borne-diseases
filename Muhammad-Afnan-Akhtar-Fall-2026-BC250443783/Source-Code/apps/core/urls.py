from django.urls import path

from . import views

app_name = "core"
urlpatterns = [
    path("search/", views.search, name="search"),
    path("help/", views.help_page, name="help"),
    path("system-settings/", views.system_settings, name="system_settings"),
    path("system-status/", views.system_status, name="system_status"),
]
