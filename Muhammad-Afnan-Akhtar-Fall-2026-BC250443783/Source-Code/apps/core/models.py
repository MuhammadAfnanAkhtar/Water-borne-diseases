from django.conf import settings
from django.db import models


class SystemSetting(models.Model):
    """One editable platform setting. Values are stored as text; apps/core/settings_store.py converts them."""
    key = models.CharField(max_length=60, unique=True)
    value = models.CharField(max_length=300, blank=True)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["key"]

    def __str__(self):
        return f"{self.key}={self.value}"
