from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models


class User(AbstractUser):
    """Application user. Role-based permissions are enforced server-side on every view."""

    class Role(models.TextChoices):
        SUPER_ADMIN = "SUPER_ADMIN", "Super Administrator"
        FACILITY_REPORTER = "FACILITY_REPORTER", "Facility Reporter"
        DISTRICT_OFFICER = "DISTRICT_OFFICER", "District Health Officer"
        CENTRAL_ANALYST = "CENTRAL_ANALYST", "Central Health Manager / Analyst"

    role = models.CharField(max_length=32, choices=Role.choices, default=Role.FACILITY_REPORTER)
    phone = models.CharField(max_length=32, blank=True)
    designation = models.CharField(max_length=120, blank=True)
    district = models.ForeignKey(
        "locations.District", null=True, blank=True, on_delete=models.SET_NULL, related_name="officers",
        help_text="Required for district health officers.",
    )
    facility = models.ForeignKey(
        "locations.Facility", null=True, blank=True, on_delete=models.SET_NULL, related_name="reporters",
        help_text="Required for facility reporters.",
    )
    is_demo = models.BooleanField(default=False)

    class Meta:
        ordering = ["username"]

    def __str__(self):
        return self.display_name

    # ---- convenience -------------------------------------------------
    @property
    def display_name(self):
        return self.get_full_name().strip() or self.username

    @property
    def initials(self):
        parts = (self.get_full_name() or self.username).split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[-1][0]).upper()
        return (parts[0][:2] if parts else "?").upper()

    @property
    def is_super_admin(self):
        return self.role == self.Role.SUPER_ADMIN

    @property
    def is_reporter(self):
        return self.role == self.Role.FACILITY_REPORTER

    @property
    def is_district_officer(self):
        return self.role == self.Role.DISTRICT_OFFICER

    @property
    def is_central(self):
        return self.role == self.Role.CENTRAL_ANALYST

    @property
    def scope_label(self):
        if self.role == self.Role.FACILITY_REPORTER and self.facility_id:
            return self.facility.name
        if self.role == self.Role.DISTRICT_OFFICER and self.district_id:
            return f"{self.district.name} District"
        return "National"

    def clean(self):
        super().clean()
        if self.role == self.Role.DISTRICT_OFFICER and not self.district_id:
            raise ValidationError({"district": "A district health officer must be assigned to a district."})
        if self.role == self.Role.FACILITY_REPORTER and not self.facility_id:
            raise ValidationError({"facility": "A facility reporter must be assigned to a facility."})

    def save(self, *args, **kwargs):
        # createsuperuser leaves the default role; treat Django superusers as platform administrators.
        if self.is_superuser and self.role == self.Role.FACILITY_REPORTER and not self.facility_id:
            self.role = self.Role.SUPER_ADMIN
        super().save(*args, **kwargs)
