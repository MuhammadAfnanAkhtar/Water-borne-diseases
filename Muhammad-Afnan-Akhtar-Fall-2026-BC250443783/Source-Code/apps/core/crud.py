"""Tiny config-driven CRUD for administrator-maintained reference data.

Deletion is intentionally not offered: records that may be referenced by historical reports are
deactivated instead (FR-REF-04). Every change is written to the audit log (FR-REF-05).
"""
from dataclasses import dataclass, field
from typing import Callable

from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.audit.services import log_event
from apps.core.pagination import paginate
from apps.core.permissions import role_required


def cell(text, kind="", css="", href=""):
    return {"text": text, "kind": kind, "css": css, "href": href}


@dataclass
class CrudConfig:
    model: type
    form_class: type
    title: str
    singular: str
    namespace: str
    row_headers: list
    row_builder: Callable
    roles: tuple
    subtitle: str = ""
    search_fields: tuple = ()
    filters: list = field(default_factory=list)  # [{"name","label","field","choices":callable->[(v,l)]}]
    queryset: Callable = None
    before_save: Callable = None  # (request, obj, form, is_new)
    has_toggle: bool = True
    toggle_guard: Callable = None  # (request, obj) -> error message or None
    icon: str = "list"


def build_crud(cfg):
    ns = cfg.namespace

    def get_qs():
        return cfg.queryset() if cfg.queryset else cfg.model.objects.all()

    @role_required(*cfg.roles)
    def list_view(request):
        qs = get_qs()
        q = request.GET.get("q", "").strip()
        if q and cfg.search_fields:
            cond = Q()
            for f in cfg.search_fields:
                cond |= Q(**{f"{f}__icontains": q})
            qs = qs.filter(cond)
        filter_ctx = []
        for flt in cfg.filters:
            val = request.GET.get(flt["name"], "")
            if val:
                qs = qs.filter(**{flt["field"]: val})
            filter_ctx.append({"name": flt["name"], "label": flt["label"], "value": val, "choices": flt["choices"]()})
        state = request.GET.get("state", "")
        if state == "active":
            qs = qs.filter(is_active=True)
        elif state == "inactive":
            qs = qs.filter(is_active=False)
        page = paginate(request, qs, 14)
        rows = []
        for obj in page.object_list:
            rows.append({
                "obj": obj, "cells": cfg.row_builder(obj),
                "edit_url": f"{ns}:{cfg.singular}_edit", "active": getattr(obj, "is_active", True),
            })
        return render(request, "core/crud_list.html", {
            "cfg": cfg, "page": page, "rows": rows, "q": q, "filters": filter_ctx, "state": state,
            "create_url": f"{ns}:{cfg.singular}_create", "toggle_url": f"{ns}:{cfg.singular}_toggle",
            "edit_url": f"{ns}:{cfg.singular}_edit", "total": page.paginator.count,
        })

    def _form(request, instance=None):
        is_new = instance is None
        form = cfg.form_class(request.POST or None, instance=instance)
        if request.method == "POST" and form.is_valid():
            obj = form.save(commit=False)
            if cfg.before_save:
                cfg.before_save(request, obj, form, is_new)
            obj.save()
            form.save_m2m()
            log_event(f"{cfg.singular}.{'created' if is_new else 'updated'}", request=request, obj=obj,
                      summary=f"{cfg.title[:-1] if cfg.title.endswith('s') else cfg.title}: {obj}",
                      metadata={"changed": form.changed_data} if not is_new else {})
            messages.success(request, f"{obj} was {'created' if is_new else 'updated'}.")
            return redirect(f"{ns}:{cfg.singular}_list")
        return render(request, "core/crud_form.html", {
            "cfg": cfg, "form": form, "is_new": is_new, "obj": instance,
            "back_url": f"{ns}:{cfg.singular}_list",
        })

    @role_required(*cfg.roles)
    def create_view(request):
        return _form(request)

    @role_required(*cfg.roles)
    def edit_view(request, pk):
        return _form(request, get_object_or_404(get_qs(), pk=pk))

    @role_required(*cfg.roles)
    @require_POST
    def toggle_view(request, pk):
        obj = get_object_or_404(get_qs(), pk=pk)
        if cfg.toggle_guard:
            error = cfg.toggle_guard(request, obj)
            if error:
                messages.error(request, error)
                return redirect(f"{ns}:{cfg.singular}_list")
        obj.is_active = not obj.is_active
        obj.save(update_fields=["is_active"] + (["updated_at"] if hasattr(obj, "updated_at") else []))
        log_event(f"{cfg.singular}.{'activated' if obj.is_active else 'deactivated'}", request=request, obj=obj,
                  summary=f"{obj} {'activated' if obj.is_active else 'deactivated'}")
        messages.success(request, f"{obj} {'activated' if obj.is_active else 'deactivated'}.")
        return redirect(request.POST.get("next") or f"{ns}:{cfg.singular}_list")

    return list_view, create_view, edit_view, toggle_view
