"""Early-warning domain: rules, alerts, status history, investigations, evaluation runs."""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class Severity(models.TextChoices):
    LOW = "LOW", "Low"
    MEDIUM = "MEDIUM", "Medium"
    HIGH = "HIGH", "High"
    CRITICAL = "CRITICAL", "Critical"


SEVERITY_RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


class AlertRule(models.Model):
    class ComparisonMethod(models.TextChoices):
        ABSOLUTE_THRESHOLD = "ABSOLUTE", "Absolute case threshold"
        PERCENT_INCREASE = "PERCENT", "Percentage increase over baseline"
        BASELINE_MULTIPLIER = "MULTIPLIER", "Multiple of baseline"

    name = models.CharField(max_length=140)
    description = models.TextField(blank=True)
    disease = models.ForeignKey("diseases.Disease", on_delete=models.PROTECT, related_name="alert_rules")
    province = models.CharField(max_length=2, blank=True, help_text="Optional: limit to one province.")
    district = models.ForeignKey("locations.District", null=True, blank=True, on_delete=models.PROTECT, related_name="alert_rules",
                                 help_text="Optional: limit to one district. Leave empty for all districts in scope.")
    period_type = models.CharField(max_length=8, default="WEEKLY", choices=[("DAILY", "Daily"), ("WEEKLY", "Weekly"), ("MONTHLY", "Monthly")])
    comparison_method = models.CharField(max_length=12, choices=ComparisonMethod.choices, default=ComparisonMethod.PERCENT_INCREASE)
    absolute_threshold = models.PositiveIntegerField(null=True, blank=True, help_text="Cases in one period that trigger the alert (absolute method).")
    percentage_threshold = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)],
                                               help_text="Minimum % increase over baseline (percentage method).")
    multiplier_threshold = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)],
                                               help_text="Minimum multiple of the baseline, e.g. 2.0 (multiplier method).")
    minimum_current_cases = models.PositiveIntegerField(default=10, help_text="Suppresses signals caused by tiny counts.")
    baseline_period_count = models.PositiveIntegerField(default=4, validators=[MinValueValidator(1)], help_text="How many preceding periods form the baseline.")
    severity = models.CharField(max_length=10, choices=Severity.choices, default=Severity.MEDIUM)
    is_active = models.BooleanField(default=True)
    effective_from = models.DateField(null=True, blank=True)
    effective_to = models.DateField(null=True, blank=True)
    version = models.PositiveIntegerField(default=1)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="alert_rules_created")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["disease__name", "name"]
        verbose_name = "Alert rule"
        verbose_name_plural = "Alert rules"

    def __str__(self):
        return self.name

    def clean(self):
        super().clean()
        m = self.comparison_method
        if m == self.ComparisonMethod.ABSOLUTE_THRESHOLD and not self.absolute_threshold:
            raise ValidationError({"absolute_threshold": "Required for the absolute threshold method."})
        if m == self.ComparisonMethod.PERCENT_INCREASE and self.percentage_threshold is None:
            raise ValidationError({"percentage_threshold": "Required for the percentage increase method."})
        if m == self.ComparisonMethod.BASELINE_MULTIPLIER and not self.multiplier_threshold:
            raise ValidationError({"multiplier_threshold": "Required for the baseline multiplier method."})
        if self.effective_from and self.effective_to and self.effective_to < self.effective_from:
            raise ValidationError({"effective_to": "Must be on or after the start date."})

    @property
    def threshold_text(self):
        m = self.comparison_method
        if m == self.ComparisonMethod.ABSOLUTE_THRESHOLD:
            return f"≥ {self.absolute_threshold} cases"
        if m == self.ComparisonMethod.PERCENT_INCREASE:
            return f"≥ +{self.percentage_threshold.normalize():f}% vs baseline"
        return f"≥ {self.multiplier_threshold.normalize():f}× baseline"


