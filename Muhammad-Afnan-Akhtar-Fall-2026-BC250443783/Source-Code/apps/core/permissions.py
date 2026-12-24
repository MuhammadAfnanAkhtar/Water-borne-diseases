"""Role checks and object-level scoping.

Every queryset shown to a user goes through one of the ``scoped_*`` helpers so a user can never
reach another district's records by changing an ID in a URL (blueprint section 3).
"""
from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404

from apps.accounts.models import User

R = User.Role
ALL_ROLES = (R.SUPER_ADMIN, R.FACILITY_REPORTER, R.DISTRICT_OFFICER, R.CENTRAL_ANALYST)


def role_required(*roles):
    """Function-view decorator: must be logged in and hold one of ``roles``."""

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if request.user.role not in roles:
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return wrapper

    return decorator


class RoleRequiredMixin:
    """Class-view mixin. Set ``allowed_roles`` on the view."""

    allowed_roles = ALL_ROLES

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if request.user.role not in self.allowed_roles:
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)


# ---- scoped querysets ----------------------------------------------------------------------
def scoped_districts(user):
    from apps.locations.models import District

    qs = District.objects.all()
    if user.role in (R.SUPER_ADMIN, R.CENTRAL_ANALYST):
        return qs
    if user.role == R.DISTRICT_OFFICER and user.district_id:
        return qs.filter(pk=user.district_id)
    if user.role == R.FACILITY_REPORTER and user.facility_id:
        return qs.filter(pk=user.facility.district_id)
    return qs.none()


def scoped_facilities(user):
    from apps.locations.models import Facility

    qs = Facility.objects.select_related("district")
    if user.role in (R.SUPER_ADMIN, R.CENTRAL_ANALYST):
        return qs
    if user.role == R.DISTRICT_OFFICER and user.district_id:
        return qs.filter(district_id=user.district_id)
    if user.role == R.FACILITY_REPORTER and user.facility_id:
        return qs.filter(pk=user.facility_id)
    return qs.none()


def scoped_reports(user):
    from apps.surveillance.models import DiseaseReport

    qs = DiseaseReport.objects.select_related("facility", "facility__district", "disease", "period", "submitted_by", "reviewed_by")
    if user.role in (R.SUPER_ADMIN, R.CENTRAL_ANALYST):
        return qs
    if user.role == R.DISTRICT_OFFICER and user.district_id:
        return qs.filter(facility__district_id=user.district_id)
    if user.role == R.FACILITY_REPORTER and user.facility_id:
        return qs.filter(facility_id=user.facility_id)
    return qs.none()


def scoped_alerts(user):
    from apps.early_warning.models import Alert

    qs = Alert.objects.select_related("disease", "district", "rule", "assigned_to")
    if user.role in (R.SUPER_ADMIN, R.CENTRAL_ANALYST):
        return qs
    if user.role == R.DISTRICT_OFFICER and user.district_id:
        return qs.filter(district_id=user.district_id)
    return qs.none()


def get_scoped_object(queryset, **lookup):
    """404 (not 403) for objects outside the user's scope so IDs cannot be probed."""
    return get_object_or_404(queryset, **lookup)


# ---- capability helpers --------------------------------------------------------------------
def can_view_alerts(user):
    return user.role in (R.SUPER_ADMIN, R.DISTRICT_OFFICER, R.CENTRAL_ANALYST)


def can_manage_alerts(user):
    """Acknowledge / assign / investigate / resolve / dismiss."""
    return user.role in (R.SUPER_ADMIN, R.DISTRICT_OFFICER)


def can_review_reports(user):
    return user.role in (R.SUPER_ADMIN, R.DISTRICT_OFFICER)


def can_edit_reports(user):
    return user.role in (R.SUPER_ADMIN, R.FACILITY_REPORTER)


def can_use_analytics(user):
    return user.role in (R.SUPER_ADMIN, R.DISTRICT_OFFICER, R.CENTRAL_ANALYST)


def can_export(user):
    return user.is_authenticated


def can_manage_rules(user):
    return user.role == R.SUPER_ADMIN


def can_run_evaluation(user):
    return user.role in (R.SUPER_ADMIN, R.CENTRAL_ANALYST)
