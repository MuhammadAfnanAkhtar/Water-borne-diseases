"""Read-only analytics over *approved* reports, always scoped to what the user may see."""
import datetime
from collections import defaultdict

from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce
from django.urls import reverse
from django.utils import timezone

from apps.core import permissions as perm
from apps.diseases.models import Disease
from apps.early_warning.models import SEVERITY_RANK, Alert
from apps.locations.models import District, Province
from apps.surveillance.models import DiseaseReport, ReportingPeriod

APPROVED = DiseaseReport.Status.APPROVED
PROVINCE_NAMES = dict(Province.choices)


# ---------------------------------------------------------------- periods
def closed_periods(n=12, ptype="WEEKLY"):
    """Last ``n`` closed periods in chronological order."""
    rows = list(ReportingPeriod.objects.filter(period_type=ptype, is_closed=True).order_by("-start_date")[:n])
    rows.reverse()
    return rows


def open_period(ptype="WEEKLY"):
    return ReportingPeriod.objects.filter(period_type=ptype, is_closed=False).order_by("-start_date").first()


def pct_change(current, previous):
    if previous in (None, 0) or current is None:
        return None
    return round((current - previous) / previous * 100, 1)


# ---------------------------------------------------------------- base querysets
def approved_reports(user, *, disease=None, province=None, district_id=None, periods=None):
    qs = perm.scoped_reports(user).filter(status=APPROVED)
    if disease is not None:
        qs = qs.filter(disease=disease)
    if province:
        qs = qs.filter(facility__district__province=province)
    if district_id:
        qs = qs.filter(facility__district_id=district_id)
    if periods is not None:
        qs = qs.filter(period__in=periods)
    return qs.order_by()  # clear Meta.ordering so GROUP BY / DISTINCT queries stay clean


def series_by_period(user, periods, **filters):
    """{period_id: {'cases','confirmed','deaths','hosp','reports'}} for approved reports."""
    rows = (
        approved_reports(user, periods=periods, **filters)
        .values("period_id")
        .annotate(
            cases=Sum("case_count"), confirmed=Sum(Coalesce("confirmed_count", 0)),
            deaths=Sum(Coalesce("deaths_count", 0)), hosp=Sum(Coalesce("hospitalized_count", 0)), reports=Count("id"),
        )
    )
    return {r["period_id"]: r for r in rows}


def total_cases(user, periods, **filters):
    value = approved_reports(user, periods=periods, **filters).aggregate(t=Sum("case_count"))["t"]
    return int(value or 0)


# ---------------------------------------------------------------- facility completeness
def facility_completeness(user, period):
    """(reporting_facilities, expected_facilities) for one period – any non-draft report counts as reporting."""
    facilities = perm.scoped_facilities(user).filter(is_active=True)
    expected = facilities.count()
    if not expected or period is None:
        return 0, expected
    reporting = (
        perm.scoped_reports(user).filter(period=period)
        .exclude(status=DiseaseReport.Status.DRAFT)
        .order_by().values("facility_id").distinct().count()
    )
    return min(reporting, expected), expected


def completeness_pct(user, period):
    reporting, expected = facility_completeness(user, period)
    return (round(reporting / expected * 100, 1) if expected else None), reporting, expected


