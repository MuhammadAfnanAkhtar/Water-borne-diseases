from django import forms
from django.utils import timezone

from apps.core.forms import StyledForm, StyledModelForm
from apps.core.permissions import scoped_facilities
from apps.diseases.models import Disease

from .models import DiseaseReport, ReportingPeriod


class ReportForm(StyledModelForm):
    class Meta:
        model = DiseaseReport
        fields = ["facility", "disease", "period", "case_count", "suspected_count", "confirmed_count",
                  "hospitalized_count", "deaths_count", "notes"]
        labels = {"case_count": "Total cases", "suspected_count": "Suspected", "confirmed_count": "Confirmed",
                  "hospitalized_count": "Hospitalised", "deaths_count": "Deaths"}
        widgets = {"notes": forms.Textarea(attrs={"rows": 3, "placeholder": "Context only – never patient names or identifiers."})}

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields["disease"].queryset = Disease.objects.filter(is_active=True).order_by("name")
        self.fields["period"].queryset = ReportingPeriod.objects.filter(is_closed=False).order_by("-start_date")
        facilities = scoped_facilities(user).filter(is_active=True)
        if user.is_reporter:
            # facility is fixed to the reporter's own facility
            del self.fields["facility"]
            self.fixed_facility = user.facility
        else:
            self.fields["facility"].queryset = facilities
            self.fixed_facility = None
        if self.instance.pk:
            # existing report: identity fields are locked – edit counts only
            for name in ("facility", "disease", "period"):
                if name in self.fields:
                    self.fields[name].disabled = True
                    self.fields[name].required = False
        for name in ("suspected_count", "confirmed_count", "hospitalized_count", "deaths_count"):
            self.fields[name].required = False
        self.fields["case_count"].min_value = 0
        for name in ("case_count", "suspected_count", "confirmed_count", "hospitalized_count", "deaths_count"):
            self.fields[name].widget.attrs.update({"min": 0, "inputmode": "numeric"})

    def clean(self):
        cleaned = super().clean()
        facility = self.fixed_facility or cleaned.get("facility") or (self.instance.facility if self.instance.pk else None)
        disease = cleaned.get("disease") or (self.instance.disease if self.instance.pk else None)
        period = cleaned.get("period") or (self.instance.period if self.instance.pk else None)
        if facility is None:
            raise forms.ValidationError("Your account is not linked to a facility. Ask an administrator to assign one.")
        if period is not None and period.is_closed:
            raise forms.ValidationError("This reporting period is closed; reports can no longer be added or changed.")
        if not self.instance.pk and facility and disease and period:
            if DiseaseReport.objects.filter(facility=facility, disease=disease, period=period).exists():
                raise forms.ValidationError(
                    f"A {disease.name} report for {facility.name} in {period} already exists. Open it from the reports list to edit it."
                )
        # carry the facility onto the instance so model.clean() and save() work
        self.instance.facility = facility
        if disease:
            self.instance.disease = disease
        if period:
            self.instance.period = period
        return cleaned

    def validate_unique(self):
        # Duplicates are reported by clean() with a friendlier message; the DB constraint is the safety net.
        pass

    def save(self, commit=True):
        obj = super().save(commit=False)
        if self.fixed_facility is not None:
            obj.facility = self.fixed_facility
        if commit:
            obj.save()
        return obj


class ReviewForm(StyledForm):
    ACTIONS = [("approve", "Approve"), ("reject", "Reject"), ("return", "Return for correction")]
    action = forms.ChoiceField(choices=ACTIONS, widget=forms.HiddenInput)
    comment = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3, "placeholder": "Reason (required to reject or return)"}))

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("action") in ("reject", "return") and not (cleaned.get("comment") or "").strip():
            self.add_error("comment", "Please give a reason so the reporter knows what to fix.")
        return cleaned


class PeriodForm(StyledModelForm):
    class Meta:
        model = ReportingPeriod
        fields = ["period_type", "start_date", "end_date", "label"]
        widgets = {"start_date": forms.DateInput(), "end_date": forms.DateInput()}

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("start_date") and cleaned.get("end_date") and cleaned["end_date"] < cleaned["start_date"]:
            self.add_error("end_date", "End date cannot be before the start date.")
        return cleaned
