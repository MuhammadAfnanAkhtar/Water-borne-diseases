from django import forms

from apps.core.forms import StyledForm, StyledModelForm
from apps.locations.models import District, Province

from .models import AlertRule, Investigation


class AlertRuleForm(StyledModelForm):
    province = forms.ChoiceField(required=False, choices=[("", "All provinces")] + list(Province.choices))

    class Meta:
        model = AlertRule
        fields = ["name", "description", "disease", "province", "district", "period_type", "comparison_method",
                  "absolute_threshold", "percentage_threshold", "multiplier_threshold", "minimum_current_cases",
                  "baseline_period_count", "severity", "effective_from", "effective_to", "is_active"]
        widgets = {"effective_from": forms.DateInput(), "effective_to": forms.DateInput(),
                   "description": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["district"].queryset = District.objects.filter(is_active=True).order_by("province", "name")
        self.fields["district"].required = False
        self.fields["district"].empty_label = "All districts"
        from apps.diseases.models import Disease
        self.fields["disease"].queryset = Disease.objects.filter(is_active=True)


class TransitionForm(StyledForm):
    action = forms.CharField(widget=forms.HiddenInput)
    comment = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}))
    assignee = forms.IntegerField(required=False)


class InvestigationForm(StyledForm):
    finding = forms.CharField(required=False, label="Finding", widget=forms.Textarea(attrs={"rows": 3, "placeholder": "What did the team find? (no patient identifiers)"}))
    action_taken = forms.CharField(required=False, label="Action taken", widget=forms.Textarea(attrs={"rows": 3, "placeholder": "Response measures carried out"}))
    outcome = forms.ChoiceField(choices=Investigation.Outcome.choices, initial=Investigation.Outcome.OPEN)
