"""Admin registration for reporting models."""

from django.contrib import admin
from .models import ReportingPeriod, DiseaseReport

@admin.register(ReportingPeriod)
class ReportingPeriodAdmin(admin.ModelAdmin):
    list_display = ("name", "start_date", "end_date", "is_closed", "created_at", "updated_at")
    search_fields = ("name",)
    list_filter = ("is_closed", "start_date", "end_date")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-start_date",)

@admin.register(DiseaseReport)
class DiseaseReportAdmin(admin.ModelAdmin):
    list_display = (
        "facility",
        "disease",
        "period",
        "case_count",
        "death_count",
        "status",
        "created_at",
        "updated_at",
    )
    search_fields = (
        "facility__code",
        "disease__code",
        "period__name",
        "notes",
    )
    list_filter = ("status", "period", "created_at")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-created_at",)
