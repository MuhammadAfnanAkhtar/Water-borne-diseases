from django.urls import path

from . import views

app_name = "locations"
urlpatterns = [
    path("districts/", views.district_list, name="district_list"),
    path("districts/<int:pk>/", views.district_detail, name="district_detail"),
    path("districts/create/", views.district_create, name="district_create"),
    path("districts/<int:pk>/edit/", views.district_edit, name="district_edit"),
    path("districts/<int:pk>/toggle/", views.district_toggle, name="district_toggle"),
    path("facilities/", views.facility_list, name="facility_list"),
    path("facilities/create/", views.facility_create, name="facility_create"),
    path("facilities/<int:pk>/edit/", views.facility_edit, name="facility_edit"),
    path("facilities/<int:pk>/toggle/", views.facility_toggle, name="facility_toggle"),
]
