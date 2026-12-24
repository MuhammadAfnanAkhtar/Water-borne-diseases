from django.contrib import admin

from .models import Alert, AlertRule, AlertStatusHistory, EvaluationRun, Investigation


@admin.register(AlertRule)
class RuleAdmin(admin.ModelAdmin):
    list_display = ("name", "disease", "comparison_method", "severity", "is_active", "version")
    list_filter = ("severity", "is_active", "comparison_method")


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ("id", "disease", "district", "severity", "status", "period_end", "observed_cases")
    list_filter = ("severity", "status", "disease")
    readonly_fields = ("evidence", "deduplication_key", "generated_at")


admin.site.register(AlertStatusHistory)
admin.site.register(Investigation)
admin.site.register(EvaluationRun)
