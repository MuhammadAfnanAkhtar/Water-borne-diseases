"""Disease domain model.
Provides a catalogue of reportable diseases.
"""

import uuid
from django.db import models
from django.core.validators import MinLengthValidator, MaxLengthValidator
from django.utils import timezone

class Disease(models.Model):
    """A disease that can be reported.

    * ``code`` – short, unique identifier (e.g. "COVID19").
    * ``name`` – human‑readable disease name.
    * ``description`` – optional longer text.
    * ``is_active`` – indicates whether the disease is currently in use.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(
        max_length=12,
        unique=True,
        validators=[MinLengthValidator(1), MaxLengthValidator(12)],
        help_text="Unique disease code, e.g. 'COVID19'.",
    )
    name = models.CharField(max_length=255, help_text="Disease name.")
    description = models.TextField(blank=True, null=True, help_text="Optional description.")
    is_active = models.BooleanField(default=True, help_text="Whether the disease is currently active.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Disease"
        verbose_name_plural = "Diseases"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["code"], name="idx_disease_code"),
        ]

    def __str__(self) -> str:
        return f"{self.code} – {self.name}"
