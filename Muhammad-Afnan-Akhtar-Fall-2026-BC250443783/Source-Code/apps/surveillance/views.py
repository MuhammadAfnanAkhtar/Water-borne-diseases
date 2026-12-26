import datetime

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.audit.services import log_event
from apps.core import permissions as perm
from apps.core import settings_store
from apps.core.pagination import paginate
from apps.core.permissions import R, role_required
from apps.diseases.models import Disease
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
    if new_status == Status.APPROVED and report.period.is_closed and settings_store.get_bool("recheck_on_late_approval"):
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


# ---------------------------------------------------------------- weekly entry (one screen, every disease)
ENTRY_FIELDS = (("total", "case_count", "Total cases"), ("suspected", "suspected_count", "Suspected"),
                ("confirmed", "confirmed_count", "Confirmed"), ("hosp", "hospitalized_count", "Hospitalised"),
                ("deaths", "deaths_count", "Deaths"))


def _parse_count(raw):
    """'' -> None (not reported); otherwise a non-negative integer. Raises ValueError on bad input."""
    raw = (raw or "").strip()
    if raw == "":
        return None
    if not raw.isdigit():
        raise ValueError("Enter a whole number, 0 or more.")
    return int(raw)


@role_required(R.SUPER_ADMIN, R.FACILITY_REPORTER)
def report_bulk(request):
    """Enter or update every disease for one facility and one week on a single screen.

    A blank row means "not reported" and is skipped; zero must be typed explicitly, so missing data
    is never mistaken for zero cases.
    """
    user = request.user
    facilities = list(perm.scoped_facilities(user).filter(is_active=True).order_by("name"))
    if user.is_reporter:
        facility = user.facility
        if facility is None:
            messages.error(request, "Your account is not linked to a facility. Ask an administrator to assign one.")
            return redirect("surveillance:report_list")
    else:
        fid = request.POST.get("facility") or request.GET.get("facility")
        facility = next((f for f in facilities if str(f.pk) == str(fid)), None)
    periods = list(ReportingPeriod.objects.filter(is_closed=False).order_by("-start_date"))
    pid = request.POST.get("period") or request.GET.get("period")
    period = next((p for p in periods if str(p.pk) == str(pid)), periods[0] if periods else None)

    diseases = list(Disease.objects.filter(is_active=True).order_by("name"))
    existing, previous = {}, {}
    if facility and period:
        existing = {r.disease_id: r for r in DiseaseReport.objects.filter(facility=facility, period=period)}
        prev_period = ReportingPeriod.objects.filter(period_type=period.period_type, start_date__lt=period.start_date).order_by("-start_date").first()
        if prev_period:
            previous = {r.disease_id: r.case_count for r in
                        DiseaseReport.objects.filter(facility=facility, period=prev_period).exclude(status=Status.DRAFT)}

    rows = []
    for d in diseases:
        rep = existing.get(d.pk)
        locked = bool(rep) and not rep.is_editable
        vals = {}
        for key, attr, _label in ENTRY_FIELDS:
            vals[key] = "" if rep is None or getattr(rep, attr) is None else str(getattr(rep, attr))
        rows.append({"disease": d, "report": rep, "locked": locked, "vals": vals, "error": "", "last": previous.get(d.pk)})

    if request.method == "POST" and facility and period:
        if period.is_closed:
            messages.error(request, "This reporting period is closed.")
            return redirect("surveillance:report_bulk")
        submit_now = "submit" in request.POST
        parsed, has_error = [], False
        for row in rows:
            if row["locked"]:
                continue
            key = f"d{row['disease'].pk}"
            raw = {k: request.POST.get(f"{key}-{k}", "") for k, _a, _l in ENTRY_FIELDS}
            row["vals"] = {k: v.strip() for k, v in raw.items()}
            if all(v == "" for v in row["vals"].values()):
                continue
            try:
                nums = {attr: _parse_count(raw[k]) for k, attr, _l in ENTRY_FIELDS}
                if nums["case_count"] is None:
                    raise ValueError("Enter the total cases (type 0 if there were none).")
                obj = row["report"] or DiseaseReport(facility=facility, disease=row["disease"], period=period)
                for attr, value in nums.items():
                    setattr(obj, attr, value)
                obj.full_clean(validate_unique=False, exclude=["created_by", "submitted_by", "reviewed_by",
                                                               "submitted_at", "reviewed_at"])
                parsed.append((row, obj))
            except ValueError as exc:
                row["error"] = str(exc); has_error = True
            except ValidationError as exc:
                row["error"] = "; ".join(m for msgs in exc.message_dict.values() for m in msgs); has_error = True
        if not parsed and not has_error:
            messages.info(request, "Nothing to save. Fill in at least one row.")
        elif has_error:
            messages.error(request, "Some rows need attention. Nothing was saved yet.")
        else:
            saved = submitted = 0
            with transaction.atomic():
                for row, obj in parsed:
                    rep = row["report"]
                    was_returned = bool(rep) and rep.status in (Status.REJECTED, Status.RETURNED)
                    previous_values = DiseaseReport.objects.get(pk=rep.pk).snapshot() if rep else None
                    if rep is None:
                        obj.created_by = user
                        obj.status = Status.DRAFT
                    elif was_returned:
                        obj.version_number = rep.version_number + 1
                    obj.save()
                    if rep is None:
                        log_event("report.created", request=request, obj=obj, summary=f"Draft report created: {obj}")
                    else:
                        if was_returned and previous_values != obj.snapshot():
                            ReportRevision.objects.create(
                                report=obj, revision_number=obj.version_number - 1, previous_values=previous_values,
                                new_values=obj.snapshot(), reason="Corrected after review (weekly entry).", changed_by=user)
                        log_event("report.updated", request=request, obj=obj, summary=f"Report updated: {obj}")
                    saved += 1
                    if submit_now:
                        obj.status = Status.SUBMITTED
                        obj.submitted_by = user
                        obj.submitted_at = timezone.now()
                        obj.reviewed_by = None
                        obj.reviewed_at = None
                        obj.save()
                        log_event("report.submitted", request=request, obj=obj, summary=f"Report submitted: {obj}")
                        notify.notify_report_submitted(obj)
                        submitted += 1
            if submit_now:
                messages.success(request, f"{submitted} report(s) submitted for review.")
            else:
                messages.success(request, f"{saved} draft report(s) saved. Submit them when the weekly counts are final.")
            qs = f"?period={period.pk}" + (f"&facility={facility.pk}" if not user.is_reporter else "")
            return redirect(reverse("surveillance:report_bulk") + qs)
    ctx = {"facility": facility, "period": period, "periods": periods, "facilities": facilities, "rows": rows,
           "fields": ENTRY_FIELDS, "is_reporter": user.is_reporter}
    return render(request, "surveillance/report_bulk.html", ctx)


