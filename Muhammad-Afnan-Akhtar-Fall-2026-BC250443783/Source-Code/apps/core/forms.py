from django import forms


class StyledFormMixin:
    """Adds the design-system CSS classes to every widget."""

    def _style(self):
        for name, field in self.fields.items():
            w = field.widget
            css = w.attrs.get("class", "")
            if isinstance(w, forms.CheckboxInput):
                w.attrs["class"] = (css + " chk").strip()
            elif isinstance(w, (forms.Select, forms.SelectMultiple)):
                w.attrs["class"] = (css + " ctl sel").strip()
            elif isinstance(w, forms.Textarea):
                w.attrs["class"] = (css + " ctl").strip()
                w.attrs.setdefault("rows", 3)
            else:
                w.attrs["class"] = (css + " ctl").strip()
            if isinstance(w, forms.DateInput):
                w.input_type = "date"
                w.format = "%Y-%m-%d"
            if field.required and not isinstance(w, forms.CheckboxInput):
                w.attrs.setdefault("aria-required", "true")


class StyledForm(StyledFormMixin, forms.Form):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()


class StyledModelForm(StyledFormMixin, forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()


class SystemSettingsForm(StyledForm):
    platform_name = forms.CharField(label="Platform name", max_length=60, help_text="Shown in the header, page titles and exports.")
    platform_tagline = forms.CharField(label="Tagline", max_length=160, help_text="Shown in the footer and on the sign-in page.")
    show_demo_banner = forms.BooleanField(label="Show the demonstration-data notice", required=False,
                                          help_text="Only has an effect while DEMO_MODE is on in the environment.")
    email_notifications = forms.BooleanField(label="Also e-mail HIGH and CRITICAL alert notifications", required=False,
                                             help_text="In-app notifications are always on. E-mail needs working mail settings.")
    recheck_on_late_approval = forms.BooleanField(label="Re-check alerts when a report for a closed week is approved", required=False,
                                                  help_text="Recommended. Prevents a late report from hiding a real signal.")

    def clean_platform_name(self):
        return self.cleaned_data["platform_name"].strip()

    def clean_platform_tagline(self):
        return self.cleaned_data["platform_tagline"].strip()
