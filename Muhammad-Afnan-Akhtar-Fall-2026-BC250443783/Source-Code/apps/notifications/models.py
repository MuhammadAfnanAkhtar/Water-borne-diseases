"""Notification domain model.

In‑app notifications are generated when an ``Alert`` is created.
"""

import uuid
from django.db import models
from django.conf import settings

class Notification(models.Model):
    """A simple in‑app notification for a user.

    * ``alert`` – the related ``Alert`` that triggered the notification.
    * ``recipient`` – user that should see the notification.
    * ``title`` / ``message`` – displayed text.
    * ``is_read`` – boolean flag.
    * ``read_at`` – timestamp when the user marked it read.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    alert = models.ForeignKey(
        "early_warning.Alert",
        on_delete=models.CASCADE,
        related_name="notifications",
        help_text="Alert that generated this notification.",
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="notifications",
        help_text="User who receives the notification.",
    )
    title = models.CharField(max_length=255)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["recipient"], name="idx_notification_recipient"),
            models.Index(fields=["is_read"], name="idx_notification_isread"),
        ]
        unique_together = [("alert", "recipient")]  # prevent duplicate notifications

    def __str__(self) -> str:
        return f"Notification for {self.recipient.username} – {self.title}"