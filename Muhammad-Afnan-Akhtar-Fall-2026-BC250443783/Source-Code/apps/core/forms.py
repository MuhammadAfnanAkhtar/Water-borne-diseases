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