# ---------------------------------------------------------------- dashboard
def dashboard_context(user, disease_code=None, weeks=12):
    """Everything the glass dashboard shows, scoped to ``user``."""
    ctx = {}
    periods = closed_periods(weeks + 1)
    last = periods[-1] if periods else None
    prev = periods[-2] if len(periods) > 1 else None
    chart_periods = periods[-weeks:]
    disease = Disease.objects.filter(code=disease_code).first() if disease_code else None
    ctx["selected_disease"] = disease
    ctx["last_period"] = last
    ctx["open_period"] = open_period()

    series = series_by_period(user, chart_periods, disease=disease)
    labels, confirmed, other = [], [], []
    for p in chart_periods:
        row = series.get(p.pk)
        cases = int(row["cases"]) if row else 0
        conf = min(int(row["confirmed"]), cases) if row else 0
        labels.append(p.short_label)
        confirmed.append(conf)
        other.append(cases - conf)
    ctx["chart"] = {
        "labels": labels,
        "series": [{"name": "Confirmed", "key": "confirmed", "values": confirmed},
                   {"name": "Suspected / other", "key": "other", "values": other}],
        "highlight": "max", "height": 300, "title": "Weekly approved cases",
    }
    last_row = series.get(last.pk) if last else None
    prev_row = series.get(prev.pk) if prev else None
    cases_last = int(last_row["cases"]) if last_row else 0
    cases_prev = int(prev_row["cases"]) if prev_row else None
    conf_last = int(last_row["confirmed"]) if last_row else 0
    conf_prev = int(prev_row["confirmed"]) if prev_row else None
    baseline_periods = periods[-5:-1]
    baseline_vals = [int(series[p.pk]["cases"]) for p in baseline_periods if p.pk in series]
    ctx["cases_last"] = cases_last
    ctx["cases_change"] = pct_change(cases_last, cases_prev)
    ctx["confirmed_last"] = conf_last
    ctx["confirmed_change"] = pct_change(conf_last, conf_prev)
    ctx["baseline_avg"] = round(sum(baseline_vals) / len(baseline_vals)) if baseline_vals else None

    # reporting status / completeness
    cur = ctx["open_period"]
    reporting_now, expected = facility_completeness(user, cur)
    ctx["status_pct"] = round(reporting_now / expected * 100) if expected else 0
    ctx["status_reporting"], ctx["status_expected"] = reporting_now, expected
    if cur:
        days_left = (cur.end_date - timezone.localdate()).days
        ctx["closes_in"] = max(days_left, 0)
        ctx["closes_text"] = (f"Closes {cur.end_date:%a %d %b}" if days_left > 0 else "Closing today" if days_left == 0 else "Awaiting closure")
    c_pct, c_rep, c_exp = completeness_pct(user, last)
    p_pct, _, _ = completeness_pct(user, prev)
    ctx["completeness"] = {
        "value": c_pct or 0, "delta": (f"{c_pct - p_pct:+.1f} pts" if c_pct is not None and p_pct is not None else ""),
        "reporting": c_rep, "expected": c_exp,
    }
    ctx["reports_last"] = perm.scoped_reports(user).filter(period=last).exclude(status="DRAFT").count() if last else 0
    ctx["deaths_last"] = int(last_row["deaths"]) if last_row else 0

    # alerts / reviews
    if perm.can_view_alerts(user):
        alerts = perm.scoped_alerts(user)
        active = alerts.filter(status__in=Alert.OPEN_STATUSES)
        ctx["active_alerts"] = active.count()
        ctx["urgent_alerts"] = active.filter(severity__in=["HIGH", "CRITICAL"]).count()
        ctx["recent_alerts"] = list(alerts.order_by("-generated_at")[:6])
    reports = perm.scoped_reports(user)
    ctx["pending_reviews"] = reports.filter(status="SUBMITTED").count()
    ctx["my_drafts"] = reports.filter(status="DRAFT").count()
    ctx["needs_action"] = reports.filter(status__in=["REJECTED", "RETURNED"]).count()
    ctx["recent_reports"] = list(reports.order_by("-updated_at")[:6])
    return ctx


# ---------------------------------------------------------------- trends
def trend_data(user, disease, *, weeks=26, province="", district_id=None, group="weekly"):
    periods = closed_periods(weeks)
    filters = {"disease": disease, "province": province or None, "district_id": district_id}
    series = series_by_period(user, periods, **filters)
    points = []
    for p in periods:
        row = series.get(p.pk)
        points.append({
            "period": p, "label": p.short_label, "start": p.start_date,
            "cases": int(row["cases"]) if row else None,
            "confirmed": int(row["confirmed"]) if row else None,
            "deaths": int(row["deaths"]) if row else None,
        })
    if group == "monthly":
        buckets = defaultdict(lambda: {"cases": 0, "confirmed": 0, "deaths": 0, "seen": False})
        order = []
        for pt in points:
            key = (pt["start"].year, pt["start"].month)
            if key not in buckets:
                order.append(key)
            b = buckets[key]
            if pt["cases"] is not None:
                b["seen"] = True
                b["cases"] += pt["cases"]
                b["confirmed"] += pt["confirmed"]
                b["deaths"] += pt["deaths"]
        points = [{
            "label": datetime.date(y, m, 1).strftime("%b %y"), "start": datetime.date(y, m, 1),
            "cases": buckets[(y, m)]["cases"] if buckets[(y, m)]["seen"] else None,
            "confirmed": buckets[(y, m)]["confirmed"] if buckets[(y, m)]["seen"] else None,
            "deaths": buckets[(y, m)]["deaths"] if buckets[(y, m)]["seen"] else None,
        } for (y, m) in order]
    # 4-point moving baseline (mean of previous four observed points)
    baseline = []
    for i, pt in enumerate(points):
        prev = [q["cases"] for q in points[max(0, i - 4):i] if q["cases"] is not None]
        baseline.append(round(sum(prev) / len(prev), 1) if len(prev) >= 2 else None)
    observed = [pt["cases"] for pt in points if pt["cases"] is not None]
    summary = {
        "total": sum(observed), "peak": max(observed) if observed else 0,
        "peak_label": next((pt["label"] for pt in points if pt["cases"] == (max(observed) if observed else None)), "–"),
        "deaths": sum(pt["deaths"] or 0 for pt in points),
        "latest": observed[-1] if observed else 0,
        "change": pct_change(observed[-1], observed[-2]) if len(observed) > 1 else None,
    }
    return {"points": points, "baseline": baseline, "summary": summary, "periods": periods}


