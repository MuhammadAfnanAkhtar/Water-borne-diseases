from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.core.pagination import paginate
from apps.core.permissions import ALL_ROLES, role_required

from .models import Notification


@role_required(*ALL_ROLES)
def notification_list(request):
    qs = Notification.objects.filter(recipient=request.user)
    state = request.GET.get("state", "")
    if state == "unread":
        qs = qs.filter(is_read=False)
    page = paginate(request, qs, 15)
    return render(request, "notifications/list.html", {"page": page, "state": state,
                                                      "unread": Notification.objects.filter(recipient=request.user, is_read=False).count()})


@role_required(*ALL_ROLES)
@require_POST
def mark_read(request, pk):
    n = get_object_or_404(Notification, pk=pk, recipient=request.user)
    n.is_read = True
    n.read_at = timezone.now()
    n.save(update_fields=["is_read", "read_at"])
    if request.POST.get("go") and n.link_url.startswith("/"):
        return redirect(n.link_url)
    return redirect(request.POST.get("next") if (request.POST.get("next") or "").startswith("/") else "notifications:list")


@role_required(*ALL_ROLES)
@require_POST
def mark_unread(request, pk):
    n = get_object_or_404(Notification, pk=pk, recipient=request.user)
    n.is_read = False
    n.read_at = None
    n.save(update_fields=["is_read", "read_at"])
    return redirect("notifications:list")


@role_required(*ALL_ROLES)
@require_POST
def mark_all_read(request):
    Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True, read_at=timezone.now())
    messages.success(request, "All notifications marked as read.")
    return redirect("notifications:list")
