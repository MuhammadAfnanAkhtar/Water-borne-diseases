from django.urls import path

from . import views

app_name = "early_warning"
urlpatterns = [
    path("alerts/", views.alert_list, name="alert_list"),
    path("alerts/board/", views.alert_board, name="alert_board"),
    path("alerts/evaluate/", views.evaluate, name="evaluate"),
    path("alerts/<int:pk>/", views.alert_detail, name="alert_detail"),
    path("alerts/<int:pk>/action/", views.alert_action, name="alert_action"),
    path("alerts/<int:pk>/assign/", views.alert_assign, name="alert_assign"),
    path("alerts/<int:pk>/investigation/", views.alert_investigation, name="alert_investigation"),
    path("alert-rules/", views.rule_list, name="rule_list"),
    path("alert-rules/create/", views.rule_create, name="rule_create"),
    path("alert-rules/<int:pk>/edit/", views.rule_edit, name="rule_edit"),
    path("alert-rules/<int:pk>/test/", views.rule_test, name="rule_test"),
    path("alert-rules/<int:pk>/toggle/", views.rule_toggle, name="rule_toggle"),
]