def district_heatmap(user, disease, *, weeks=12, province="", limit=14):
    """Rows = districts (ranked by total), cols = weeks; None = no approved report that week."""
    periods = closed_periods(weeks)
    qs = approved_reports(user, disease=disease, province=province or None, periods=periods)
    rows = qs.values("facility__district_id", "period_id").annotate(t=Sum("case_count"))
    cell = {(r["facility__district_id"], r["period_id"]): int(r["t"] or 0) for r in rows}
    totals = defaultdict(int)
    for (did, _pid), v in cell.items():
        totals[did] += v
    ranked = sorted(totals, key=lambda d: -totals[d])[:limit]
    names = {d.pk: d.name for d in District.objects.filter(pk__in=ranked)}
    return {
        "cols": [p.short_label for p in periods],
        "rows": [{"label": names.get(did, str(did)), "values": [cell.get((did, p.pk)) for p in periods]} for did in ranked],
    }


# ---------------------------------------------------------------- district comparison
def district_comparison(user, disease, *, weeks=4):
    periods = closed_periods(weeks * 2)
    current, previous = periods[-weeks:], periods[:-weeks]
    cur_rows = (approved_reports(user, disease=disease, periods=current)
                .values("facility__district_id").annotate(t=Sum("case_count"), deaths=Sum(Coalesce("deaths_count", 0))))
    prev_rows = (approved_reports(user, disease=disease, periods=previous)
                 .values("facility__district_id").annotate(t=Sum("case_count"))) if previous else []
    cur = {r["facility__district_id"]: r for r in cur_rows}
    prev = {r["facility__district_id"]: int(r["t"] or 0) for r in prev_rows}
    open_alerts = defaultdict(int)
    if perm.can_view_alerts(user):
        aq = perm.scoped_alerts(user).filter(status__in=Alert.OPEN_STATUSES)
        if disease is not None:
            aq = aq.filter(disease=disease)
        for row in aq.values("district_id").annotate(n=Count("id")):
            open_alerts[row["district_id"]] = row["n"]
    districts = {d.pk: d for d in perm.scoped_districts(user)}
    rows = []
    for did, d in districts.items():
        r = cur.get(did)
        if r is None:
            continue
        cases = int(r["t"] or 0)
        rate = round(cases / (d.population / 100000.0) / max(len(current), 1), 2) if d.population else None
        rows.append({
            "district": d, "cases": cases, "deaths": int(r["deaths"] or 0), "rate": rate,
            "previous": prev.get(did), "change": pct_change(cases, prev.get(did)), "alerts": open_alerts.get(did, 0),
        })
    rows.sort(key=lambda x: -(x["rate"] if x["rate"] is not None else x["cases"]))
    return {"rows": rows, "current": current, "previous": previous}


# ---------------------------------------------------------------- completeness
def completeness_report(user, *, weeks=8):
    periods = closed_periods(weeks)
    facilities = list(perm.scoped_facilities(user).filter(is_active=True))
    by_district = defaultdict(list)
    for f in facilities:
        by_district[f.district_id].append(f.pk)
    rows = (perm.scoped_reports(user).filter(period__in=periods).exclude(status="DRAFT")
            .order_by().values("period_id", "facility_id").distinct())
    reported = defaultdict(set)
    for r in rows:
        reported[r["period_id"]].add(r["facility_id"])
    weekly = []
    for p in periods:
        expected = len(facilities)
        got = len(reported[p.pk] & {f.pk for f in facilities})
        weekly.append({"period": p, "pct": round(got / expected * 100, 1) if expected else None, "reporting": got, "expected": expected})
    districts = {d.pk: d for d in perm.scoped_districts(user)}
    out = []
    for did, fids in by_district.items():
        pcts = []
        for p in periods:
            pcts.append(len(reported[p.pk] & set(fids)) / len(fids) * 100)
        avg = round(sum(pcts) / len(pcts), 1) if pcts else 0
        out.append({"district": districts[did], "facilities": len(fids), "avg": avg, "latest": round(pcts[-1], 1) if pcts else 0})
    out.sort(key=lambda r: r["avg"])
    return {"weekly": weekly, "districts": out, "periods": periods}


# ---------------------------------------------------------------- map
def map_data(user, disease=None, *, weeks=1):
    periods = closed_periods(weeks)
    rows = (approved_reports(user, disease=disease, periods=periods)
            .values("facility__district_id").annotate(t=Sum("case_count")))
    cases = {r["facility__district_id"]: int(r["t"] or 0) for r in rows}
    sev = {}
    if perm.can_view_alerts(user):
        aq = perm.scoped_alerts(user).filter(status__in=Alert.OPEN_STATUSES)
        if disease is not None:
            aq = aq.filter(disease=disease)
        for a in aq.values("district_id", "severity"):
            if SEVERITY_RANK[a["severity"]] > SEVERITY_RANK.get(sev.get(a["district_id"], ""), 0):
                sev[a["district_id"]] = a["severity"]
    out = []
    for d in perm.scoped_districts(user):
        if d.latitude is None or d.longitude is None:
            continue
        v = cases.get(d.pk)
        out.append({
            "id": d.pk, "name": d.name, "province": d.province, "lat": d.latitude, "lon": d.longitude,
            "value": v if v is not None else 0, "severity": sev.get(d.pk, "none"),
            "subtitle": ("" if v is not None else "no approved report"),
            "population": d.population, "href": reverse("locations:district_detail", args=[d.pk]),
        })
    return out, periods
