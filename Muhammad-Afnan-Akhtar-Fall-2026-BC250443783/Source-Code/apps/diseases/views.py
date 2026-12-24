from apps.accounts.models import User
from apps.core.crud import CrudConfig, build_crud, cell

from .forms import DiseaseForm
from .models import Disease

disease_cfg = CrudConfig(
    model=Disease, form_class=DiseaseForm, title="Diseases", singular="disease", namespace="diseases",
    subtitle="Catalogue of notifiable diseases that facilities report on each week.",
    row_headers=["Code", "Disease", "Category", "Rules", "Status"],
    row_builder=lambda d: [
        cell(d.code, "muted"), cell(d.name, "strong"), cell(d.get_category_display()),
        cell(str(d.alert_rules.count())), cell("Active" if d.is_active else "Inactive", "badge", "on" if d.is_active else "off"),
    ],
    roles=(User.Role.SUPER_ADMIN,), search_fields=("name", "code"), icon="virus",
    filters=[{"name": "category", "label": "Category", "field": "category", "choices": lambda: list(Disease.Category.choices)}],
)
disease_list, disease_create, disease_edit, disease_toggle = build_crud(disease_cfg)
