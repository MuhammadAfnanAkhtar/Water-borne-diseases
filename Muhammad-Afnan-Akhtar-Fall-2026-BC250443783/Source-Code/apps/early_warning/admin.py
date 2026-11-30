"""Admin registration for early‑warning models."""

from django.contrib import admin
from .models import AlertRule, Alert

@admin.register(AlertRule)
class AlertRuleAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "disease",
        "rule_type",
        "threshold_value",
        "comparison_periods",
        "severity",
        "is_active",
        "created_at",
        "updated_at",
    )
    search_fields = ("name", "disease__code", "disease__name")
    list_filter = ("rule_type", "severity", "is_active")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("name",)

@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = (
        "rule",
        "district",
        "disease",
        "period",
        "observed_cases",
        "baseline_cases",
        "percentage_increase",
        "severity",
        "status",
        "generated_at",
    )
    search_fields = (
        "district__code",
        "disease__code",
        "period__name",
        "rule__name",
    )
    list_filter = ("severity", "status", "generated_at")
    readonly_fields = (
        "generated_at",
        "baseline_cases",
        "percentage_increase",
    )
    ordering = ("-generated_at",)
