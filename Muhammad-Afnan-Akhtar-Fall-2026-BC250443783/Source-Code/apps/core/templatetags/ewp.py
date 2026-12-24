from django import template
from django.utils.safestring import mark_safe

register = template.Library()

SEVERITY_CLASS = {"LOW": "sev-low", "MEDIUM": "sev-medium", "HIGH": "sev-high", "CRITICAL": "sev-critical"}
STATUS_CLASS = {
    "NEW": "st-new", "ACKNOWLEDGED": "st-ack", "ASSIGNED": "st-assigned", "UNDER_INVESTIGATION": "st-invest",
    "ESCALATED": "st-escalated", "RESOLVED": "st-resolved", "DISMISSED": "st-dismissed",
    "DRAFT": "st-draft", "SUBMITTED": "st-submitted", "APPROVED": "st-approved", "REJECTED": "st-rejected",
    "RETURNED": "st-returned",
}


@register.filter
def sev_class(value):
    return SEVERITY_CLASS.get(str(value), "sev-low")


@register.filter
def status_class(value):
    return STATUS_CLASS.get(str(value), "st-draft")


@register.filter
def get_item(mapping, key):
    try:
        return mapping.get(key)
    except AttributeError:
        return None


@register.filter
def pct(value, digits=1):
    try:
        return f"{float(value):.{int(digits)}f}%"
    except (TypeError, ValueError):
        return "–"


@register.filter
def signed(value):
    """+12.5 / -3.0 formatting for deltas."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return "–"
    return f"{v:+.0f}"


@register.filter
def intcomma_plain(value):
    try:
        return f"{int(round(float(value))):,}"
    except (TypeError, ValueError):
        return "–"


@register.simple_tag
def icon(name, size=20, css=""):
    """Inline SVG icon referencing the sprite defined in includes/icons.html."""
    return mark_safe(
        f'<svg class="ico {css}" width="{size}" height="{size}" aria-hidden="true"><use href="#i-{name}"></use></svg>'
    )


@register.simple_tag(takes_context=True)
def qs_replace(context, **kwargs):
    """Return current query string with the given keys replaced (used by pagination/filters)."""
    request = context["request"]
    params = request.GET.copy()
    for key, value in kwargs.items():
        if value in (None, ""):
            params.pop(key, None)
        else:
            params[key] = value
    encoded = params.urlencode()
    return f"?{encoded}" if encoded else "?"


@register.filter
def humanize_status(value):
    """'UNDER_INVESTIGATION' -> 'Under investigation'."""
    return str(value or "").replace("_", " ").capitalize()
