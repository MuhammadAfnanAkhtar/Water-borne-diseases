from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Kind(models.TextChoices):
        ALERT = "ALERT", "New alert"
        STATUS = "STATUS", "Alert status change"
        ASSIGNMENT = "ASSIGNMENT", "Assignment"
        REPORT = "REPORT", "Report workflow"
        SYSTEM = "SYSTEM", "System"

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    alert = models.ForeignKey("early_warning.Alert", null=True, blank=True, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=200)
    message = models.TextField(blank=True)
    notification_type = models.CharField(max_length=12, choices=Kind.choices, default=Kind.SYSTEM)
    severity = models.CharField(max_length=10, blank=True)
    link_url = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["recipient", "is_read"], name="idx_notif_recipient_read")]

    def __str__(self):
        return f"{self.title} → {self.recipient_id}"
