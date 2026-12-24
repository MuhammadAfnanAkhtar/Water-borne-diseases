"""Alert lifecycle (blueprint section 9). All transitions are validated, scoped, audited and notified."""
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.audit.services import log_event
from apps.core import permissions as perm
from apps.early_warning.models import Alert, AlertStatusHistory, Investigation
from apps.notifications.services import notify

S = Alert.Status

TRANSITIONS = {
    S.NEW: {S.ACKNOWLEDGED},
    S.ACKNOWLEDGED: {S.ASSIGNED},
    S.ASSIGNED: {S.UNDER_INVESTIGATION},
    S.UNDER_INVESTIGATION: {S.ESCALATED, S.RESOLVED, S.DISMISSED},
    S.ESCALATED: {S.UNDER_INVESTIGATION, S.RESOLVED, S.DISMISSED},
    S.RESOLVED: set(),
    S.DISMISSED: set(),
}
REASON_REQUIRED = {S.ESCALATED, S.RESOLVED, S.DISMISSED}


class WorkflowError(Exception):
    """Raised for invalid or unauthorised alert actions; message is safe to show to the user."""


def user_can_manage(user, alert):
    if not perm.can_manage_alerts(user):
        return False
    if user.role == User.Role.SUPER_ADMIN:
        return True
    return user.district_id == alert.district_id


def next_actions(alert, user):
    """What the UI should offer this user right now: list of (action_key, label, needs_reason, style)."""
    if not user_can_manage(user, alert):
        return []
    labels = {
        S.ACKNOWLEDGED: ("Acknowledge", False, "primary"),
        S.ASSIGNED: ("Assign investigator", False, "primary"),
        S.UNDER_INVESTIGATION: ("Start investigation", False, "primary"),
        S.ESCALATED: ("Escalate", True, "warn"),
        S.RESOLVED: ("Resolve", True, "success"),
        S.DISMISSED: ("Dismiss", True, "ghost"),
    }
    actions = []
    for target in TRANSITIONS.get(alert.status, ()):
        label, needs_reason, style = labels[target]
        if alert.status == S.ESCALATED and target == S.UNDER_INVESTIGATION:
            label = "Return to investigation"
        actions.append((str(target), label, needs_reason, style))
    if alert.status in (S.RESOLVED, S.DISMISSED) and user.role == User.Role.SUPER_ADMIN:
        actions.append(("REOPEN", "Reopen", True, "warn"))
    return actions


def _record(alert, old, new, user, comment):
    AlertStatusHistory.objects.create(alert=alert, from_status=old, to_status=new, changed_by=user, comment=comment)
    log_event(
        "alert.status_changed", actor=user, obj=alert,
        summary=f"{alert.reference}: {old or '—'} → {new}",
        metadata={"from": old, "to": new, "comment": comment[:300]},
    )


@transaction.atomic
def transition(alert, to_status, user, comment="", assignee=None):
    alert = Alert.objects.select_for_update().get(pk=alert.pk)
    if not user_can_manage(user, alert):
        raise WorkflowError("You do not have permission to change this alert.")
    comment = (comment or "").strip()
    old = alert.status

    if to_status == "REOPEN":
        if user.role != User.Role.SUPER_ADMIN:
            raise WorkflowError("Only an administrator can reopen a closed alert.")
        if alert.status not in (S.RESOLVED, S.DISMISSED):
            raise WorkflowError("Only resolved or dismissed alerts can be reopened.")
        if not comment:
            raise WorkflowError("A reason is required to reopen an alert.")
        to_status = S.UNDER_INVESTIGATION
        alert.closed_at = None
        alert.resolution_summary = ""
    else:
        if to_status not in [str(t) for t in TRANSITIONS.get(alert.status, ())]:
            raise WorkflowError(f"An alert that is {alert.get_status_display().lower()} cannot move to {to_status.replace('_', ' ').lower()}.")
        if to_status in [str(t) for t in REASON_REQUIRED] and not comment:
            raise WorkflowError("A reason is required for this action.")

    now = timezone.now()
    if to_status == S.ACKNOWLEDGED:
        alert.acknowledged_at = now
    if to_status == S.ASSIGNED:
        assignee = assignee or user
        if assignee.role not in (User.Role.DISTRICT_OFFICER, User.Role.SUPER_ADMIN) or (
            assignee.role == User.Role.DISTRICT_OFFICER and assignee.district_id != alert.district_id
        ):
            raise WorkflowError("The investigator must be a district health officer of this district.")
        alert.assigned_to = assignee
    if to_status in (S.RESOLVED, S.DISMISSED):
        alert.closed_at = now
        alert.resolution_summary = comment
    alert.status = to_status
    alert.save()
    _record(alert, old, to_status, user, comment)
    notify.notify_status_change(alert, user, old, to_status, comment)
    if to_status == S.ASSIGNED:
        notify.notify_assignment(alert, user, alert.assigned_to)
    return alert


@transaction.atomic
def reassign(alert, assignee, user, comment=""):
    alert = Alert.objects.select_for_update().get(pk=alert.pk)
    if not user_can_manage(user, alert):
        raise WorkflowError("You do not have permission to change this alert.")
    if alert.status not in (S.ASSIGNED, S.UNDER_INVESTIGATION, S.ESCALATED):
        raise WorkflowError("An alert can only be reassigned once it has been assigned and before it is closed.")
    if assignee.role not in (User.Role.DISTRICT_OFFICER, User.Role.SUPER_ADMIN) or (
        assignee.role == User.Role.DISTRICT_OFFICER and assignee.district_id != alert.district_id
    ):
        raise WorkflowError("The investigator must be a district health officer of this district.")
    previous = alert.assigned_to
    alert.assigned_to = assignee
    alert.save()
    _record(alert, alert.status, alert.status, user,
            f"Reassigned from {previous.display_name if previous else 'nobody'} to {assignee.display_name}. {comment}".strip())
    notify.notify_assignment(alert, user, assignee)
    return alert


@transaction.atomic
def add_investigation(alert, user, finding, action_taken, outcome):
    if not user_can_manage(user, alert):
        raise WorkflowError("You do not have permission to add investigation notes.")
    if alert.status not in (S.ASSIGNED, S.UNDER_INVESTIGATION, S.ESCALATED):
        raise WorkflowError("Investigation notes can be added once the alert is assigned and until it is closed.")
    if not (finding or "").strip() and not (action_taken or "").strip():
        raise WorkflowError("Enter a finding or an action taken.")
    inv = Investigation.objects.create(
        alert=alert, investigator=user, finding=finding.strip(), action_taken=action_taken.strip(), outcome=outcome,
        completed_at=timezone.now() if outcome != Investigation.Outcome.OPEN else None,
    )
    log_event("alert.investigation_added", actor=user, obj=alert,
              summary=f"{alert.reference}: investigation note added ({outcome})")
    return inv
