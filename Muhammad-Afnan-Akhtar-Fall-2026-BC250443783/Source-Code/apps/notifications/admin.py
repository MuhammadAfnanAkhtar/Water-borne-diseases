"""Admin registration for notification and audit models."""

from django.contrib import admin
from .models import Notification
from apps.audit.models import AuditLog

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "recipient",
        "alert",
        "is_read",
        "created_at",
        "read_at",
    )
    search_fields = ("title", "recipient__username", "alert__id")
    list_filter = ("is_read", "created_at")
    readonly_fields = ("created_at", "read_at")
    ordering = ("-created_at",)

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = (
        "action",
        "model_name",
        "object_id",
        "user",
        "created_at",
    )
    search_fields = (
        "action",
        "model_name",
        "object_id",
        "user__username",
    )
    list_filter = ("action", "model_name", "created_at")
    readonly_fields = tuple([field.name for field in AuditLog._meta.get_fields()])
    ordering = ("-created_at",)
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False