# ---------------------------------------------------------------- review queue
def _usual_cases(report):
    """Average of the last four approved weeks for the same facility and disease (None if no history)."""
    vals = list(DiseaseReport.objects.filter(
        facility_id=report.facility_id, disease_id=report.disease_id, status=Status.APPROVED,
        period__start_date__lt=report.period.start_date).order_by("-period__start_date").values_list("case_count", flat=True)[:4])
    return round(sum(vals) / len(vals), 1) if vals else None


@role_required(R.SUPER_ADMIN, R.DISTRICT_OFFICER)
def review_queue(request):
    qs = perm.scoped_reports(request.user).filter(status=Status.SUBMITTED)
    g = request.GET
    if g.get("disease", "").isdigit():
        qs = qs.filter(disease_id=int(g["disease"]))
    if g.get("period", "").isdigit():
        qs = qs.filter(period_id=int(g["period"]))
    if g.get("facility", "").isdigit():
        qs = qs.filter(facility_id=int(g["facility"]))
    qs = qs.order_by("submitted_at", "pk")
    page = paginate(request, qs, 20)
    rows = []
    for r in list(page):
        usual = _usual_cases(r)
        unusual = usual is not None and r.case_count >= 2 * usual and r.case_count - usual >= 10
        rows.append({"report": r, "usual": usual, "unusual": unusual})
    base = perm.scoped_reports(request.user).filter(status=Status.SUBMITTED)
    ctx = {
        "page": page, "rows": rows, "g": g, "total": page.paginator.count,
        "diseases": Disease.objects.filter(pk__in=base.values("disease_id")).order_by("name"),
        "periods": ReportingPeriod.objects.filter(pk__in=base.values("period_id")).order_by("-start_date"),
        "facilities": perm.scoped_facilities(request.user).filter(pk__in=base.values("facility_id")).order_by("name"),
    }
    return render(request, "surveillance/review_queue.html", ctx)


@role_required(R.SUPER_ADMIN, R.DISTRICT_OFFICER)
@require_POST
def review_bulk(request):
    """Approve several submitted reports at once. Rejecting or returning needs a comment, so it stays on the detail page."""
    ids = [int(i) for i in request.POST.getlist("ids") if i.isdigit()]
    nxt = request.POST.get("next", "")
    target = nxt if nxt.startswith("/") and not nxt.startswith("//") else reverse("surveillance:review_queue")
    if not ids:
        messages.error(request, "Select at least one report.")
        return redirect(target)
    reports = list(perm.scoped_reports(request.user).filter(pk__in=ids, status=Status.SUBMITTED))
    closed_periods = {}
    with transaction.atomic():
        for report in reports:
            report.status = Status.APPROVED
            report.reviewed_by = request.user
            report.reviewed_at = timezone.now()
            report.review_comment = ""
            report.save()
            log_event("report.approve", request=request, obj=report, summary=f"Report approved: {report}",
                      metadata={"bulk": True})
            notify.notify_report_reviewed(report, request.user, Status.APPROVED, "")
            if report.period.is_closed:
                closed_periods[report.period_id] = report.period
    if closed_periods and settings_store.get_bool("recheck_on_late_approval"):
        try:
            from apps.early_warning.services.engine import run_evaluation
            run_evaluation(triggered_by=request.user, trigger="late_approval", periods=list(closed_periods.values()))
        except Exception:  # pragma: no cover
            pass
    skipped = len(ids) - len(reports)
    msg = f"{len(reports)} report(s) approved."
    if skipped:
        msg += f" {skipped} skipped (already reviewed or outside your scope)."
    messages.success(request, msg)
    return redirect(target)
