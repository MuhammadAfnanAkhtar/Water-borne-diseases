"""Reporting domain models.

Provides a calendar of reporting periods and the actual disease reports submitted by facilities.
"""

import uuid
from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.conf import settings


class ReportingPeriod(models.Model):
    """A time window during which facilities submit disease reports.

    * ``name`` – human readable identifier, must be unique.
    * ``start_date`` and ``end_date`` – inclusive dates for the period.
    * ``is_closed`` – when ``True`` the period is closed for new submissions.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True, help_text="Unique name for the reporting period, e.g. '2024 Q1'.")
    start_date = models.DateField(help_text="First day of the reporting period.")
    end_date = models.DateField(help_text="Last day of the reporting period.")
    is_closed = models.BooleanField(default=False, help_text="If true, no new reports may be submitted.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-start_date"]
        indexes = [
            models.Index(fields=["start_date"], name="idx_reporting_start"),
            models.Index(fields=["end_date"], name="idx_reporting_end"),
        ]
        verbose_name = "Reporting Period"
        verbose_name_plural = "Reporting Periods"

    def clean(self):
        super().clean()
        if self.end_date < self.start_date:
            raise ValidationError({"end_date": "End date cannot be before start date."})

    def __str__(self) -> str:
        return f"{self.name} ({self.start_date} – {self.end_date})"


class DiseaseReport(models.Model):
    """A report of case and death counts for a disease from a facility.

    The workflow statuses are:
    * DRAFT – initial creation, editable.
    * SUBMITTED – sent for review.
    * APPROVED – accepted by a health officer.
    * REJECTED – sent back for correction.
    """

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SUBMITTED = "SUBMITTED", "Submitted"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    facility = models.ForeignKey(
        "locations.Facility",
        on_delete=models.PROTECT,
        related_name="disease_reports",
        help_text="Facility that submitted the report.",
    )
    disease = models.ForeignKey(
        "diseases.Disease",
        on_delete=models.PROTECT,
        related_name="disease_reports",
        help_text="Disease being reported.",
    )
    period = models.ForeignKey(
        ReportingPeriod,
        on_delete=models.PROTECT,
        related_name="disease_reports",
        help_text="Reporting period this report belongs to.",
    )
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="disease_reports",
        help_text="User who created the report.",
    )
    case_count = models.PositiveIntegerField(
        validators=[MinValueValidator(0)],
        help_text="Number of confirmed cases reported.",
    )
    death_count = models.PositiveIntegerField(
        validators=[MinValueValidator(0)],
        help_text="Number of deaths among the reported cases.",
    )
    notes = models.TextField(blank=True, null=True, help_text="Optional free‑form notes.")
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.DRAFT,
        help_text="Current workflow status of the report.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("facility", "disease", "period")]
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["facility", "disease", "period"], name="idx_report_fdp"),
            models.Index(fields=["status"], name="idx_report_status"),
        ]
        verbose_name = "Disease Report"
        verbose_name_plural = "Disease Reports"

    def clean(self):
        super().clean()
        if self.death_count > self.case_count:
            raise ValidationError({"death_count": "Death count cannot exceed case count."})
        # Prevent submitting or altering a report for a closed period (except drafts)
        if self.period.is_closed and self.status != self.Status.DRAFT:
            raise ValidationError("Cannot submit or modify a report for a closed reporting period.")

    def __str__(self) -> str:
        return f"Report {self.id} – {self.disease.code} @ {self.facility.code} ({self.period.name})"
