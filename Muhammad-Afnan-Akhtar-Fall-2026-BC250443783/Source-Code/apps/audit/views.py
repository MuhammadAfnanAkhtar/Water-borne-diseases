import datetime

from django.db.models import Q
from django.shortcuts import render

from apps.core.pagination import paginate
from apps.core.permissions import R, role_required

from .models import AuditEvent


@role_required(R.SUPER_ADMIN, R.CENTRAL_ANALYST)
def log_list(request):
    qs = AuditEvent.objects.select_related("actor")
    g = request.GET
    q = g.get("q", "").strip()
    if q:
        qs = qs.filter(Q(summary__icontains=q) | Q(actor_label__icontains=q) | Q(object_id__icontains=q))
    if g.get("action"):
        qs = qs.filter(action__startswith=g["action"])
    if g.get("object_type"):
        qs = qs.filter(object_type=g["object_type"])
    for key, op in (("from", "gte"), ("to", "lte")):
        try:
            d = datetime.date.fromisoformat(g.get(key, ""))
            qs = qs.filter(**{f"created_at__date__{op}": d})
        except ValueError:
            pass
    page = paginate(request, qs, 20)
    actions = sorted({a.split(".")[0] for a in AuditEvent.objects.order_by().values_list("action", flat=True).distinct()})
    types = sorted(t for t in AuditEvent.objects.order_by().values_list("object_type", flat=True).distinct() if t)
    return render(request, "audit/log_list.html", {"page": page, "g": g, "actions": actions, "types": types,
                                                   "total": page.paginator.count})
