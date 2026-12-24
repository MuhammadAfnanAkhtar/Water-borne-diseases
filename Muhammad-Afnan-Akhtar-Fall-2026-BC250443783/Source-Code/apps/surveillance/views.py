import datetime

from django.contrib import messages
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.audit.services import log_event
from apps.core import permissions as perm
from apps.core.pagination import paginate
from apps.core.permissions import R, role_required
from apps.notifications.services import notify

from .filters import filter_options, filter_reports
from .forms import PeriodForm, ReportForm, ReviewForm
from .models import DiseaseReport, ReportRevision, ReportingPeriod

Status = DiseaseReport.Status


def _report_or_404(request, pk):
    return get_object_or_404(perm.scoped_reports(request.user), pk=pk)


def _can_edit(user, report):
    """Reporters edit their own facility's reports; administrators may edit any. Period must be open."""
    return (perm.can_edit_reports(user) and report.is_editable and not report.period.is_closed)


# ---------------------------------------------------------------- list / detail
@role_required(*perm.ALL_ROLES)
def report_list(request):
    qs, labels = filter_reports(request)
    page = paginate(request, qs, 14)
    ctx = {
        "page": page, "filter_labels": labels, "opts": filter_options(request.user),
        "g": request.GET, "can_create": perm.can_edit_reports(request.user),
        "total": page.paginator.count,
        "review_count": perm.scoped_reports(request.user).filter(status=Status.SUBMITTED).count() if perm.can_review_reports(request.user) else 0,
    }
    return render(request, "surveillance/report_list.html", ctx)


@role_required(*perm.ALL_ROLES)
def report_detail(request, pk):
    report = _report_or_404(request, pk)
    user = request.user
    can_review = perm.can_review_reports(user) and (
        user.is_super_admin or user.district_id == report.facility.district_id
    )
    ctx = {
        "report": report, "revisions": report.revisions.select_related("changed_by"),
        "can_edit": _can_edit(user, report) and (user.is_super_admin or user.facility_id == report.facility_id),
        "can_submit": _can_edit(user, report) and (user.is_super_admin or user.facility_id == report.facility_id),
        "can_approve": can_review and report.status == Status.SUBMITTED,
        "review_form": ReviewForm(),
    }
    ctx["can_return"] = can_review and report.status == Status.APPROVED
    return render(request, "surveillance/report_detail.html", ctx)


# ---------------------------------------------------------------- create / edit / submit
@role_required(R.SUPER_ADMIN, R.FACILITY_REPORTER)
def report_create(request):
    form = ReportForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        report = form.save(commit=False)
        report.created_by = request.user
        report.status = Status.DRAFT
        report.save()
        log_event("report.created", request=request, obj=report, summary=f"Draft report created: {report}")
        if "submit" in request.POST:
            return _do_submit(request, report)
        messages.success(request, "Draft saved. Submit it when the weekly counts are final.")
        return redirect("surveillance:report_detail", pk=report.pk)
    return render(request, "surveillance/report_form.html", {"form": form, "is_new": True})


@role_required(R.SUPER_ADMIN, R.FACILITY_REPORTER)
def report_edit(request, pk):
    report = _report_or_404(request, pk)
    if request.user.is_reporter and request.user.facility_id != report.facility_id:
        raise Http404
    if not _can_edit(request.user, report):
        messages.error(request, "This report can no longer be edited. Approved reports are immutable – ask a reviewer to return it for correction.")
        return redirect("surveillance:report_detail", pk=report.pk)
    previous = report.snapshot()
    was_submitted_before = report.status in (Status.REJECTED, Status.RETURNED)
    form = ReportForm(request.POST or None, instance=report, user=request.user)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            obj = form.save(commit=False)
            if was_submitted_before:
                obj.version_number = report.version_number + 1
            obj.save()
            if was_submitted_before and obj.snapshot() != previous:
                ReportRevision.objects.create(
                    report=obj, revision_number=obj.version_number - 1, previous_values=previous,
                    new_values=obj.snapshot(), reason=request.POST.get("reason", "") or "Corrected after review.",
                    changed_by=request.user,
                )
            log_event("report.updated", request=request, obj=obj, summary=f"Report updated: {obj}")
        if "submit" in request.POST:
            return _do_submit(request, obj)
        messages.success(request, "Changes saved.")
        return redirect("surveillance:report_detail", pk=obj.pk)
    return render(request, "surveillance/report_form.html", {"form": form, "is_new": False, "report": report,
                                                             "needs_reason": was_submitted_before})


def _do_submit(request, report):
    if report.period.is_closed:
        messages.error(request, "This reporting period is closed.")
        return redirect("surveillance:report_detail", pk=report.pk)
    if report.status not in DiseaseReport.EDITABLE_STATUSES:
        messages.error(request, "Only draft, rejected or returned reports can be submitted.")
        return redirect("surveillance:report_detail", pk=report.pk)
    report.status = Status.SUBMITTED
    report.submitted_by = request.user
    report.submitted_at = timezone.now()
    report.reviewed_by = None
    report.reviewed_at = None
    report.save()
    log_event("report.submitted", request=request, obj=report, summary=f"Report submitted: {report}")
    notify.notify_report_submitted(report)
    messages.success(request, "Report submitted for review.")
    return redirect("surveillance:report_detail", pk=report.pk)


