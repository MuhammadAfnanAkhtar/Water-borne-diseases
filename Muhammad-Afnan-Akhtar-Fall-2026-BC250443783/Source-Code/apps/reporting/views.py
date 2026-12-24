"""CSV / Excel / PDF exports. Every export honours the requester's scope and filters (FR-ANA-07, FR-RPT-04)."""
import csv
import io

from django.conf import settings
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.utils import timezone

from apps.analytics.services import queries
from apps.audit.services import log_event
from apps.core import permissions as perm
from apps.core.permissions import ALL_ROLES, R, role_required
from apps.early_warning.models import Alert
from apps.early_warning.views import filter_alerts
from apps.surveillance.filters import filter_options, filter_reports

MAX_PDF_ROWS = 400

REPORT_HEADERS = ["Period", "Week start", "Province", "District", "Facility", "Disease", "Total cases", "Suspected",
                  "Confirmed", "Hospitalised", "Deaths", "Status", "Submitted by", "Reviewed by", "Version"]
ALERT_HEADERS = ["Reference", "Generated", "Severity", "Status", "Disease", "Province", "District", "Period start",
                 "Period end", "Observed cases", "Baseline", "Change %", "Threshold cases", "Rule", "Assigned to"]


def _meta(request, filters, title):
    lines = [
        f"{settings.PLATFORM_NAME} - {title}",
        f"Generated: {timezone.localtime():%d %b %Y %H:%M} (Asia/Karachi) by {request.user.display_name} ({request.user.get_role_display()})",
        "Filters: " + ("; ".join(filters) if filters else "none (all records you are authorised to see)"),
    ]
    if settings.DEMO_MODE:
        lines.append("DISCLAIMER: This export contains SYNTHETIC DEMONSTRATION DATA. Alerts are signals for review, not confirmed outbreaks.")
    else:
        lines.append("Alerts are signals for review, not confirmed outbreaks.")
    return lines


def _report_rows(qs):
    for r in qs.iterator(chunk_size=500):
        yield [
            r.period.label, r.period.start_date.isoformat(), r.facility.district.get_province_display(), r.facility.district.name,
            r.facility.name, r.disease.name, r.case_count, r.suspected_count if r.suspected_count is not None else "",
            r.confirmed_count if r.confirmed_count is not None else "", r.hospitalized_count if r.hospitalized_count is not None else "",
            r.deaths_count if r.deaths_count is not None else "", r.get_status_display(),
            r.submitted_by.display_name if r.submitted_by else "", r.reviewed_by.display_name if r.reviewed_by else "", r.version_number,
        ]


def _alert_rows(qs):
    for a in qs.iterator(chunk_size=500):
        yield [
            a.reference, timezone.localtime(a.generated_at).strftime("%Y-%m-%d %H:%M"), a.get_severity_display(),
            a.get_status_display(), a.disease.name, a.district.get_province_display(), a.district.name,
            a.period_start.isoformat(), a.period_end.isoformat(), a.observed_cases,
            float(a.baseline_cases) if a.baseline_cases is not None else "",
            float(a.percentage_change) if a.percentage_change is not None else "", float(a.threshold_value),
            a.rule.name, a.assigned_to.display_name if a.assigned_to else "",
        ]


