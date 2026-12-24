from django.contrib import admin

from .models import DiseaseReport, ReportRevision, ReportingPeriod


@admin.register(ReportingPeriod)
class PeriodAdmin(admin.ModelAdmin):
    list_display = ("label", "period_type", "start_date", "end_date", "is_closed")
    list_filter = ("period_type", "is_closed")


@admin.register(DiseaseReport)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("facility", "disease", "period", "case_count", "status", "is_demo_data")
    list_filter = ("status", "disease", "is_demo_data")
    raw_id_fields = ("facility", "period", "created_by", "submitted_by", "reviewed_by")


admin.site.register(ReportRevision)
