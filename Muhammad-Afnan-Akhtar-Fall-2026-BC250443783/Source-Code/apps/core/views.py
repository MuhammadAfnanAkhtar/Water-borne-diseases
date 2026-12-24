import platform
import sys

import django
from django.conf import settings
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
from apps.core.permissions import R, role_required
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
        "gauge": {"value": ctx["completeness"]["value"], "delta": ctx["completeness"]["delta"], "label": "Completeness",
                  "title": "Facility reporting completeness"},
        "scope_label": user.scope_label,
        "can_alerts": perm.can_view_alerts(user),
        "can_evaluate": perm.can_run_evaluation(user),
        "review_url": reverse("surveillance:report_list") + ("?status=SUBMITTED" if perm.can_review_reports(user) else ""),
    })
    return render(request, "core/dashboard.html", ctx)


def _redirect_dashboard(request):
    return redirect("dashboard")


@login_required
def search(request):
    q = request.GET.get("q", "").strip()
    user = request.user
    results = {}
    if len(q) >= 2:
        results["districts"] = perm.scoped_districts(user).filter(Q(name__icontains=q) | Q(code__icontains=q))[:8]
        results["facilities"] = perm.scoped_facilities(user).filter(Q(name__icontains=q) | Q(code__icontains=q))[:8]
        results["diseases"] = Disease.objects.filter(Q(name__icontains=q) | Q(code__icontains=q))[:8]
        if perm.can_view_alerts(user):
            results["alerts"] = perm.scoped_alerts(user).filter(
                Q(district__name__icontains=q) | Q(disease__name__icontains=q) | Q(signal_summary__icontains=q))[:8]
        results["reports"] = perm.scoped_reports(user).filter(
            Q(facility__name__icontains=q) | Q(disease__name__icontains=q))[:8]
    total = sum(len(list(v)) for v in results.values())
    return render(request, "core/search.html", {"q": q, "results": results, "total": total})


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
