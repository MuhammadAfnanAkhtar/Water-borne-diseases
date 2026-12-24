from django.contrib import admin

from .models import District, Facility


@admin.register(District)
class DistrictAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "province", "population", "is_active")
    list_filter = ("province", "is_active")
    search_fields = ("name", "code")


@admin.register(Facility)
class FacilityAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "facility_type", "district", "is_active")
    list_filter = ("facility_type", "district__province", "is_active")
    search_fields = ("name", "code")
