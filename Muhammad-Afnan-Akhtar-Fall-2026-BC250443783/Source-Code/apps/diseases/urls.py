from django.urls import path

from . import views

app_name = "diseases"
urlpatterns = [
    path("diseases/", views.disease_list, name="disease_list"),
    path("diseases/create/", views.disease_create, name="disease_create"),
    path("diseases/<int:pk>/edit/", views.disease_edit, name="disease_edit"),
    path("diseases/<int:pk>/toggle/", views.disease_toggle, name="disease_toggle"),
]
