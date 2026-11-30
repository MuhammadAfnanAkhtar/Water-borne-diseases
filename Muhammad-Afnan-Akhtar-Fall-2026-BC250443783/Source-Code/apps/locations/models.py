"""Location domain models: District and Facility.
These models represent the geographic hierarchy used throughout the platform.
"""

import uuid
from django.db import models
from django.utils import timezone
from django.core.validators import MinLengthValidator, MaxLengthValidator

class District(models.Model):
    """Administrative district.

    * `code` is a short, unique identifier (e.g. "D01").
    * `name` is the human‑readable name.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(
        max_length=12,
        unique=True,
        validators=[MinLengthValidator(1), MaxLengthValidator(12)],
        help_text="Unique district code, e.g. 'D01'.",
    )
    name = models.CharField(max_length=255, help_text="District name.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "District"
        verbose_name_plural = "Districts"
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.code} – {self.name}"


class Facility(models.Model):
    """Healthcare facility that submits disease reports.

    * `code` is unique within a district (enforced with a
      ``unique_together`` constraint).
    * `district` links to the parent ``District``.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    district = models.ForeignKey(
        District,
        on_delete=models.PROTECT,
        related_name="facilities",
        help_text="District containing the facility.",
    )
    code = models.CharField(
        max_length=12,
        help_text="Facility code unique within its district.",
        validators=[MinLengthValidator(1), MaxLengthValidator(12)],
    )
    name = models.CharField(max_length=255, help_text="Facility name.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Facility"
        verbose_name_plural = "Facilities"
        unique_together = [("district", "code")]
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.code} – {self.name} ({self.district.code})"
