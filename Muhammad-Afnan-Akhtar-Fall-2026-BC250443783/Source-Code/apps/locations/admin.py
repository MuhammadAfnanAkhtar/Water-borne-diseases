"""Admin registration for location models."""

from django.contrib import admin
from .models import District, Facility

@admin.register(District)
class DistrictAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "created_at", "updated_at")
    search_fields = ("code", "name")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("code",)

@admin.register(Facility)
class FacilityAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "district", "created_at", "updated_at")
    search_fields = ("code", "name", "district__code")
    list_filter = ("district",)
    readonly_fields = ("created_at", "updated_at")
    ordering = ("code",)
