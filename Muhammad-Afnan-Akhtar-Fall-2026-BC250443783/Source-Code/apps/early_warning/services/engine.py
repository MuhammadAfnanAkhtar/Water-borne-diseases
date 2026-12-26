"""Rule-based early-warning engine (blueprint section 8, algorithm version v1-threshold).

* Only APPROVED reports are evaluated.
* Missing reports are *missing*, never zero.
* Evaluation is idempotent: a deduplication key (rule + district + period) guarantees one alert.
* Alerts are signals for human review, not confirmed outbreaks.
"""
import logging
from decimal import Decimal

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone

from apps.audit.services import log_event
from apps.early_warning.models import Alert, AlertRule, AlertStatusHistory, EvaluationRun
from apps.locations.models import District
from apps.notifications.services import notify
from apps.surveillance.models import DiseaseReport, ReportingPeriod

logger = logging.getLogger(__name__)
ALGORITHM_VERSION = "v1-threshold"


class _Stats:
    def __init__(self):
        self.periods = 0
        self.rules = 0
        self.checked = 0
        self.created = 0
        self.updated = 0
        self.skipped = 0
        self.lines = []

    def log(self, text):
        self.lines.append(text)


def _f(value):
    return None if value is None else float(value)


def make_dedup_key(rule, district_id, period):
    return f"R{rule.pk}-D{district_id}-{period.period_type[0]}{period.start_date:%Y%m%d}"


def _rule_applies_to_period(rule, period):
    if rule.effective_from and period.end_date < rule.effective_from:
        return False
    if rule.effective_to and period.start_date > rule.effective_to:
        return False
    return True


def _districts_for_rule(rule):
    qs = District.objects.filter(is_active=True)
    if rule.district_id:
        qs = qs.filter(pk=rule.district_id)
    if rule.province:
        qs = qs.filter(province=rule.province)
    return list(qs)


def _approved(**filters):
    return DiseaseReport.objects.filter(status=DiseaseReport.Status.APPROVED, **filters)


def evaluate_rule_for_period(rule, period, stats):
    """Evaluate one rule for one period across all districts in the rule's scope."""
    if not _rule_applies_to_period(rule, period):
        return
    stats.rules += 1
    districts = _districts_for_rule(rule)
    if not districts:
        return

    current_rows = (
        _approved(period=period, disease=rule.disease)
        .values("facility__district_id")
        .annotate(total=Sum("case_count"), demo=Count("id", filter=Q(is_demo_data=True)))
    )
    current = {r["facility__district_id"]: r for r in current_rows}

    needs_baseline = rule.comparison_method != AlertRule.ComparisonMethod.ABSOLUTE_THRESHOLD
    n = rule.baseline_period_count
    previous_periods = list(
        ReportingPeriod.objects.filter(period_type=rule.period_type, end_date__lt=period.start_date)
        .order_by("-start_date")[:n]
    )
    baseline_lookup = {}
    if previous_periods:
        rows = (
            _approved(period__in=previous_periods, disease=rule.disease)
            .values("period_id", "facility__district_id")
            .annotate(total=Sum("case_count"))
        )
        baseline_lookup = {(r["facility__district_id"], r["period_id"]): r["total"] for r in rows}

    for district in districts:
        stats.checked += 1
        row = current.get(district.pk)
        if row is None:
            stats.skipped += 1
            stats.log(f"skip {rule.name} / {district.name} / {period}: no approved report (missing, not zero)")
            continue
        observed = int(row["total"] or 0)
        if observed < rule.minimum_current_cases:
            stats.skipped += 1
            continue

        baseline_values = []
        for prev in previous_periods:
            total = baseline_lookup.get((district.pk, prev.pk))
            if total is not None:
                baseline_values.append({"period": prev.label, "cases": int(total)})
        baseline = None
        if len(baseline_values) == n and n > 0:
            baseline = Decimal(sum(v["cases"] for v in baseline_values)) / Decimal(n)

        pct_change = None
        threshold_cases = None
        triggered = False
        m = rule.comparison_method
        if m == AlertRule.ComparisonMethod.ABSOLUTE_THRESHOLD:
            threshold_cases = Decimal(rule.absolute_threshold or 0)
            triggered = observed >= threshold_cases
            if baseline is not None and baseline > 0:
                pct_change = (Decimal(observed) - baseline) / baseline * 100
        else:
            if baseline is None:
                stats.skipped += 1
                stats.log(f"skip {rule.name} / {district.name} / {period}: insufficient baseline periods")
                continue
            if baseline <= 0:
                stats.skipped += 1
                stats.log(f"skip {rule.name} / {district.name} / {period}: zero baseline (use an absolute rule)")
                continue
            pct_change = (Decimal(observed) - baseline) / baseline * 100
            if m == AlertRule.ComparisonMethod.PERCENT_INCREASE:
                threshold_cases = baseline * (Decimal(1) + (rule.percentage_threshold or Decimal(0)) / 100)
                triggered = pct_change >= (rule.percentage_threshold or Decimal(0))
            else:
                threshold_cases = baseline * (rule.multiplier_threshold or Decimal(0))
                triggered = Decimal(observed) >= threshold_cases

        if not triggered:
            continue
        _create_or_update_alert(rule, district, period, observed, baseline, baseline_values, pct_change,
                                threshold_cases, bool(row["demo"]), stats)


