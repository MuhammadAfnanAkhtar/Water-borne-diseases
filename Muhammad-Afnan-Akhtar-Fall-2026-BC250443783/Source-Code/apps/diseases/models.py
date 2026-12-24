"""Catalogue of reportable diseases."""
from django.db import models


class Disease(models.Model):
    class Category(models.TextChoices):
        VECTOR = "VECTOR", "Vector-borne"
        WATER = "WATER", "Water / food-borne"
        VPD = "VPD", "Vaccine-preventable"
        RESPIRATORY = "RESP", "Respiratory"
        ZOONOTIC = "ZOON", "Zoonotic"
        OTHER = "OTHER", "Other"

    code = models.CharField(max_length=16, unique=True, help_text="Short unique code, e.g. 'DENGUE'.")
    name = models.CharField(max_length=160)
    category = models.CharField(max_length=8, choices=Category.choices, default=Category.OTHER)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Disease"
        verbose_name_plural = "Diseases"

    def __str__(self):
        return self.name