def _csv(request, name, headers, rows, meta):
    resp = HttpResponse(content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="{name}.csv"'
    resp.write("\ufeff")  # BOM so Excel opens UTF-8 correctly
    w = csv.writer(resp)
    for line in meta:
        w.writerow([f"# {line}"])
    w.writerow(headers)
    for row in rows:
        w.writerow(row)
    return resp


def _xlsx(request, name, sheet, headers, rows, meta):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = sheet[:31]
    r = 1
    for i, line in enumerate(meta):
        ws.cell(row=r, column=1, value=line).font = Font(bold=(i == 0), size=12 if i == 0 else 10, color="4A4860")
        r += 1
    r += 1
    head_row = r
    for c, h in enumerate(headers, start=1):
        cell = ws.cell(row=r, column=c, value=h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="7A5AD8")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    widths = [len(str(h)) + 4 for h in headers]
    for row in rows:
        r += 1
        for c, v in enumerate(row, start=1):
            ws.cell(row=r, column=c, value=v)
            widths[c - 1] = min(max(widths[c - 1], len(str(v)) + 2), 46)
    for i, wdt in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = wdt
    ws.freeze_panes = ws.cell(row=head_row + 1, column=1)
    ws.auto_filter.ref = f"A{head_row}:{get_column_letter(len(headers))}{max(r, head_row + 1)}"
    buf = io.BytesIO()
    wb.save(buf)
    resp = HttpResponse(buf.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    resp["Content-Disposition"] = f'attachment; filename="{name}.xlsx"'
    return resp


def _pdf_doc(buf, title):
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.platypus import SimpleDocTemplate

    return SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=28, rightMargin=28, topMargin=30, bottomMargin=28, title=title)


def _pdf_styles():
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet

    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("t", parent=base["Title"], fontName="Helvetica-Bold", fontSize=18, textColor=colors.HexColor("#1d1b2e"), alignment=0, spaceAfter=6),
        "meta": ParagraphStyle("m", parent=base["Normal"], fontSize=8, textColor=colors.HexColor("#4a4860"), leading=11),
        "h2": ParagraphStyle("h2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=12, textColor=colors.HexColor("#6544c4"), spaceBefore=10, spaceAfter=4),
        "body": ParagraphStyle("b", parent=base["Normal"], fontSize=9, leading=12),
    }


def _pdf_table(headers, rows, col_widths=None):
    from reportlab.lib import colors
    from reportlab.platypus import Table, TableStyle

    data = [headers] + [[str(c) for c in row] for row in rows]
    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#7a5ad8")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3effd")]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d9d2f0")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def _pdf_list(request, name, title, headers, rows, meta, pick):
    from reportlab.platypus import Paragraph, Spacer

    rows = list(rows)
    shown = rows[:MAX_PDF_ROWS]
    st = _pdf_styles()
    buf = io.BytesIO()
    doc = _pdf_doc(buf, title)
    story = [Paragraph(title, st["title"])]
    story += [Paragraph(line.replace("&", "&amp;"), st["meta"]) for line in meta[1:]]
    story.append(Spacer(1, 8))
    story.append(_pdf_table([headers[i] for i in pick], [[row[i] for i in pick] for row in shown]))
    if len(rows) > len(shown):
        story.append(Spacer(1, 6))
        story.append(Paragraph(f"Showing the first {len(shown)} of {len(rows)} rows. Download the Excel or CSV export for the full list.", st["meta"]))
    doc.build(story)
    resp = HttpResponse(buf.getvalue(), content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="{name}.pdf"'
    return resp


FMT = ("csv", "xlsx", "pdf")


@role_required(*ALL_ROLES)
def export_reports(request, fmt):
    if fmt not in FMT:
        raise Http404
    qs, labels = filter_reports(request)
    meta = _meta(request, labels, "Disease report export")
    name = f"disease-reports-{timezone.localdate():%Y%m%d}"
    log_event("export.reports", request=request, object_type="DiseaseReport", summary=f"Reports exported as {fmt.upper()}", metadata={"filters": labels})
    if fmt == "csv":
        return _csv(request, name, REPORT_HEADERS, _report_rows(qs), meta)
    if fmt == "xlsx":
        return _xlsx(request, name, "Disease reports", REPORT_HEADERS, _report_rows(qs), meta)
    return _pdf_list(request, name, "Disease report export", REPORT_HEADERS, _report_rows(qs[:MAX_PDF_ROWS + 1]), meta, [0, 3, 4, 5, 6, 8, 10, 11])


@role_required(R.SUPER_ADMIN, R.DISTRICT_OFFICER, R.CENTRAL_ANALYST)
def export_alerts(request, fmt):
    if fmt not in FMT:
        raise Http404
    qs, labels = filter_alerts(request)
    meta = _meta(request, labels, "Early-warning alert export")
    name = f"alerts-{timezone.localdate():%Y%m%d}"
    log_event("export.alerts", request=request, object_type="Alert", summary=f"Alerts exported as {fmt.upper()}", metadata={"filters": labels})
    if fmt == "csv":
        return _csv(request, name, ALERT_HEADERS, _alert_rows(qs), meta)
    if fmt == "xlsx":
        return _xlsx(request, name, "Alerts", ALERT_HEADERS, _alert_rows(qs), meta)
    return _pdf_list(request, name, "Early-warning alert export", ALERT_HEADERS, _alert_rows(qs[:MAX_PDF_ROWS + 1]), meta, [0, 2, 3, 4, 6, 9, 10, 11])


@role_required(*ALL_ROLES)
def export_summary(request):
    """One-page-style situation summary (FR-RPT-03)."""
    from reportlab.platypus import Paragraph, Spacer

    user = request.user
    ctx = queries.dashboard_context(user)
    last = ctx["last_period"]
    st = _pdf_styles()
    buf = io.BytesIO()
    doc = _pdf_doc(buf, "Situation summary")
    story = [Paragraph(f"Situation summary - {last.label if last else 'no closed period'}", st["title"])]
    story += [Paragraph(l.replace("&", "&amp;"), st["meta"]) for l in _meta(request, [f"Scope: {user.scope_label}"], "Situation summary")[1:]]
    story.append(Paragraph("Key indicators", st["h2"]))
    comp = ctx["completeness"]
    story.append(_pdf_table(["Indicator", "Value"], [
        ["Approved cases in latest closed week", f"{ctx['cases_last']:,}"],
        ["Change versus previous week", f"{ctx['cases_change']:+.1f}%" if ctx["cases_change"] is not None else "n/a"],
        ["Confirmed cases", f"{ctx['confirmed_last']:,}"], ["Deaths among reported cases", f"{ctx['deaths_last']:,}"],
        ["Facilities reporting", f"{comp['reporting']} of {comp['expected']} ({comp['value']:.0f}%)"],
        ["Open alerts", str(ctx.get("active_alerts", "n/a"))], ["High / critical open alerts", str(ctx.get("urgent_alerts", "n/a"))],
    ], col_widths=[300, 200]))
    if perm.can_view_alerts(user):
        story.append(Paragraph("Open alerts (most recent)", st["h2"]))
        rows = [[a.reference, a.get_severity_display(), a.disease.name, a.district.name, a.observed_cases,
                 f"{a.percentage_change:+.0f}%" if a.percentage_change is not None else "-", a.get_status_display()]
                for a in perm.scoped_alerts(user).filter(status__in=Alert.OPEN_STATUSES).order_by("-period_end", "-generated_at")[:15]]
        story.append(_pdf_table(["Reference", "Severity", "Disease", "District", "Cases", "Change", "Status"], rows or [["-"] * 7]))
        story.append(Spacer(1, 6))
        story.append(Paragraph("Alerts are signals that require human review; they are not confirmed outbreaks.", st["meta"]))
    doc.build(story)
    log_event("export.summary", request=request, object_type="Summary", summary="Situation summary PDF generated")
    resp = HttpResponse(buf.getvalue(), content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="situation-summary-{timezone.localdate():%Y%m%d}.pdf"'
    return resp


@role_required(*ALL_ROLES)
def export_center(request):
    return render(request, "reporting/export_center.html", {"opts": filter_options(request.user), "g": request.GET,
                                                           "can_alerts": perm.can_view_alerts(request.user)})
