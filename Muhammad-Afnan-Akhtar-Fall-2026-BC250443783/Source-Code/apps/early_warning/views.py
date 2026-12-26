from django.contrib import messages
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from apps.accounts.models import User
from apps.analytics.services import queries
from apps.audit.services import log_event
from apps.core import permissions as perm
from apps.core.crud import CrudConfig, build_crud, cell
from apps.core.pagination import paginate
from apps.core.permissions import R, role_required
from apps.diseases.models import Disease
from apps.locations.models import District, Province

from .forms import AlertRuleForm, InvestigationForm, TransitionForm
from .models import Alert, AlertRule, EvaluationRun, Investigation, Severity
from .services import workflow
from .services.engine import dry_run_rule, run_evaluation

VIEW_ROLES = (R.SUPER_ADMIN, R.DISTRICT_OFFICER, R.CENTRAL_ANALYST)


# ---------------------------------------------------------------- alert list
def filter_alerts(request):
    qs = perm.scoped_alerts(request.user)
    g = request.GET
    labels = []
    sev = g.get("severity", "")
    if sev in Severity.values:
        qs = qs.filter(severity=sev)
        labels.append(f"Severity: {sev.title()}")
    state = g.get("status", "open" if "status" not in g else "")
    if state == "open":
        qs = qs.filter(status__in=Alert.OPEN_STATUSES)
        labels.append("Open alerts")
    elif state == "closed":
        qs = qs.filter(status__in=Alert.CLOSED_STATUSES)
        labels.append("Closed alerts")
    elif state in Alert.Status.values:
        qs = qs.filter(status=state)
        labels.append(f"Status: {state.replace('_', ' ').title()}")
    if g.get("disease", "").isdigit():
        qs = qs.filter(disease_id=int(g["disease"]))
        labels.append("Disease filter")
    if g.get("province", "") in Province.values:
        qs = qs.filter(district__province=g["province"])
        labels.append(f"Province: {dict(Province.choices)[g['province']]}")
    if g.get("district", "").isdigit():
        qs = qs.filter(district_id=int(g["district"]))
        labels.append("District filter")
    q = g.get("q", "").strip()
    if q:
        qs = qs.filter(Q(district__name__icontains=q) | Q(disease__name__icontains=q) | Q(signal_summary__icontains=q))
        labels.append(f"Search: {q}")
    if g.get("mine") == "1":
        qs = qs.filter(assigned_to=request.user)
        labels.append("Assigned to me")
    return qs, labels


@role_required(*VIEW_ROLES)
def alert_list(request):
    qs, labels = filter_alerts(request)
    base = perm.scoped_alerts(request.user).filter(status__in=Alert.OPEN_STATUSES)
    sev_counts = {r["severity"]: r["n"] for r in base.order_by().values("severity").annotate(n=Count("id"))}
    page = paginate(request, qs, 12)
    ctx = {
        "page": page, "filter_labels": labels, "g": request.GET, "total": page.paginator.count,
        "sev_counts": [(v, l, sev_counts.get(v, 0)) for v, l in reversed(Severity.choices)],
        "diseases": Disease.objects.filter(is_active=True).order_by("name"),
        "districts": perm.scoped_districts(request.user).order_by("name"),
        "provinces": Province.choices, "statuses": Alert.Status.choices,
        "can_evaluate": perm.can_run_evaluation(request.user),
        "default_state": request.GET.get("status", "open"),
    }
    return render(request, "early_warning/alert_list.html", ctx)


