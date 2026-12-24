from django.conf import settings
from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from apps.audit.services import log_event
from apps.core.crud import CrudConfig, build_crud, cell

from .forms import LoginForm, ProfileForm, UserAdminForm
from .models import User

DEMO_ACCOUNTS = [
    ("admin", "Super Administrator", "shield"),
    ("central", "Central Analyst", "globe"),
    ("do_rawalpindi", "District Officer", "map-pin"),
    ("rep_rawalpindi", "Facility Reporter", "clipboard"),
]


class LoginView(auth_views.LoginView):
    template_name = "registration/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["demo_accounts"] = DEMO_ACCOUNTS if settings.DEMO_MODE else []
        ctx["demo_password"] = settings.DEMO_PASSWORD if settings.DEMO_MODE else ""
        return ctx


# ---------------------------------------------------------------- profile
@login_required
def profile(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_event("user.profile_updated", request=request, obj=request.user, summary="Profile updated")
        messages.success(request, "Your profile was updated.")
        return redirect("accounts:profile")
    return render(request, "accounts/profile.html", {"form": form})


class PasswordChangeView(auth_views.PasswordChangeView):
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:profile")

    def form_valid(self, form):
        log_event("user.password_changed", request=self.request, obj=self.request.user, summary="Password changed")
        messages.success(self.request, "Your password was changed.")
        return super().form_valid(form)

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        for f in form.fields.values():
            f.widget.attrs["class"] = "ctl"
        return form


# ---------------------------------------------------------------- user administration (reuses CRUD helper)
def _save_user(request, obj, form, is_new):
    password = form.cleaned_data.get("password1")
    if password:
        obj.set_password(password)
        log_event("user.password_set", request=request, obj=obj, summary=f"Password set for {obj.username}")
    if obj.role == User.Role.SUPER_ADMIN:
        obj.is_staff = True
    if obj.role in (User.Role.SUPER_ADMIN, User.Role.CENTRAL_ANALYST):
        obj.district = None
        obj.facility = None
    elif obj.role == User.Role.DISTRICT_OFFICER:
        obj.facility = None
    elif obj.role == User.Role.FACILITY_REPORTER and obj.facility_id:
        obj.district = obj.facility.district


def _guard(request, obj):
    if obj.pk == request.user.pk:
        return "You cannot deactivate your own account."
    return None


user_cfg = CrudConfig(
    model=User, form_class=UserAdminForm, title="Users", singular="user", namespace="accounts",
    subtitle="Create accounts, assign roles and scope each user to a district or facility.",
    row_headers=["User", "Role", "Scope", "Last sign-in", "Status"],
    row_builder=lambda u: [
        cell(f"{u.display_name} · @{u.username}", "strong"), cell(u.get_role_display()), cell(u.scope_label),
        cell(u.last_login.strftime("%d %b %Y %H:%M") if u.last_login else "Never", "muted"),
        cell("Active" if u.is_active else "Inactive", "badge", "on" if u.is_active else "off"),
    ],
    roles=(User.Role.SUPER_ADMIN,), search_fields=("username", "first_name", "last_name", "email"), icon="users",
    queryset=lambda: User.objects.select_related("district", "facility"),
    filters=[{"name": "role", "label": "Role", "field": "role", "choices": lambda: list(User.Role.choices)}],
    before_save=_save_user, toggle_guard=_guard,
)
user_list, user_create, user_edit, user_toggle = build_crud(user_cfg)
