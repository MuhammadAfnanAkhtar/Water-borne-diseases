from django.shortcuts import render

from apps.core import permissions as perm
from apps.core.permissions import R, role_required
from apps.diseases.models import Disease
from apps.locations.models import Province

from .services import queries

ROLES = (R.SUPER_ADMIN, R.DISTRICT_OFFICER, R.CENTRAL_ANALYST)


def _disease_from(request, default_first=True):
    code = request.GET.get("disease", "")
    disease = Disease.objects.filter(code=code, is_active=True).first() if code else None
    if disease is None and default_first:
        disease = Disease.objects.filter(is_active=True).order_by("name").first()
    return disease


def _common(request):
    return {
        "diseases": Disease.objects.filter(is_active=True).order_by("name"),
        "provinces": Province.choices,
        "districts": perm.scoped_districts(request.user).order_by("name"),
        "g": request.GET,
    }


@role_required(*ROLES)
def trends(request):
    disease = _disease_from(request)
    weeks = int(request.GET.get("weeks", 26)) if request.GET.get("weeks", "26").isdigit() else 26
    weeks = min(max(weeks, 4), 52)
    group = request.GET.get("group", "weekly")
    if group not in ("weekly", "monthly"):
        group = "weekly"
    province = request.GET.get("province", "") if request.GET.get("province", "") in Province.values else ""
    district_id = int(request.GET["district"]) if request.GET.get("district", "").isdigit() else None
    data = queries.trend_data(request.user, disease, weeks=weeks, province=province, district_id=district_id, group=group)
    points = data["points"]
    chart = {
        "labels": [p["label"] for p in points], "height": 320, "title": f"{disease.name if disease else ''} cases",
        "series": [
            {"name": "Approved cases", "values": [p["cases"] for p in points], "area": True},
            {"name": "Confirmed", "values": [p["confirmed"] for p in points]},
            {"name": "Baseline (moving mean)", "values": data["baseline"], "dashed": True},
        ],
    }
    heat = queries.district_heatmap(user=request.user, disease=disease, weeks=min(weeks, 16), province=province)
    heat["title"] = "Weekly cases by district"
    ctx = _common(request) | {
        "disease": disease, "weeks": weeks, "group": group, "summary": data["summary"], "chart": chart,
        "heat": heat, "province": province, "district_id": district_id, "active": "trends",
        "period_text": (f"{data['periods'][0].start_date:%d %b %Y} – {data['periods'][-1].end_date:%d %b %Y}" if data["periods"] else "No closed periods"),
    }
    return render(request, "analytics/trends.html", ctx)


@role_required(*ROLES)
def comparison(request):
    disease = _disease_from(request, default_first=False)
    weeks = int(request.GET["weeks"]) if request.GET.get("weeks", "").isdigit() and int(request.GET["weeks"]) in (1, 4, 8) else 4
    data = queries.district_comparison(request.user, disease, weeks=weeks)
    items = []
    top = max([r["rate"] or 0 for r in data["rows"]] or [1]) or 1
    for r in data["rows"][:15]:
        items.append({
            "label": r["district"].name, "sublabel": f"{r['cases']:,} cases · {r['district'].get_province_display()}",
            "value": r["rate"] or 0, "max": top, "badge": (f"{r['change']:+.0f}%" if r["change"] is not None else ""),
            "color": "var(--danger)" if (r["change"] or 0) >= 50 else "var(--accent)",
        })
    ctx = _common(request) | {
        "disease": disease, "weeks": weeks, "rows": data["rows"], "active": "comparison",
        "chart": {"items": items, "title": "Cases per 100,000 population (weekly average)", "suffix": " /100k"},
        "period_text": (f"{data['current'][0].start_date:%d %b} – {data['current'][-1].end_date:%d %b %Y}" if data["current"] else "No closed periods"),
    }
    return render(request, "analytics/comparison.html", ctx)


@role_required(*ROLES)
def completeness(request):
    weeks = int(request.GET["weeks"]) if request.GET.get("weeks", "").isdigit() and 2 <= int(request.GET["weeks"]) <= 26 else 8
    data = queries.completeness_report(request.user, weeks=weeks)
    weekly = data["weekly"]
    line = {
        "labels": [w["period"].short_label for w in weekly], "height": 260, "title": "Facility reporting completeness",
        "series": [{"name": "Facilities reporting (%)", "values": [w["pct"] for w in weekly], "area": True}],
        "yMin": 0, "yMax": 100, "suffix": "%",
    }
    bars = {"items": [{"label": r["district"].name, "sublabel": f"{r['facilities']} facilities", "value": r["avg"], "max": 100,
                       "color": "var(--ok)" if r["avg"] >= 90 else ("var(--warn)" if r["avg"] >= 75 else "var(--danger)")}
                      for r in data["districts"][:15]], "title": "Average completeness by district", "suffix": "%"}
    overall = round(sum(w["pct"] for w in weekly if w["pct"] is not None) / max(len([w for w in weekly if w["pct"] is not None]), 1), 1)
    ctx = _common(request) | {"weeks": weeks, "line": line, "bars": bars, "rows": data["districts"], "overall": overall, "active": "completeness",
                                       "overall_gauge": {"value": overall, "label": "Average completeness", "caption": f"Last {weeks} weeks", "unit": "%", "size": 200}}
    return render(request, "analytics/completeness.html", ctx)


@role_required(*ROLES)
def map_view(request):
    disease = _disease_from(request, default_first=False)
    weeks = int(request.GET["weeks"]) if request.GET.get("weeks", "").isdigit() and int(request.GET["weeks"]) in (1, 4) else 1
    districts, periods = queries.map_data(request.user, disease, weeks=weeks)
    ranked = sorted(districts, key=lambda d: -d["value"])[:10]
    ctx = _common(request) | {
        "disease": disease, "weeks": weeks, "ranked": ranked, "active": "map",
        "map": {"districts": districts, "height": 560, "legend": True,
                "valueLabel": disease.name if disease else "All diseases",
                "title": f"Pakistan – {disease.name if disease else 'all diseases'}: cases and open alerts by district"},
        "period_text": (f"{periods[0].start_date:%d %b} – {periods[-1].end_date:%d %b %Y}" if periods else "No closed periods"),
    }
    return render(request, "analytics/map.html", ctx)
