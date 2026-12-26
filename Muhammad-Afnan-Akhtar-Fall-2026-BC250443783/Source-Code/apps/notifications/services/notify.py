"""In-app notification helpers (e-mail is optional and can never block or erase the in-app record)."""
import logging

from django.conf import settings
from django.core.mail import send_mail
from django.urls import reverse

from apps.accounts.models import User
from apps.core import settings_store
from apps.notifications.models import Notification

logger = logging.getLogger(__name__)


def notify(recipients, title, message="", *, kind=Notification.Kind.SYSTEM, alert=None, severity="", link_url="", email=False):
    """Create one in-app notification per unique active recipient."""
    seen, rows = set(), []
    for user in recipients:
        if user is None or user.pk in seen or not user.is_active:
            continue
        seen.add(user.pk)
        rows.append(Notification(
            recipient=user, alert=alert, title=title[:200], message=message, notification_type=kind,
            severity=severity, link_url=link_url,
        ))
    if rows:
        Notification.objects.bulk_create(rows)
    if email and settings_store.get_bool("email_notifications"):
        for row in rows:
            if row.recipient.email:
                try:
                    send_mail(f"[Early Warnings] {title}", message or title, settings.DEFAULT_FROM_EMAIL,
                              [row.recipient.email], fail_silently=True)
                except Exception:  # pragma: no cover - never block the workflow
                    logger.exception("E-mail notification failed")
    return len(rows)


def alert_audience(alert):
    """District officers of the alert's district plus central analysts."""
    return list(User.objects.filter(is_active=True).filter(
        role=User.Role.CENTRAL_ANALYST
    )) + list(User.objects.filter(is_active=True, role=User.Role.DISTRICT_OFFICER, district_id=alert.district_id))


def notify_new_alert(alert):
    return notify(
        alert_audience(alert),
        f"{alert.get_severity_display()} signal: {alert.disease.name} in {alert.district.name}",
        alert.signal_summary,
        kind=Notification.Kind.ALERT, alert=alert, severity=alert.severity,
        link_url=reverse("early_warning:alert_detail", args=[alert.pk]),
        email=alert.severity in ("HIGH", "CRITICAL"),
    )


def notify_status_change(alert, actor, old_status, new_status, comment=""):
    recipients = [alert.assigned_to] + list(
        User.objects.filter(is_active=True, role=User.Role.DISTRICT_OFFICER, district_id=alert.district_id)
    )
    recipients = [u for u in recipients if u is not None and (actor is None or u.pk != actor.pk)]
    who = actor.display_name if actor else "System"
    label = alert.get_status_display()
    return notify(
        recipients,
        f"{alert.reference} is now {label.lower()}",
        f"{who} changed {alert.disease.name} · {alert.district.name} from "
        f"{old_status.replace('_', ' ').title()} to {label}." + (f" Note: {comment}" if comment else ""),
        kind=Notification.Kind.STATUS, alert=alert, severity=alert.severity,
        link_url=reverse("early_warning:alert_detail", args=[alert.pk]),
    )


def notify_assignment(alert, actor, assignee):
    if assignee is None or (actor is not None and assignee.pk == actor.pk):
        return 0
    return notify(
        [assignee], f"{alert.reference} assigned to you",
        f"{alert.disease.name} signal in {alert.district.name} needs your investigation.",
        kind=Notification.Kind.ASSIGNMENT, alert=alert, severity=alert.severity,
        link_url=reverse("early_warning:alert_detail", args=[alert.pk]), email=True,
    )


def notify_report_submitted(report):
    officers = User.objects.filter(is_active=True, role=User.Role.DISTRICT_OFFICER, district_id=report.facility.district_id)
    return notify(
        officers, f"Report awaiting review: {report.disease.name}",
        f"{report.facility.name} submitted {report.disease.name} for {report.period}.",
        kind=Notification.Kind.REPORT, link_url=reverse("surveillance:report_detail", args=[report.pk]),
    )


def notify_report_reviewed(report, actor, decision, comment=""):
    recipients = [report.submitted_by or report.created_by]
    verb = {"APPROVED": "approved", "REJECTED": "rejected", "RETURNED": "returned for correction"}.get(decision, decision.lower())
    return notify(
        recipients, f"Report {verb}: {report.disease.name}",
        f"{actor.display_name} {verb} your {report.disease.name} report for {report.period}."
        + (f" Comment: {comment}" if comment else ""),
        kind=Notification.Kind.REPORT, link_url=reverse("surveillance:report_detail", args=[report.pk]),
    )
