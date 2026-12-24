from apps.core.forms import StyledModelForm

from .models import Disease


class DiseaseForm(StyledModelForm):
    class Meta:
        model = Disease
        fields = ["code", "name", "category", "description", "is_active"]
