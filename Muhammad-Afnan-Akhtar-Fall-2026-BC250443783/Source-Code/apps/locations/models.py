"""Geographic hierarchy: Province -> District -> Facility (Pakistan)."""
from django.db import models


class Province(models.TextChoices):
    PUNJAB = "PB", "Punjab"
    SINDH = "SD", "Sindh"
    KPK = "KP", "Khyber Pakhtunkhwa"
    BALOCHISTAN = "BA", "Balochistan"
    ICT = "IC", "Islamabad Capital Territory"
    AJK = "AJ", "Azad Jammu & Kashmir"
    GB = "GB", "Gilgit-Baltistan"


class District(models.Model):
    code = models.CharField(max_length=12, unique=True, help_text="Stable district code, e.g. 'PB-LHE'.")
    name = models.CharField(max_length=120)
    province = models.CharField(max_length=2, choices=Province.choices)
    population = models.PositiveIntegerField(null=True, blank=True, help_text="Approximate population (for rates).")
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["province", "name"]
        verbose_name = "District"
        verbose_name_plural = "Districts"

    def __str__(self):
        return self.name

    @property
    def province_name(self):
        return self.get_province_display()


class Facility(models.Model):
    class FacilityType(models.TextChoices):
        TEACHING = "TEACHING", "Teaching hospital"
        DHQ = "DHQ", "DHQ hospital"
        THQ = "THQ", "THQ hospital"
        RHC = "RHC", "Rural health centre"
        BHU = "BHU", "Basic health unit"
        CLINIC = "CLINIC", "Clinic / dispensary"
        LAB = "LAB", "Laboratory"
        OTHER = "OTHER", "Other"

    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=200)
    facility_type = models.CharField(max_length=10, choices=FacilityType.choices, default=FacilityType.DHQ)
    district = models.ForeignKey(District, on_delete=models.PROTECT, related_name="facilities")
    address_text = models.CharField(max_length=255, blank=True, help_text="General address only. Never patient addresses.")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["district__name", "name"]
        verbose_name = "Facility"
        verbose_name_plural = "Facilities"

    def __str__(self):
        return self.name