def _summary_text(rule, district, period, observed, baseline, pct_change):
    unit = {"WEEKLY": "week", "DAILY": "day", "MONTHLY": "month"}.get(rule.period_type, "period")
    text = f"{rule.disease.name} cases in {district.name} reached {observed} in {period.label}"
    if baseline is not None and pct_change is not None and baseline > 0:
        text += (f" – {pct_change:+.0f}% versus the {rule.baseline_period_count}-{unit} baseline "
                 f"of {baseline:.1f}")
    text += f" (rule: {rule.name}). This is a signal for review, not a confirmed outbreak."
    return text


def _create_or_update_alert(rule, district, period, observed, baseline, baseline_values, pct_change,
                            threshold_cases, is_demo, stats):
    dry = getattr(stats, "dry_run", None)
    if dry is not None:  # rule test: record what would fire, change nothing
        dry.append({"period": period, "district": district, "observed": observed,
                    "baseline": _f(baseline), "pct": _f(pct_change), "threshold": _f(threshold_cases)})
        return
    key = make_dedup_key(rule, district.pk, period)
    now = timezone.now()
    evidence = {
        "algorithm_version": ALGORITHM_VERSION,
        "rule": {
            "id": rule.pk, "name": rule.name, "version": rule.version, "method": rule.comparison_method,
            "absolute_threshold": rule.absolute_threshold,
            "percentage_threshold": _f(rule.percentage_threshold),
            "multiplier_threshold": _f(rule.multiplier_threshold),
            "minimum_current_cases": rule.minimum_current_cases,
            "baseline_period_count": rule.baseline_period_count,
        },
        "window": {"start": period.start_date.isoformat(), "end": period.end_date.isoformat(), "label": period.label},
        "observed_cases": observed,
        "baseline_periods": baseline_values,
        "baseline_mean": _f(baseline),
        "percentage_change": _f(pct_change),
        "threshold_cases": _f(threshold_cases),
        "data_cutoff": now.isoformat(),
        "reports": "approved only",
    }
    summary = _summary_text(rule, district, period, observed, baseline, pct_change)

    existing = Alert.objects.filter(deduplication_key=key).first()
    if existing is not None:
        changed = (existing.observed_cases != observed) or (
            (_f(existing.baseline_cases) or 0) != round(_f(baseline) or 0, 2)
        )
        if changed:
            recalcs = list(existing.evidence.get("recalculations", []))
            recalcs.append({
                "at": now.isoformat(),
                "previous_observed": existing.observed_cases,
                "previous_baseline": _f(existing.baseline_cases),
                "new_observed": observed,
                "new_baseline": _f(baseline),
            })
            evidence["recalculations"] = recalcs
            existing.observed_cases = observed
            existing.baseline_cases = baseline.quantize(Decimal("0.01")) if baseline is not None else None
            existing.percentage_change = pct_change.quantize(Decimal("0.01")) if pct_change is not None else None
            existing.threshold_value = threshold_cases.quantize(Decimal("0.01"))
            existing.evidence = evidence
            existing.signal_summary = summary
            existing.save()
            log_event("alert.recalculated", obj=existing, summary=f"{existing.reference} recalculated after data revision")
            stats.updated += 1
        return

    try:
        with transaction.atomic():
            alert = Alert.objects.create(
                rule=rule, rule_version_snapshot=rule.version, disease=rule.disease, district=district,
                period_type=period.period_type, period_start=period.start_date, period_end=period.end_date,
                observed_cases=observed,
                baseline_cases=baseline.quantize(Decimal("0.01")) if baseline is not None else None,
                threshold_value=threshold_cases.quantize(Decimal("0.01")),
                percentage_change=pct_change.quantize(Decimal("0.01")) if pct_change is not None else None,
                severity=rule.severity, status=Alert.Status.NEW, signal_summary=summary, evidence=evidence,
                deduplication_key=key, is_demo_data=is_demo,
            )
            AlertStatusHistory.objects.create(alert=alert, from_status="", to_status=Alert.Status.NEW,
                                              comment="Signal generated by the early-warning engine.")
            log_event("alert.generated", obj=alert, summary=f"{alert.reference} generated by rule '{rule.name}'",
                      metadata={"rule": rule.pk, "observed": observed})
            notify.notify_new_alert(alert)
    except IntegrityError:  # another process created it first – fine, idempotent
        return
    stats.created += 1


