"""Audit logging model.

Records significant actions performed by users or system processes.
Only essential, non‑sensitive information is stored.
"""

import uuid
from django.db import models
from django.conf import settings

class AuditLog(models.Model):
    """Append‑only audit record.

    * ``user`` – optional FK to the acting user (null for system actions).
    * ``action`` – short verb describing what happened (e.g., "create", "approve_report").
    * ``model_name`` – name of the Django model affected.
    * ``object_id`` – identifier (string) of the affected object (UUID or PK).
    * ``description`` – detailed free‑form description.
    * ``ip_address`` – optional IP address of the request.
    * ``created_at`` – timestamp.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="audit_logs",
        help_text="User who performed the action (if any).",
    )
    action = models.CharField(max_length=50)
    model_name = models.CharField(max_length=100)
    object_id = models.CharField(max_length=255, help_text="Primary key of the affected object, stored as string for flexibility.")
    description = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Audit Log"
        verbose_name_plural = "Audit Logs"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["action"], name="idx_audit_action"),
            models.Index(fields=["model_name"], name="idx_audit_model"),
            models.Index(fields=["user"], name="idx_audit_user"),
        ]
        # No delete cascade – records are immutable.

    def __str__(self) -> str:
        return f"{self.created_at.isoformat()} – {self.action} on {self.model_name} ({self.object_id})"
