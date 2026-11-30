"""Early warning domain models.

AlertRule defines a configurable condition that, when met, generates an Alert.
Alert stores a concrete occurrence of a rule being triggered for a specific
district, disease, and reporting period.
"""

import uuid
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.conf import settings


class AlertRule(models.Model):
    """Configurable rule that triggers an early‑warning alert.

    * ``name`` – human readable identifier.
    * ``disease`` – disease the rule applies to.
    * ``rule_type`` – either absolute case count or percentage increase.
    * ``threshold_value`` – numeric threshold (cases or %).
    * ``comparison_periods`` – number of previous reporting periods used
      for baseline calculation (only for ``PERCENTAGE_INCREASE``).
    * ``severity`` – severity level that will be copied to generated alerts.
    * ``is_active`` – enables/disables the rule.
    """

    class RuleType(models.TextChoices):
        ABSOLUTE_CASES = "ABSOLUTE", "Absolute case count"
        PERCENTAGE_INCREASE = "PERCENTAGE", "Percentage increase over baseline"

    class Severity(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        CRITICAL = "CRITICAL", "Critical"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, help_text="Rule name for identification.")
    disease = models.ForeignKey(
        "diseases.Disease",
        on_delete=models.PROTECT,
        related_name="alert_rules",
        help_text="Disease this rule evaluates.",
    )
    rule_type = models.CharField(
        max_length=10,
        choices=RuleType.choices,
        help_text="Type of threshold evaluation.",
    )
    threshold_value = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="Absolute case count or percentage value.",
    )
    comparison_periods = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Number of prior periods used for baseline (for percentage rules).",
    )
    severity = models.CharField(
        max_length=10,
        choices=Severity.choices,
        default=Severity.MEDIUM,
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Alert Rule"
        verbose_name_plural = "Alert Rules"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["disease"], name="idx_alertrule_disease"),
        ]
        unique_together = [("name", "disease")]

    def __str__(self) -> str:
        return f"{self.name} ({self.disease.code})"


class Alert(models.Model):
    """Alert generated when an ``AlertRule`` condition is satisfied.

    The alert records the values used for evaluation so the signal is fully
    reproducible and auditable.
    """

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        ACKNOWLEDGED = "ACK", "Acknowledged"
        RESOLVED = "RES", "Resolved"

    class Severity(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        CRITICAL = "CRITICAL", "Critical"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    rule = models.ForeignKey(
        AlertRule,
        on_delete=models.PROTECT,
        related_name="alerts",
        help_text="Rule that triggered this alert.",
    )
    district = models.ForeignKey(
        "locations.District",
        on_delete=models.PROTECT,
        related_name="alerts",
        help_text="District for which the alert applies.",
    )
    disease = models.ForeignKey(
        "diseases.Disease",
        on_delete=models.PROTECT,
        related_name="alerts",
        help_text="Disease triggering the alert.",
    )
    period = models.ForeignKey(
        "reporting.ReportingPeriod",
        on_delete=models.PROTECT,
        related_name="alerts",
        help_text="Reporting period that generated the alert.",
    )
    observed_cases = models.PositiveIntegerField(help_text="Observed case count for the period.")
    baseline_cases = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Historical baseline case count (average of prior periods).",
    )
    percentage_increase = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Calculated % increase over baseline (if applicable).",
    )
    severity = models.CharField(
        max_length=10,
        choices=Severity.choices,
        help_text="Severity as defined by the rule.",
    )
    status = models.CharField(
        max_length=4,
        choices=Status.choices,
        default=Status.OPEN,
    )
    generated_at = models.DateTimeField(auto_now_add=True)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    acknowledged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="acknowledged_alerts",
    )
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="resolved_alerts",
    )

    class Meta:
        verbose_name = "Alert"
        verbose_name_plural = "Alerts"
        ordering = ["-generated_at"]
        indexes = [
            models.Index(fields=["rule", "district", "disease", "period"], name="idx_alert_unique"),
            models.Index(fields=["status"], name="idx_alert_status"),
        ]
        unique_together = [("rule", "district", "disease", "period")]

    def __str__(self) -> str:
        return f"Alert {self.id} – {self.disease.code} @ {self.district.code} ({self.period.name})"