def dry_run_rule(rule, periods):
    """Evaluate one rule over the given periods WITHOUT creating or changing any alert or notification."""
    stats = _Stats()
    stats.dry_run = []
    for period in periods:
        evaluate_rule_for_period(rule, period, stats)
    return stats.dry_run, stats


def run_evaluation(*, triggered_by=None, trigger="manual", periods=None, include_open=False, last_n=None, rules=None):
    """Evaluate active rules and return the finished :class:`EvaluationRun`.

    ``periods``      explicit iterable of ReportingPeriod (default: all closed periods)
    ``include_open`` also evaluate periods that are not closed yet
    ``last_n``       only the most recent N periods per period type
    """
    run = EvaluationRun.objects.create(triggered_by=triggered_by, trigger=trigger)
    stats = _Stats()
    try:
        rule_qs = AlertRule.objects.filter(is_active=True).select_related("disease", "district")
        if rules is not None:
            rule_qs = rule_qs.filter(pk__in=[r.pk for r in rules])
        rule_list = list(rule_qs)
        types = sorted({r.period_type for r in rule_list})
        for ptype in types:
            if periods is not None:
                period_list = [p for p in periods if p.period_type == ptype]
            else:
                qs = ReportingPeriod.objects.filter(period_type=ptype)
                if not include_open:
                    qs = qs.filter(is_closed=True)
                period_list = list(qs.order_by("-start_date")[: last_n or 10_000])
            period_list.sort(key=lambda p: p.start_date)
            for period in period_list:
                stats.periods += 1
                for rule in [r for r in rule_list if r.period_type == ptype]:
                    evaluate_rule_for_period(rule, period, stats)
        run.success = True
    except Exception as exc:  # pragma: no cover - surfaced in the run log
        logger.exception("Alert evaluation failed")
        stats.log(f"ERROR: {exc}")
        run.success = False
    run.finished_at = timezone.now()
    run.periods_evaluated = stats.periods
    run.rules_evaluated = stats.rules
    run.combinations_checked = stats.checked
    run.alerts_created = stats.created
    run.alerts_updated = stats.updated
    run.skipped = stats.skipped
    run.log = "\n".join(stats.lines[-300:])
    run.save()
    log_event("evaluation.run", actor=triggered_by, obj=run,
              summary=f"Evaluation run: {stats.created} created, {stats.updated} updated, {stats.skipped} skipped",
              metadata={"trigger": trigger})
    return run
