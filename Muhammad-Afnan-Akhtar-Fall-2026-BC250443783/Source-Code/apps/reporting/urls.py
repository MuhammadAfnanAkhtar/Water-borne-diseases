from django.urls import path

from . import views

app_name = "reporting"
urlpatterns = [
    path("reports/export/", views.export_center, name="export_center"),
    path("export/reports.<str:fmt>", views.export_reports, name="export_reports"),
    path("export/alerts.<str:fmt>", views.export_alerts, name="export_alerts"),
    path("export/summary.pdf", views.export_summary, name="export_summary"),
]
