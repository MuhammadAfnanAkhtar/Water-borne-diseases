from django.utils.html import format_html

from apps.accounts.models import User
from apps.core.crud import CrudConfig, build_crud, cell

from .forms import DistrictForm, FacilityForm
from .models import District, Facility, Province

ADMIN = (User.Role.SUPER_ADMIN,)


def _state_cell(obj):
    return cell("Active" if obj.is_active else "Inactive", "badge", "on" if obj.is_active else "off")


district_cfg = CrudConfig(
    model=District, form_class=DistrictForm, title="Districts", singular="district", namespace="locations",
    subtitle="Administrative districts that facilities report from. Districts are deactivated, never deleted.",
    row_headers=["Code", "District", "Province", "Population", "Facilities", "Status"],
    row_builder=lambda d: [
        cell(d.code, "muted"), cell(d.name, "strong"), cell(d.get_province_display()),
        cell(f"{d.population:,}" if d.population else "–"), cell(str(d.facilities.count())), _state_cell(d),
    ],
    roles=ADMIN, search_fields=("name", "code"), icon="map-pin",
    filters=[{"name": "province", "label": "Province", "field": "province", "choices": lambda: list(Province.choices)}],
)

facility_cfg = CrudConfig(
    model=Facility, form_class=FacilityForm, title="Facilities", singular="facility", namespace="locations",
    subtitle="Health facilities that submit weekly disease reports. Each facility belongs to one district.",
    row_headers=["Code", "Facility", "Type", "District", "Status"],
    row_builder=lambda f: [
        cell(f.code, "muted"), cell(f.name, "strong"), cell(f.get_facility_type_display()),
        cell(f"{f.district.name}"), _state_cell(f),
    ],
    roles=ADMIN, search_fields=("name", "code", "district__name"), icon="building",
    queryset=lambda: Facility.objects.select_related("district"),
    filters=[{"name": "district", "label": "District", "field": "district_id",
              "choices": lambda: [(d.pk, d.name) for d in District.objects.order_by("name")]}],
)

district_list, district_create, district_edit, district_toggle = build_crud(district_cfg)
facility_list, facility_create, facility_edit, facility_toggle = build_crud(facility_cfg)
