"""Reporting periods and aggregate facility disease reports."""
import datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


class ReportingPeriod(models.Model):
    class PeriodType(models.TextChoices):
        DAILY = "DAILY", "Daily"
        WEEKLY = "WEEKLY", "Weekly"
        MONTHLY = "MONTHLY", "Monthly"

    period_type = models.CharField(max_length=8, choices=PeriodType.choices, default=PeriodType.WEEKLY)
    start_date = models.DateField()
    end_date = models.DateField()
    label = models.CharField(max_length=40, blank=True)
    is_closed = models.BooleanField(default=False, help_text="Closed periods accept no new submissions and are evaluated by the alert engine.")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-start_date"]
        constraints = [
            models.UniqueConstraint(fields=["period_type", "start_date", "end_date"], name="uniq_period_type_dates"),
            models.CheckConstraint(condition=Q(end_date__gte=F("start_date")), name="period_end_after_start"),
        ]
        verbose_name = "Reporting period"
        verbose_name_plural = "Reporting periods"

    def __str__(self):
        return self.label or f"{self.start_date} – {self.end_date}"

    def clean(self):
        super().clean()
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({"end_date": "End date cannot be before start date."})

    def save(self, *args, **kwargs):
        if not self.label and self.start_date:
            self.label = self.default_label(self.period_type, self.start_date)
        super().save(*args, **kwargs)

    @staticmethod
    def default_label(period_type, start):
        if period_type == ReportingPeriod.PeriodType.WEEKLY:
            iso = start.isocalendar()
            return f"{iso[0]}-W{iso[1]:02d}"
        if period_type == ReportingPeriod.PeriodType.MONTHLY:
            return start.strftime("%b %Y")
        return start.strftime("%d %b %Y")

    @property
    def short_label(self):
        if self.period_type == self.PeriodType.WEEKLY:
            return f"W{self.start_date.isocalendar()[1]:02d}"
        if self.period_type == self.PeriodType.MONTHLY:
            return self.start_date.strftime("%b")
        return self.start_date.strftime("%d %b")

    @property
    def date_range(self):
        return f"{self.start_date:%d %b} – {self.end_date:%d %b %Y}"

    @property
    def is_current(self):
        today = timezone.localdate()
        return self.start_date <= today <= self.end_date


class DiseaseReport(models.Model):
    """Aggregate (non patient-level) weekly report of one disease from one facility."""

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SUBMITTED = "SUBMITTED", "Submitted"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        RETURNED = "RETURNED", "Returned for correction"

    EDITABLE_STATUSES = (Status.DRAFT, Status.REJECTED, Status.RETURNED)

    facility = models.ForeignKey("locations.Facility", on_delete=models.PROTECT, related_name="disease_reports")
    disease = models.ForeignKey("diseases.Disease", on_delete=models.PROTECT, related_name="disease_reports")
    period = models.ForeignKey(ReportingPeriod, on_delete=models.PROTECT, related_name="disease_reports")

    case_count = models.PositiveIntegerField(help_text="Total cases reported (suspected + confirmed + other).")
    suspected_count = models.PositiveIntegerField(null=True, blank=True)
    confirmed_count = models.PositiveIntegerField(null=True, blank=True)
    hospitalized_count = models.PositiveIntegerField(null=True, blank=True)
    deaths_count = models.PositiveIntegerField(null=True, blank=True)
    notes = models.TextField(blank=True, max_length=1000, help_text="No patient names or identifiers.")

    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="reports_created")
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="reports_submitted")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="reports_reviewed")
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_comment = models.TextField(blank=True)
    version_number = models.PositiveIntegerField(default=1)
    is_demo_data = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-period__start_date", "facility__name", "disease__name"]
        constraints = [
            models.UniqueConstraint(fields=["facility", "disease", "period"], name="uniq_report_facility_disease_period"),
        ]
        indexes = [
            models.Index(fields=["status"], name="idx_report_status"),
            models.Index(fields=["period", "disease"], name="idx_report_period_disease"),
        ]
        verbose_name = "Disease report"
        verbose_name_plural = "Disease reports"

    def __str__(self):
        return f"{self.disease.code} · {self.facility.name} · {self.period}"

    @property
    def is_editable(self):
        return self.status in self.EDITABLE_STATUSES

    def clean(self):
        super().clean()
        errors = {}
        total = self.case_count
        if total is None:
            return
        for field in ("suspected_count", "confirmed_count", "hospitalized_count", "deaths_count"):
            value = getattr(self, field)
            if value is not None and value > total:
                errors[field] = "Cannot exceed the total case count."
        if self.suspected_count is not None and self.confirmed_count is not None:
            if self.suspected_count + self.confirmed_count > total:
                errors["confirmed_count"] = "Suspected + confirmed cannot exceed the total case count."
        if errors:
            raise ValidationError(errors)

    SNAPSHOT_FIELDS = ("case_count", "suspected_count", "confirmed_count", "hospitalized_count", "deaths_count", "notes")

    def snapshot(self):
        return {f: getattr(self, f) for f in self.SNAPSHOT_FIELDS}


class ReportRevision(models.Model):
    """Audit trail of corrections made to a report after it was first submitted."""

    report = models.ForeignKey(DiseaseReport, on_delete=models.CASCADE, related_name="revisions")
    revision_number = models.PositiveIntegerField()
    previous_values = models.JSONField(default=dict)
    new_values = models.JSONField(default=dict)
    reason = models.TextField(blank=True)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="report_revisions")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-revision_number"]
        constraints = [
            models.UniqueConstraint(fields=["report", "revision_number"], name="uniq_report_revision"),
        ]

    def __str__(self):
        return f"{self.report_id} · r{self.revision_number}"
