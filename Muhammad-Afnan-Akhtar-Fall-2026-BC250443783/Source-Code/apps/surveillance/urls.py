from django.urls import path

from . import views

app_name = "surveillance"
urlpatterns = [
    path("reports/", views.report_list, name="report_list"),
    path("reports/create/", views.report_create, name="report_create"),
    path("reports/history/", views.report_history, name="report_history"),
    path("reports/weekly-entry/", views.report_bulk, name="report_bulk"),
    path("reports/review/", views.review_queue, name="review_queue"),
    path("reports/review/approve/", views.review_bulk, name="review_bulk"),
    path("reports/<int:pk>/", views.report_detail, name="report_detail"),
    path("reports/<int:pk>/edit/", views.report_edit, name="report_edit"),
    path("reports/<int:pk>/submit/", views.report_submit, name="report_submit"),
    path("reports/<int:pk>/review/", views.report_review, name="report_review"),
    path("reporting-periods/", views.period_list, name="period_list"),
    path("reporting-periods/create/", views.period_create, name="period_create"),
    path("reporting-periods/generate/", views.period_generate, name="period_generate"),
    path("reporting-periods/<int:pk>/toggle/", views.period_toggle, name="period_toggle"),
]
