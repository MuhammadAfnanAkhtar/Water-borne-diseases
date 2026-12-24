from django.urls import path

from . import views

app_name = "core"
urlpatterns = [
    path("search/", views.search, name="search"),
    path("system-status/", views.system_status, name="system_status"),
]
