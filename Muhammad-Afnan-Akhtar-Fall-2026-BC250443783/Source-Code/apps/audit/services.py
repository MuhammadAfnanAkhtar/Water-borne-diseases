"""Helper for writing audit events."""
import logging

from .models import AuditEvent

logger = logging.getLogger(__name__)


def _client_ip(request):
    if request is None:
        return None
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip() or None
    return request.META.get("REMOTE_ADDR") or None


def log_event(action, *, actor=None, request=None, obj=None, object_type="", object_id="", summary="", metadata=None):
    """Create an audit event. Never raises – auditing must not break the user's action."""
    try:
        if actor is None and request is not None and getattr(request, "user", None) is not None and request.user.is_authenticated:
            actor = request.user
        if obj is not None:
            object_type = object_type or obj.__class__.__name__
            object_id = object_id or str(getattr(obj, "pk", ""))
        return AuditEvent.objects.create(
            actor=actor,
            actor_label=(actor.display_name if actor is not None else "system")[:150],
            action=action,
            object_type=object_type,
            object_id=object_id,
            summary=summary[:500],
            metadata=metadata or {},
            ip_address=_client_ip(request),
        )
    except Exception:  # pragma: no cover - defensive
        logger.exception("Failed to write audit event %s", action)
        return None