# ---------------------------------------------------------------- alert detail
@role_required(*VIEW_ROLES)
def alert_detail(request, pk):
    alert = get_object_or_404(perm.scoped_alerts(request.user), pk=pk)
    user = request.user
    trend = queries.trend_data(user, alert.disease, weeks=16, district_id=alert.district_id)
    labels = [p["label"] for p in trend["points"]]
    values = [p["cases"] for p in trend["points"]]
    highlight = next((i for i, p in enumerate(trend["points"]) if p.get("period") and p["period"].start_date == alert.period_start), None)
    chart = {
        "labels": labels, "height": 260, "title": f"{alert.disease.name} – {alert.district.name}",
        "series": [{"name": "Approved cases", "values": values, "area": True},
                   {"name": "Baseline (4-week mean)", "values": trend["baseline"], "dashed": True}],
        "markers": ([{"index": highlight, "label": "Signal"}] if highlight is not None else []),
    }
    assignable = []
    if workflow.user_can_manage(user, alert):
        assignable = User.objects.filter(is_active=True).filter(
            Q(role=R.SUPER_ADMIN) | Q(role=R.DISTRICT_OFFICER, district_id=alert.district_id)
        ).order_by("last_name", "username")
    can_note = workflow.user_can_manage(user, alert) and alert.status in ("ASSIGNED", "UNDER_INVESTIGATION", "ESCALATED")
    ctx = {
        "alert": alert, "chart": chart, "history": alert.history.select_related("changed_by"),
        "investigations": alert.investigations.select_related("investigator"),
        "actions": workflow.next_actions(alert, user), "assignable": assignable,
        "can_note": can_note, "inv_form": InvestigationForm(),
        "evidence": alert.evidence or {},
        "related": perm.scoped_alerts(user).filter(district=alert.district).exclude(pk=alert.pk).order_by("-period_end")[:4],
        "can_reassign": workflow.user_can_manage(user, alert) and alert.status in ("ASSIGNED", "UNDER_INVESTIGATION", "ESCALATED"),
    }
    return render(request, "early_warning/alert_detail.html", ctx)


@role_required(R.SUPER_ADMIN, R.DISTRICT_OFFICER)
@require_POST
def alert_action(request, pk):
    alert = get_object_or_404(perm.scoped_alerts(request.user), pk=pk)
    form = TransitionForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Invalid request.")
        return redirect("early_warning:alert_detail", pk=pk)
    action = form.cleaned_data["action"]
    assignee = None
    if form.cleaned_data.get("assignee"):
        assignee = User.objects.filter(pk=form.cleaned_data["assignee"], is_active=True).first()
    try:
        workflow.transition(alert, action, request.user, form.cleaned_data.get("comment", ""), assignee=assignee)
        messages.success(request, "Alert updated.")
    except workflow.WorkflowError as exc:
        messages.error(request, str(exc))
    return redirect("early_warning:alert_detail", pk=pk)


@role_required(R.SUPER_ADMIN, R.DISTRICT_OFFICER)
@require_POST
def alert_assign(request, pk):
    alert = get_object_or_404(perm.scoped_alerts(request.user), pk=pk)
    assignee = User.objects.filter(pk=request.POST.get("assignee") or 0, is_active=True).first()
    if assignee is None:
        messages.error(request, "Choose an investigator.")
        return redirect("early_warning:alert_detail", pk=pk)
    try:
        workflow.reassign(alert, assignee, request.user, request.POST.get("comment", ""))
        messages.success(request, f"Alert reassigned to {assignee.display_name}.")
    except workflow.WorkflowError as exc:
        messages.error(request, str(exc))
    return redirect("early_warning:alert_detail", pk=pk)


@role_required(R.SUPER_ADMIN, R.DISTRICT_OFFICER)
@require_POST
def alert_investigation(request, pk):
    alert = get_object_or_404(perm.scoped_alerts(request.user), pk=pk)
    form = InvestigationForm(request.POST)
    if form.is_valid():
        try:
            workflow.add_investigation(alert, request.user, form.cleaned_data["finding"],
                                       form.cleaned_data["action_taken"], form.cleaned_data["outcome"])
            messages.success(request, "Investigation note added.")
        except workflow.WorkflowError as exc:
            messages.error(request, str(exc))
    else:
        messages.error(request, "Please check the investigation form.")
    return redirect("early_warning:alert_detail", pk=pk)


@role_required(R.SUPER_ADMIN, R.CENTRAL_ANALYST)
@require_POST
def evaluate(request):
    run = run_evaluation(triggered_by=request.user, trigger="manual", last_n=int(request.POST.get("last") or 4))
    if run.success:
        messages.success(request, f"Evaluation finished: {run.alerts_created} new alert(s), {run.alerts_updated} updated, {run.skipped} combinations skipped.")
    else:
        messages.error(request, "Evaluation failed – see the run log under System status.")
    nxt = request.POST.get("next", "")
    if nxt.startswith("/") and not nxt.startswith("//"):
        return redirect(nxt)
    return redirect("early_warning:alert_list")


