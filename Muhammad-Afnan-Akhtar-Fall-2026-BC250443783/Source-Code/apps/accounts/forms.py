from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import AuthenticationForm

from apps.core.forms import StyledForm, StyledModelForm
from apps.locations.models import District, Facility

from .models import User


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update({"class": "ctl", "placeholder": "Username", "autofocus": True, "autocomplete": "username"})
        self.fields["password"].widget.attrs.update({"class": "ctl", "placeholder": "Password", "autocomplete": "current-password"})


class UserAdminForm(StyledModelForm):
    password1 = forms.CharField(label="Password", required=False, widget=forms.PasswordInput(render_value=False),
                                help_text="Leave blank to keep the current password.")
    password2 = forms.CharField(label="Confirm password", required=False, widget=forms.PasswordInput(render_value=False))

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "role", "designation", "phone", "district", "facility", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["district"].queryset = District.objects.filter(is_active=True).order_by("province", "name")
        self.fields["facility"].queryset = Facility.objects.filter(is_active=True).select_related("district").order_by("district__name", "name")
        self.fields["district"].required = False
        self.fields["facility"].required = False
        self.fields["email"].required = True
        if self.instance.pk is None:
            self.fields["password1"].required = True
            self.fields["password2"].required = True
            self.fields["password1"].help_text = ""

    def clean(self):
        cleaned = super().clean()
        p1, p2 = cleaned.get("password1"), cleaned.get("password2")
        if p1 or p2:
            if p1 != p2:
                self.add_error("password2", "The two passwords do not match.")
            else:
                try:
                    password_validation.validate_password(p1, self.instance)
                except forms.ValidationError as exc:
                    self.add_error("password1", exc)
        return cleaned


class ProfileForm(StyledModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "phone", "designation"]
