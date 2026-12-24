"""Template context shared by every page: navigation, notifications, epi-week, demo banner."""
from django.conf import settings
from django.urls import reverse
from django.utils import timezone

from . import permissions as perm


def _nav_for(user):
    items = [("dashboard", "Dashboard", reverse("dashboard"))]
    items.append(("reports", "Reports", reverse("surveillance:report_list")))
    if perm.can_view_alerts(user):
        items.append(("alerts", "Alerts", reverse("early_warning:alert_list")))
    if perm.can_use_analytics(user):
        items.append(("analytics", "Analytics", reverse("analytics:trends")))
        items.append(("map", "Map", reverse("analytics:map")))
    return items


def _admin_menu(user):
    if not user.is_super_admin:
        return []
    return [
        ("Users", reverse("accounts:user_list"), "users"),
        ("Districts", reverse("locations:district_list"), "map-pin"),
        ("Facilities", reverse("locations:facility_list"), "building"),
        ("Diseases", reverse("diseases:disease_list"), "virus"),
        ("Alert rules", reverse("early_warning:rule_list"), "sliders"),
        ("Reporting periods", reverse("surveillance:period_list"), "calendar"),
        ("Audit logs", reverse("audit:log_list"), "shield"),
        ("System status", reverse("core:system_status"), "activity"),
    ]


def _active_nav(ns, name):
    if ns == "surveillance":
        return "admin" if name.startswith("period") else "reports"
    if ns == "reporting":
        return "reports"
    if ns == "early_warning":
        return "admin" if name.startswith("rule") else "alerts"
    if ns == "analytics":
        return "map" if name == "map" else "analytics"
    if ns in ("locations", "diseases", "audit"):
        return "admin"
    if ns == "accounts" and name.startswith("user"):
        return "admin"
    if ns == "core" and name == "system_status":
        return "admin"
    return "dashboard" if (name == "dashboard") else ""


def shell(request):
    user = getattr(request, "user", None)
    today = timezone.localdate()
    iso = today.isocalendar()
    ctx = {
        "PLATFORM_NAME": settings.PLATFORM_NAME,
        "PLATFORM_TAGLINE": settings.PLATFORM_TAGLINE,
        "DEMO_MODE": settings.DEMO_MODE,
        "today": today,
        "epi_week": iso[1],
        "epi_year": iso[0],
    }
    if user is not None and user.is_authenticated:
        from apps.notifications.models import Notification

        ctx["nav_items"] = _nav_for(user)
        ctx["admin_menu"] = _admin_menu(user)
        ctx["unread_count"] = Notification.objects.filter(recipient=user, is_read=False).count()
        ctx["nav_notifications"] = list(Notification.objects.filter(recipient=user).order_by("-created_at")[:5])
        match = getattr(request, "resolver_match", None)
        ctx["current_ns"] = match.namespace if match else ""
        ctx["current_url_name"] = match.url_name if match else ""
        ctx["nav"] = _active_nav(ctx["current_ns"], ctx["current_url_name"] or "")
    return ctx
