from apps.core.forms import StyledModelForm

from .models import District, Facility


class DistrictForm(StyledModelForm):
    class Meta:
        model = District
        fields = ["code", "name", "province", "population", "latitude", "longitude", "is_active"]


class FacilityForm(StyledModelForm):
    class Meta:
        model = Facility
        fields = ["code", "name", "facility_type", "district", "address_text", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["district"].queryset = District.objects.filter(is_active=True).order_by("province", "name")
