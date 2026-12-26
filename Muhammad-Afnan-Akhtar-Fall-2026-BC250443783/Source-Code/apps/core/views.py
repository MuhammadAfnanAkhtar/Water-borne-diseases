import platform
import sys

import django
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import connection
from django.db.models import Q
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.analytics.services import queries
from apps.audit.models import AuditEvent
from apps.core import permissions as perm
from apps.core import settings_store
from apps.core.permissions import R, role_required
from apps.core.templatetags.ewp import sev_class, status_class
from apps.diseases.models import Disease
from apps.early_warning.models import Alert, AlertRule, EvaluationRun
from apps.locations.models import District, Facility
from apps.surveillance.models import DiseaseReport, ReportingPeriod


def home(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return render(request, "core/home.html", {
        "districts_count": District.objects.filter(is_active=True).count() if _tables_ready() else 0,
    })


def _tables_ready():
    try:
        return "locations_district" in connection.introspection.table_names()
    except Exception:  # pragma: no cover
        return False


def _greeting(user):
    hour = timezone.localtime().hour
    word = "morning" if hour < 12 else "afternoon" if hour < 17 else "evening"
    return f"Good {word}, {user.first_name or user.username}!"


def _stat_cards(user, ctx):
    reports = perm.scoped_reports(user)
    if user.is_reporter:
        cur = ctx.get("open_period")
        in_period = reports.filter(period=cur).count() if cur else 0
        approved_last = reports.filter(period=ctx["last_period"], status="APPROVED").count() if ctx.get("last_period") else 0
        return [
            {"icon": "clipboard", "value": in_period, "label": "Reports started this week", "href": reverse("surveillance:report_list")},
            {"icon": "edit", "value": ctx["my_drafts"], "label": "Drafts waiting to be submitted", "href": reverse("surveillance:report_list") + "?status=DRAFT"},
            {"icon": "alert", "value": ctx["needs_action"], "label": "Returned for correction", "href": reverse("surveillance:report_list") + "?status=REJECTED"},
            {"icon": "check", "value": approved_last, "label": "Approved last week", "href": reverse("surveillance:report_list") + "?status=APPROVED"},
        ]
    cases = {"icon": "pulse", "value": f"{ctx['cases_last']:,}", "label": "Approved cases last week", "href": reverse("analytics:trends")}
    alerts = {"icon": "bell", "value": ctx.get("active_alerts", 0),
              "label": f"Open alerts · {ctx.get('urgent_alerts', 0)} high or critical", "href": reverse("early_warning:alert_list")}
    reviews = {"icon": "inbox", "value": ctx["pending_reviews"], "label": "Reports awaiting review",
               "href": reverse("surveillance:report_list") + "?status=SUBMITTED"}
    if user.is_district_officer:
        comp = {"icon": "pie", "value": f"{ctx['completeness']['value']:.0f}%", "label": "Facilities reported last week",
                "href": reverse("analytics:completeness")}
        return [cases, alerts, reviews, comp]
    fac = {"icon": "building", "value": f"{ctx['completeness']['reporting']}/{ctx['completeness']['expected']}",
           "label": "Facilities reporting last week", "href": reverse("analytics:completeness")}
    return [cases, alerts, fac, reviews]


@login_required
def dashboard(request):
    user = request.user
    code = request.GET.get("disease", "")
    ctx = queries.dashboard_context(user, disease_code=code or None)
    ctx.update({
        "greeting": _greeting(user),
        "cards": _stat_cards(user, ctx),
        "diseases": Disease.objects.filter(is_active=True).order_by("name"),
        "gauge": {"value": ctx["completeness"]["value"], "delta": ctx["completeness"]["delta"], "label": "Completeness", "caption": "vs previous week",
                  "title": "Facility reporting completeness"},
        "scope_label": user.scope_label,
        "can_alerts": perm.can_view_alerts(user),
        "can_evaluate": perm.can_run_evaluation(user),
        "review_url": reverse("surveillance:report_list") + ("?status=SUBMITTED" if perm.can_review_reports(user) else ""),
    })
    return render(request, "core/dashboard.html", ctx)


def _redirect_dashboard(request):
    return redirect("dashboard")


SEARCH_TYPES = (
    ("districts", "Districts", "map-pin"), ("facilities", "Facilities", "building"), ("diseases", "Diseases", "virus"),
    ("alerts", "Alerts", "bell"), ("reports", "Reports", "clipboard"), ("users", "Users", "users"),
)
PER_TYPE_PREVIEW, PER_TYPE_FULL = 6, 40


def _rank(qs, q, field="name"):
    """Names that start with the search text come first, then alphabetical."""
    from django.db.models import Case, IntegerField, Value, When
    return qs.annotate(_r=Case(When(**{f"{field}__istartswith": q}, then=Value(0)), default=Value(1),
                               output_field=IntegerField())).order_by("_r", field)


def _province_codes(q):
    from apps.locations.models import Province
    ql = q.lower()
    return [code for code, label in Province.choices if ql in label.lower() or ql == code.lower()]


@login_required
def search(request):
    """Search every record the signed-in user is allowed to see, grouped by type."""
    from urllib.parse import quote

    q = request.GET.get("q", "").strip()
    only = request.GET.get("type", "")
    user = request.user
    sections = []
    if len(q) >= 2:
        codes = _province_codes(q)
        found = {}
        found["districts"] = _rank(perm.scoped_districts(user).filter(
            Q(name__icontains=q) | Q(code__icontains=q) | Q(province__in=codes)), q)
        found["facilities"] = _rank(perm.scoped_facilities(user).select_related("district").filter(
            Q(name__icontains=q) | Q(code__icontains=q) | Q(district__name__icontains=q) | Q(district__province__in=codes)), q)
        found["diseases"] = _rank(Disease.objects.filter(
            Q(name__icontains=q) | Q(code__icontains=q) | Q(description__icontains=q)), q)
        if perm.can_view_alerts(user):
            found["alerts"] = perm.scoped_alerts(user).select_related("district", "disease").filter(
                Q(district__name__icontains=q) | Q(disease__name__icontains=q) | Q(signal_summary__icontains=q)
            ).order_by("-generated_at")
        found["reports"] = perm.scoped_reports(user).select_related("facility", "disease", "period").filter(
            Q(facility__name__icontains=q) | Q(disease__name__icontains=q) | Q(facility__district__name__icontains=q)
            | Q(period__label__icontains=q)).order_by("-period__start_date")
        if user.is_super_admin:
            found["users"] = _rank(User.objects.filter(
                Q(username__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(email__icontains=q)),
                q, "username")

        def build(key, obj):
            if key == "districts":
                return {"title": obj.name, "sub": obj.get_province_display(), "badge": "",
                        "url": reverse("locations:district_detail", args=[obj.pk])}
            if key == "facilities":
                return {"title": obj.name, "sub": obj.district.name, "badge": "",
                        "url": reverse("surveillance:report_list") + "?q=" + quote(obj.name)}
            if key == "diseases":
                return {"title": obj.name, "sub": obj.get_category_display(), "badge": obj.code,
                        "url": reverse("analytics:trends") + "?disease=" + obj.code}
            if key == "alerts":
                return {"title": f"{obj.disease.name} in {obj.district.name}", "sub": obj.generated_at.strftime("%d %b %Y"),
                        "badge": obj.get_severity_display(), "badge_cls": sev_class(obj.severity),
                        "url": reverse("early_warning:alert_detail", args=[obj.pk])}
            if key == "reports":
                return {"title": f"{obj.disease.name} · {obj.facility.name}", "sub": obj.period.label,
                        "badge": obj.get_status_display(), "badge_cls": status_class(obj.status),
                        "url": reverse("surveillance:report_detail", args=[obj.pk])}
            return {"title": obj.get_full_name() or obj.username, "sub": f"{obj.username} · {obj.get_role_display()}",
                    "badge": "", "url": reverse("accounts:user_edit", args=[obj.pk])}

        for key, label, icon_name in SEARCH_TYPES:
            qs = found.get(key)
            if qs is None or (only and only != key):
                continue
            limit = PER_TYPE_FULL if only == key else PER_TYPE_PREVIEW
            count = qs.count()
            if count:
                sections.append({"key": key, "label": label, "icon": icon_name, "count": count,
                                 "items": [build(key, o) for o in qs[:limit]], "more": count > limit})
        tabs = []
        for key, label, icon_name in SEARCH_TYPES:
            qs = found.get(key)
            if qs is not None:
                tabs.append({"key": key, "label": label, "count": qs.count()})
    else:
        tabs = []
    total = sum(sec["count"] for sec in sections)
    all_total = sum(t["count"] for t in tabs)
    return render(request, "core/search.html", {"q": q, "only": only, "sections": sections, "tabs": tabs,
                                                  "total": total, "all_total": all_total})


@role_required(R.SUPER_ADMIN)
def system_status(request):
    counts = [
        ("Districts", District.objects.count()), ("Facilities", Facility.objects.count()),
        ("Diseases", Disease.objects.count()), ("Users", User.objects.count()),
        ("Reporting periods", ReportingPeriod.objects.count()), ("Disease reports", DiseaseReport.objects.count()),
        ("Alert rules", AlertRule.objects.count()), ("Alerts", Alert.objects.count()),
        ("Audit events", AuditEvent.objects.count()),
    ]
    runs = EvaluationRun.objects.select_related("triggered_by")[:10]
    last_run = EvaluationRun.objects.first()
    return render(request, "core/system_status.html", {
        "counts": counts, "runs": runs, "last_run": last_run,
        "env": [("Django", django.get_version()), ("Python", sys.version.split()[0]), ("Platform", platform.system()),
                ("Database", connection.vendor), ("Time zone", settings.TIME_ZONE),
                ("Demo mode", "On – synthetic data" if settings.DEMO_MODE else "Off"),
                ("E-mail notifications", "Enabled" if settings.EMAIL_NOTIFICATIONS else "In-app only")],
        "open_period": queries.open_period(), "latest_closed": (queries.closed_periods(1) or [None])[-1],
    })


@login_required
def help_page(request):
    """Role-based user guide, glossary and how the alert rules work."""
    rules = list(AlertRule.objects.filter(is_active=True).select_related("disease").order_by("disease__name")[:12])
    today = timezone.localdate()
    iso = today.isocalendar()
    return render(request, "core/help.html", {"rules": rules, "epi_week": iso[1], "epi_year": iso[0], "today": today})


@role_required(R.SUPER_ADMIN)
def system_settings(request):
    """Administrator-editable platform settings. Every value here is actually read by the running system."""
    from apps.audit.services import log_event
    from apps.core.forms import SystemSettingsForm

    initial = {"platform_name": settings_store.get("platform_name"), "platform_tagline": settings_store.get("platform_tagline"),
               "show_demo_banner": settings_store.get_bool("show_demo_banner"),
               "email_notifications": settings_store.get_bool("email_notifications"),
               "recheck_on_late_approval": settings_store.get_bool("recheck_on_late_approval")}
    form = SystemSettingsForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        changed = settings_store.save_many(form.cleaned_data, user=request.user)
        if changed:
            log_event("settings.updated", request=request, object_type="SystemSetting", summary="System settings changed: " + ", ".join(changed),
                      metadata={"changed": changed})
            messages.success(request, "Settings saved.")
        else:
            messages.info(request, "No changes to save.")
        return redirect("core:system_settings")
    return render(request, "core/system_settings.html", {"form": form, "demo_env": settings.DEMO_MODE})
