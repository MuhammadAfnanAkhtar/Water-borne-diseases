from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Application user. Role-based permissions are enforced server-side."""
    class Role(models.TextChoices):
        SUPER_ADMIN = "SUPER_ADMIN", "Super Administrator"
        FACILITY_REPORTER = "FACILITY_REPORTER", "Facility Reporter"
        DISTRICT_OFFICER = "DISTRICT_OFFICER", "District Health Officer"
        CENTRAL_ANALYST = "CENTRAL_ANALYST", "Central Health Manager / Analyst"

    role = models.CharField(max_length=32, choices=Role.choices, default=Role.FACILITY_REPORTER)

    def __str__(self):
        return self.get_full_name() or self.username
