"""Shared filtering for report lists and exports so both always agree (FR-ANA-07)."""
import datetime

from django.db.models import Q

from apps.core import permissions as perm
from apps.diseases.models import Disease
from apps.locations.models import District, Facility, Province

from .models import DiseaseReport, ReportingPeriod


def _parse_date(value):
    try:
        return datetime.date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def filter_reports(request):
    """Return (queryset, human-readable filter list, filter option context)."""
    user = request.user
    qs = perm.scoped_reports(user)
    g = request.GET
    labels = []
    disease = g.get("disease", "")
    if disease.isdigit():
        qs = qs.filter(disease_id=int(disease))
        d = Disease.objects.filter(pk=int(disease)).first()
        labels.append(f"Disease: {d.name if d else disease}")
    status = g.get("status", "")
    if status in DiseaseReport.Status.values:
        qs = qs.filter(status=status)
        labels.append(f"Status: {status.title()}")
    period = g.get("period", "")
    if period.isdigit():
        qs = qs.filter(period_id=int(period))
        p = ReportingPeriod.objects.filter(pk=int(period)).first()
        labels.append(f"Period: {p.label if p else period}")
    province = g.get("province", "")
    if province in Province.values and not user.is_reporter:
        qs = qs.filter(facility__district__province=province)
        labels.append(f"Province: {dict(Province.choices)[province]}")
    district = g.get("district", "")
    if district.isdigit() and not user.is_reporter:
        qs = qs.filter(facility__district_id=int(district))
        dd = District.objects.filter(pk=int(district)).first()
        labels.append(f"District: {dd.name if dd else district}")
    facility = g.get("facility", "")
    if facility.isdigit() and not user.is_reporter:
        qs = qs.filter(facility_id=int(facility))
        labels.append("Facility filter applied")
    d_from, d_to = _parse_date(g.get("from")), _parse_date(g.get("to"))
    if d_from:
        qs = qs.filter(period__start_date__gte=d_from)
        labels.append(f"From: {d_from:%d %b %Y}")
    if d_to:
        qs = qs.filter(period__end_date__lte=d_to)
        labels.append(f"To: {d_to:%d %b %Y}")
    q = g.get("q", "").strip()
    if q:
        qs = qs.filter(Q(facility__name__icontains=q) | Q(disease__name__icontains=q) | Q(facility__district__name__icontains=q))
        labels.append(f"Search: {q}")
    return qs, labels


def filter_options(user):
    return {
        "diseases": Disease.objects.filter(is_active=True).order_by("name"),
        "periods": ReportingPeriod.objects.order_by("-start_date")[:60],
        "districts": perm.scoped_districts(user).order_by("name"),
        "provinces": Province.choices,
        "statuses": DiseaseReport.Status.choices,
    }
