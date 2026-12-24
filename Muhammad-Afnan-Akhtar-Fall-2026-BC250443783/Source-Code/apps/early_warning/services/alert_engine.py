"""Early‑warning detection engine.

The engine aggregates approved disease reports, evaluates active alert rules, and creates alerts.
It is safe to run repeatedly – duplicate alerts are avoided by the unique constraint on ``Alert``.
"""

import logging
from decimal import Decimal, InvalidOperation
from django.db import transaction
from django.db.models import Sum, Avg, Q
from django.utils import timezone

from apps.reporting.models import DiseaseReport
from apps.early_warning.models import AlertRule, Alert
from apps.locations.models import District
from apps.diseases.models import Disease
from apps.reporting.models import ReportingPeriod
from apps.notifications.services.notification_engine import create_notifications_for_alert

logger = logging.getLogger(__name__)


def _aggregate_reports(period):
    """Return a queryset of aggregated case counts per district & disease.

    Only *approved* reports (status == 'APPROVED') are considered.
    """
    return (
        DiseaseReport.objects.filter(
            period=period,
            status=DiseaseReport.Status.APPROVED,
        )
        .values("facility__district", "disease")
        .annotate(observed_cases=Sum("case_count"))
    )


def _baseline_average(district_id, disease_id, current_period, n_periods):
    """Calculate the average case count for the previous ``n_periods``.

    Returns ``None`` if insufficient historical data exists.
    """
    if n_periods <= 0:
        return None
    # Get the previous periods ordered by end_date descending, excluding the current one
    previous_periods = (
        ReportingPeriod.objects.filter(
            end_date__lt=current_period.start_date,
            is_closed=True,
        )
        .order_by("-end_date")[:n_periods]
    )
    if previous_periods.count() < n_periods:
        return None
    # Sum cases for those periods
    total = (
        DiseaseReport.objects.filter(
            period__in=previous_periods,
            facility__district_id=district_id,
            disease_id=disease_id,
            status=DiseaseReport.Status.APPROVED,
        )
        .aggregate(total_cases=Sum("case_count"))
    )["total_cases"] or 0
    return Decimal(total) / Decimal(n_periods)


def evaluate_and_generate_alerts():
    """Main entry point.

    * Finds all *open* reporting periods that are **not** closed (they may be evaluated as they finish).
    * For each period, aggregates reports, evaluates each active ``AlertRule``,
      and creates ``Alert`` objects when thresholds are crossed.
    * All DB writes are performed inside a single atomic transaction per period
      to keep data consistent.
    """
    # Choose periods that are closed (no further submissions) – they are the ones we evaluate
    periods = ReportingPeriod.objects.filter(is_closed=True)
    logger.info("Evaluating %s closed reporting periods", periods.count())
    for period in periods:
        agg_qs = _aggregate_reports(period)
        if not agg_qs:
            logger.info("No approved reports for period %s", period)
            continue
        active_rules = AlertRule.objects.filter(is_active=True)
        if not active_rules:
            logger.info("No active alert rules for period %s", period)
            continue
        with transaction.atomic():
            for entry in agg_qs:
                district_id = entry["facility__district"]
                disease_id = entry["disease"]
                observed = entry["observed_cases"] or 0
                district = District.objects.get(id=district_id)
                disease = Disease.objects.get(id=disease_id)
                for rule in active_rules.filter(disease_id=disease_id):
                    # Skip if an alert for this rule/period/district already exists (unique_together)
                    if Alert.objects.filter(
                        rule=rule,
                        district_id=district_id,
                        disease_id=disease_id,
                        period=period,
                    ).exists():
                        continue
                    # Evaluate rule
                    trigger = False
                    baseline = None
                    pct_increase = None
                    if rule.rule_type == AlertRule.RuleType.ABSOLUTE_CASES:
                        if observed >= int(rule.threshold_value):
                            trigger = True
                    elif rule.rule_type == AlertRule.RuleType.PERCENTAGE_INCREASE:
                        baseline = _baseline_average(
                            district_id, disease_id, period, rule.comparison_periods
                        )
                        if baseline is not None and baseline > 0:
                            try:
                                pct_increase = ((Decimal(observed) - baseline) / baseline) * 100
                            except (InvalidOperation, ZeroDivisionError):
                                pct_increase = None
                            if pct_increase is not None and pct_increase >= Decimal(rule.threshold_value):
                                trigger = True
                    if trigger:
                        new_alert = Alert.objects.create(
                            rule=rule,
                            district=district,
                            disease=disease,
                            period=period,
                            observed_cases=observed,
                            baseline_cases=baseline if baseline is not None else None,
                            percentage_increase=pct_increase,
                            severity=rule.severity,
                        )
                        create_notifications_for_alert(new_alert)
                        logger.info(
                            "Alert generated: rule=%s district=%s disease=%s period=%s",
                            rule.name,
                            district.code,
                            disease.code,
                            period.name,
                        )
    logger.info("Alert evaluation completed.")