@role_required(*VIEW_ROLES)
def alert_board(request):
    """Kanban-style overview: one column per workflow stage, newest and most severe first."""
    import datetime
    from django.utils import timezone

    qs = perm.scoped_alerts(request.user).select_related("district", "disease", "assigned_to")
    g = request.GET
    if g.get("severity") in Severity.values:
        qs = qs.filter(severity=g["severity"])
    if g.get("mine") == "1":
        qs = qs.filter(assigned_to=request.user)
    if g.get("province", "") in Province.values:
        qs = qs.filter(district__province=g["province"])
    rank = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    cutoff = timezone.now() - datetime.timedelta(days=30)
    stages = [("NEW", "New"), ("ACKNOWLEDGED", "Acknowledged"), ("ASSIGNED", "Assigned"),
              ("UNDER_INVESTIGATION", "Under investigation"), ("ESCALATED", "Escalated")]
    columns = []
    for value, label in stages:
        items = sorted(qs.filter(status=value), key=lambda a: (rank.get(a.severity, 9), -a.generated_at.timestamp()))
        columns.append({"value": value, "label": label, "items": items[:25], "count": len(items), "more": len(items) > 25})
    closed = list(qs.filter(status__in=Alert.CLOSED_STATUSES, updated_at__gte=cutoff).order_by("-updated_at")[:25])
    columns.append({"value": "CLOSED", "label": "Closed (30 days)", "items": closed, "count": len(closed), "more": False})
    ctx = {"columns": columns, "g": g, "provinces": Province.choices, "severities": list(reversed(Severity.choices)),
           "total_open": sum(c["count"] for c in columns[:-1])}
    return render(request, "early_warning/alert_board.html", ctx)


# ---------------------------------------------------------------- rules (admin CRUD)
def _rule_before_save(request, obj, form, is_new):
    if is_new:
        obj.created_by = request.user
    elif set(form.changed_data) & {"comparison_method", "absolute_threshold", "percentage_threshold",
                                   "multiplier_threshold", "minimum_current_cases", "baseline_period_count",
                                   "severity", "disease", "district", "province", "period_type"}:
        obj.version = (obj.version or 1) + 1


rule_cfg = CrudConfig(
    model=AlertRule, form_class=AlertRuleForm, title="Alert rules", singular="rule", namespace="early_warning",
    subtitle="Transparent, configurable thresholds. Values are demonstration defaults, not official public-health thresholds.",
    row_headers=["Rule", "Disease", "Condition", "Min cases", "Baseline", "Severity", "Status"],
    row_builder=lambda r: [
        cell(f"{r.name} · v{r.version}", "strong", href=reverse("early_warning:rule_test", args=[r.pk])), cell(r.disease.name), cell(r.threshold_text),
        cell(str(r.minimum_current_cases)), cell(f"{r.baseline_period_count} periods"),
        cell(r.get_severity_display(), "sev", r.severity),
        cell("Active" if r.is_active else "Paused", "badge", "on" if r.is_active else "off"),
    ],
    roles=(R.SUPER_ADMIN,), search_fields=("name", "disease__name"), icon="sliders",
    queryset=lambda: AlertRule.objects.select_related("disease", "district"),
    filters=[{"name": "severity", "label": "Severity", "field": "severity", "choices": lambda: list(Severity.choices)},
             {"name": "disease", "label": "Disease", "field": "disease_id",
              "choices": lambda: [(d.pk, d.name) for d in Disease.objects.order_by("name")]}],
    before_save=_rule_before_save,
)
rule_list, rule_create, rule_edit, rule_toggle = build_crud(rule_cfg)


@role_required(R.SUPER_ADMIN)
def rule_test(request, pk):
    """Show what a rule WOULD have flagged in recent closed weeks. Nothing is created or notified."""
    from apps.surveillance.models import ReportingPeriod

    rule = get_object_or_404(AlertRule.objects.select_related("disease", "district"), pk=pk)
    weeks = int(request.GET["weeks"]) if request.GET.get("weeks", "").isdigit() and 1 <= int(request.GET["weeks"]) <= 52 else 12
    periods = list(ReportingPeriod.objects.filter(period_type=rule.period_type, is_closed=True).order_by("-start_date")[:weeks])
    periods.reverse()
    hits, stats = dry_run_rule(rule, periods)
    by_period = []
    for p in periods:
        rows = sorted((h for h in hits if h["period"].pk == p.pk), key=lambda h: -h["observed"])
        by_period.append({"period": p, "rows": rows})
    existing = Alert.objects.filter(rule=rule).count()
    ctx = {"rule": rule, "weeks": weeks, "by_period": by_period, "hit_count": len(hits),
           "district_count": len({h["district"].pk for h in hits}), "checked": stats.checked, "skipped": stats.skipped,
           "existing": existing, "period_count": len(periods), "ranges": (4, 8, 12, 26, 52)}
    return render(request, "early_warning/rule_test.html", ctx)
