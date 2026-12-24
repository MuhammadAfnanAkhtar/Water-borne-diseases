from django.urls import path

from . import views

app_name = "analytics"
urlpatterns = [
    path("analytics/disease-trends/", views.trends, name="trends"),
    path("analytics/district-comparison/", views.comparison, name="comparison"),
    path("analytics/reporting-completeness/", views.completeness, name="completeness"),
    path("analytics/map/", views.map_view, name="map"),
]
