from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.html import format_html

from apps.core import permissions as perm

from apps.accounts.models import User
from apps.core.crud import CrudConfig, build_crud, cell

from .forms import DistrictForm, FacilityForm
from .models import District, Facility, Province

ADMIN = (User.Role.SUPER_ADMIN,)


def _state_cell(obj):
    return cell("Active" if obj.is_active else "Inactive", "badge", "on" if obj.is_active else "off")


district_cfg = CrudConfig(
    model=District, form_class=DistrictForm, title="Districts", singular="district", namespace="locations",
    subtitle="Administrative districts that facilities report from. Districts are deactivated, never deleted.",
    row_headers=["Code", "District", "Province", "Population", "Facilities", "Status"],
    row_builder=lambda d: [
        cell(d.code, "muted"), cell(d.name, "strong", href=reverse("locations:district_detail", args=[d.pk])), cell(d.get_province_display()),
        cell(f"{d.population:,}" if d.population else "–"), cell(str(d.facilities.count())), _state_cell(d),
    ],
    roles=ADMIN, search_fields=("name", "code"), icon="map-pin",
    filters=[{"name": "province", "label": "Province", "field": "province", "choices": lambda: list(Province.choices)}],
)

facility_cfg = CrudConfig(
    model=Facility, form_class=FacilityForm, title="Facilities", singular="facility", namespace="locations",
    subtitle="Health facilities that submit weekly disease reports. Each facility belongs to one district.",
    row_headers=["Code", "Facility", "Type", "District", "Status"],
    row_builder=lambda f: [
        cell(f.code, "muted"), cell(f.name, "strong"), cell(f.get_facility_type_display()),
        cell(f"{f.district.name}"), _state_cell(f),
    ],
    roles=ADMIN, search_fields=("name", "code", "district__name"), icon="building",
    queryset=lambda: Facility.objects.select_related("district"),
    filters=[{"name": "district", "label": "District", "field": "district_id",
              "choices": lambda: [(d.pk, d.name) for d in District.objects.order_by("name")]}],
)

district_list, district_create, district_edit, district_toggle = build_crud(district_cfg)
facility_list, facility_create, facility_edit, facility_toggle = build_crud(facility_cfg)


# ---------------------------------------------------------------- district profile (every role, scoped)
@perm.role_required(*perm.ALL_ROLES)
def district_detail(request, pk):
    """One-page picture of a district: cases, open alerts, facilities and a disease trend."""
    from apps.analytics.services import queries as q
    from apps.diseases.models import Disease
    from apps.early_warning.models import Alert
    from apps.surveillance.models import DiseaseReport

    user = request.user
    district = get_object_or_404(perm.scoped_districts(user), pk=pk)
    periods = q.closed_periods(12)
    last = periods[-1] if periods else None
    prev = periods[-2] if len(periods) > 1 else None

    def by_disease(period):
        if period is None:
            return {}
        rows = (q.approved_reports(user, district_id=district.pk, periods=[period])
                .values("disease_id").annotate(t=Sum("case_count"), d=Sum(Coalesce("deaths_count", 0))))
        return {r["disease_id"]: r for r in rows}

    now, before = by_disease(last), by_disease(prev)
    diseases = list(Disease.objects.filter(is_active=True).order_by("name"))
    table = []
    for d in diseases:
        cur = int(now.get(d.pk, {}).get("t") or 0)
        old = int(before.get(d.pk, {}).get("t") or 0) if prev else None
        table.append({"disease": d, "cases": cur, "deaths": int(now.get(d.pk, {}).get("d") or 0),
                      "previous": old, "change": q.pct_change(cur, old) if old is not None else None})
    table.sort(key=lambda r: -r["cases"])

    code = request.GET.get("disease") or (table[0]["disease"].code if table and table[0]["cases"] else (diseases[0].code if diseases else ""))
    selected = next((d for d in diseases if d.code == code), diseases[0] if diseases else None)
    chart = None
    if selected and periods:
        series = q.series_by_period(user, periods, disease=selected, district_id=district.pk)
        chart = {"labels": [p.short_label for p in periods], "height": 240,
                 "series": [{"name": f"{selected.name} cases", "values": [int(series.get(p.pk, {}).get("cases", 0) or 0) for p in periods], "area": True}]}

    facilities = list(district.facilities.filter(is_active=True).order_by("name"))
    submitted = {}
    if last:
        rows = (perm.scoped_reports(user).filter(period=last, facility__district=district).exclude(status=DiseaseReport.Status.DRAFT)
                .order_by().values("facility_id").annotate(n=Count("id")))
        submitted = {r["facility_id"]: r["n"] for r in rows}
    fac_rows = [{"facility": f, "reports": submitted.get(f.pk, 0)} for f in facilities]
    pct, reporting, expected = q.completeness_pct(user, last) if last else (None, 0, len(facilities))
    alerts = []
    if perm.can_view_alerts(user):
        alerts = list(perm.scoped_alerts(user).filter(district=district, status__in=Alert.OPEN_STATUSES).order_by("-generated_at")[:6])
    ctx = {
        "district": district, "last": last, "table": table, "diseases": diseases, "selected": selected, "chart": chart,
        "fac_rows": fac_rows, "alerts": alerts, "completeness": pct, "total_cases": sum(r["cases"] for r in table),
        "total_deaths": sum(r["deaths"] for r in table), "facility_count": len(facilities),
        "open_alerts": len(alerts), "can_alerts": perm.can_view_alerts(user),
    }
    return render(request, "locations/district_detail.html", ctx)