@role_required(R.SUPER_ADMIN, R.FACILITY_REPORTER)
@require_POST
def report_submit(request, pk):
    report = _report_or_404(request, pk)
    if request.user.is_reporter and request.user.facility_id != report.facility_id:
        raise Http404
    return _do_submit(request, report)


# ---------------------------------------------------------------- review
@role_required(R.SUPER_ADMIN, R.DISTRICT_OFFICER)
@require_POST
def report_review(request, pk):
    report = _report_or_404(request, pk)
    user = request.user
    if not user.is_super_admin and user.district_id != report.facility.district_id:
        raise Http404
    form = ReviewForm(request.POST)
    if not form.is_valid():
        messages.error(request, "; ".join(e for errs in form.errors.values() for e in errs))
        return redirect("surveillance:report_detail", pk=report.pk)
    action, comment = form.cleaned_data["action"], form.cleaned_data["comment"].strip()
    if action in ("approve", "reject") and report.status != Status.SUBMITTED:
        messages.error(request, "Only submitted reports can be approved or rejected.")
        return redirect("surveillance:report_detail", pk=report.pk)
    if action == "return" and report.status != Status.APPROVED:
        messages.error(request, "Only approved reports can be returned for correction.")
        return redirect("surveillance:report_detail", pk=report.pk)
    new_status = {"approve": Status.APPROVED, "reject": Status.REJECTED, "return": Status.RETURNED}[action]
    report.status = new_status
    report.reviewed_by = user
    report.reviewed_at = timezone.now()
    report.review_comment = comment
    report.save()
    log_event(f"report.{action}", request=request, obj=report, summary=f"Report {new_status.lower()}: {report}",
              metadata={"comment": comment[:300]})
    notify.notify_report_reviewed(report, user, new_status, comment)
    if new_status == Status.APPROVED and report.period.is_closed:
        # late approval for an already closed period: re-evaluate so the signal is not missed
        try:
            from apps.early_warning.services.engine import run_evaluation
            run_evaluation(triggered_by=user, trigger="late_approval", periods=[report.period])
        except Exception:  # pragma: no cover
            pass
    messages.success(request, f"Report {new_status.lower()}.")
    nxt = request.POST.get("next")
    if nxt and nxt.startswith("/") and not nxt.startswith("//"):
        return redirect(nxt)
    return redirect("surveillance:report_detail", pk=report.pk)


# ---------------------------------------------------------------- revision history
@role_required(*perm.ALL_ROLES)
def report_history(request):
    qs = ReportRevision.objects.filter(report__in=perm.scoped_reports(request.user)).select_related(
        "report", "report__facility", "report__disease", "report__period", "changed_by")
    page = paginate(request, qs, 15)
    return render(request, "surveillance/report_history.html", {"page": page})


# ---------------------------------------------------------------- reporting periods (admin)
@role_required(R.SUPER_ADMIN)
def period_list(request):
    qs = ReportingPeriod.objects.all()
    state = request.GET.get("state", "")
    if state == "open":
        qs = qs.filter(is_closed=False)
    elif state == "closed":
        qs = qs.filter(is_closed=True)
    page = paginate(request, qs, 14)
    return render(request, "surveillance/period_list.html", {"page": page, "state": state, "form": PeriodForm()})


@role_required(R.SUPER_ADMIN)
@require_POST
def period_create(request):
    form = PeriodForm(request.POST)
    if form.is_valid():
        period = form.save()
        log_event("period.created", request=request, obj=period, summary=f"Reporting period created: {period}")
        messages.success(request, f"Reporting period {period} created.")
    else:
        messages.error(request, "; ".join(e for errs in form.errors.values() for e in errs))
    return redirect("surveillance:period_list")


@role_required(R.SUPER_ADMIN)
@require_POST
def period_generate(request):
    """Create any missing weekly periods up to and including the current week."""
    today = timezone.localdate()
    monday = today - datetime.timedelta(days=today.weekday())
    created = 0
    for i in range(0, 8):
        start = monday - datetime.timedelta(weeks=i)
        _, was_created = ReportingPeriod.objects.get_or_create(
            period_type="WEEKLY", start_date=start, end_date=start + datetime.timedelta(days=6),
            defaults={"label": ReportingPeriod.default_label("WEEKLY", start), "is_closed": start < monday},
        )
        created += int(was_created)
    log_event("period.generated", request=request, object_type="ReportingPeriod", summary=f"{created} weekly period(s) generated")
    messages.success(request, f"{created} weekly period(s) created." if created else "All recent weekly periods already exist.")
    return redirect("surveillance:period_list")


@role_required(R.SUPER_ADMIN)
@require_POST
def period_toggle(request, pk):
    period = get_object_or_404(ReportingPeriod, pk=pk)
    period.is_closed = not period.is_closed
    period.save(update_fields=["is_closed"])
    log_event("period.closed" if period.is_closed else "period.reopened", request=request, obj=period,
              summary=f"Reporting period {period} {'closed' if period.is_closed else 'reopened'}")
    if period.is_closed and request.POST.get("evaluate"):
        from apps.early_warning.services.engine import run_evaluation
        run = run_evaluation(triggered_by=request.user, trigger="period_close", periods=[period])
        messages.success(request, f"Period closed and evaluated: {run.alerts_created} new alert(s).")
    else:
        messages.success(request, f"Period {period} {'closed' if period.is_closed else 'reopened'}.")
    return redirect("surveillance:period_list")
