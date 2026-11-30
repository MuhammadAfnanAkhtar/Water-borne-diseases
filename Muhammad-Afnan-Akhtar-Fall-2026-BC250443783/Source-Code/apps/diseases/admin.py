"""Admin registration for Disease model."""

from django.contrib import admin
from .models import Disease

@admin.register(Disease)
class DiseaseAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "is_active", "created_at", "updated_at")
    search_fields = ("code", "name", "description")
    list_filter = ("is_active",)
    readonly_fields = ("created_at", "updated_at")
    ordering = ("code",)