class Alert(models.Model):
    class Status(models.TextChoices):
        NEW = "NEW", "New"
        ACKNOWLEDGED = "ACKNOWLEDGED", "Acknowledged"
        ASSIGNED = "ASSIGNED", "Assigned"
        UNDER_INVESTIGATION = "UNDER_INVESTIGATION", "Under investigation"
        ESCALATED = "ESCALATED", "Escalated"
        RESOLVED = "RESOLVED", "Resolved"
        DISMISSED = "DISMISSED", "Dismissed"

    OPEN_STATUSES = ("NEW", "ACKNOWLEDGED", "ASSIGNED", "UNDER_INVESTIGATION", "ESCALATED")
    CLOSED_STATUSES = ("RESOLVED", "DISMISSED")

    rule = models.ForeignKey(AlertRule, on_delete=models.PROTECT, related_name="alerts")
    rule_version_snapshot = models.PositiveIntegerField(default=1)
    disease = models.ForeignKey("diseases.Disease", on_delete=models.PROTECT, related_name="alerts")
    district = models.ForeignKey("locations.District", on_delete=models.PROTECT, related_name="alerts")
    period_type = models.CharField(max_length=8, default="WEEKLY")
    period_start = models.DateField()
    period_end = models.DateField()
    observed_cases = models.PositiveIntegerField()
    baseline_cases = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    threshold_value = models.DecimalField(max_digits=12, decimal_places=2)
    percentage_change = models.DecimalField(max_digits=9, decimal_places=2, null=True, blank=True)
    severity = models.CharField(max_length=10, choices=Severity.choices)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.NEW)
    signal_summary = models.TextField()
    evidence = models.JSONField(default=dict)
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="alerts_assigned")
    generated_at = models.DateTimeField(auto_now_add=True)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    resolution_summary = models.TextField(blank=True)
    deduplication_key = models.CharField(max_length=120, unique=True)
    is_demo_data = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-period_end", "-generated_at"]
        indexes = [
            models.Index(fields=["status"], name="idx_alert_status"),
            models.Index(fields=["district", "disease"], name="idx_alert_district_disease"),
        ]
        verbose_name = "Alert"
        verbose_name_plural = "Alerts"

    def __str__(self):
        return f"{self.reference} · {self.disease.name} · {self.district.name}"

    @property
    def reference(self):
        return f"EW-{self.period_end.year}-{self.pk:05d}" if self.pk else "EW-new"

    @property
    def is_open(self):
        return self.status in self.OPEN_STATUSES

    @property
    def is_closed(self):
        return self.status in self.CLOSED_STATUSES


class AlertStatusHistory(models.Model):
    alert = models.ForeignKey(Alert, on_delete=models.CASCADE, related_name="history")
    from_status = models.CharField(max_length=24, blank=True)
    to_status = models.CharField(max_length=24)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="alert_status_changes")
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        verbose_name_plural = "Alert status history"

    def __str__(self):
        return f"{self.alert_id}: {self.from_status or '—'} → {self.to_status}"


class Investigation(models.Model):
    class Outcome(models.TextChoices):
        OPEN = "OPEN", "Open"
        CONFIRMED_SIGNAL = "CONFIRMED_SIGNAL", "Signal confirmed"
        NOT_CONFIRMED = "NOT_CONFIRMED", "Not confirmed"
        NEEDS_MORE_DATA = "NEEDS_MORE_DATA", "Needs more data"

    alert = models.ForeignKey(Alert, on_delete=models.CASCADE, related_name="investigations")
    investigator = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="investigations")
    finding = models.TextField(blank=True)
    action_taken = models.TextField(blank=True)
    outcome = models.CharField(max_length=20, choices=Outcome.choices, default=Outcome.OPEN)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return f"Investigation {self.pk} for alert {self.alert_id}"


class EvaluationRun(models.Model):
    """One execution of the alert engine – supports FR-ADM-02 (evaluation status)."""

    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    triggered_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="evaluation_runs")
    trigger = models.CharField(max_length=20, default="manual")
    periods_evaluated = models.PositiveIntegerField(default=0)
    rules_evaluated = models.PositiveIntegerField(default=0)
    combinations_checked = models.PositiveIntegerField(default=0)
    alerts_created = models.PositiveIntegerField(default=0)
    alerts_updated = models.PositiveIntegerField(default=0)
    skipped = models.PositiveIntegerField(default=0)
    success = models.BooleanField(default=True)
    log = models.TextField(blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return f"Run {self.pk} at {self.started_at:%Y-%m-%d %H:%M}"
