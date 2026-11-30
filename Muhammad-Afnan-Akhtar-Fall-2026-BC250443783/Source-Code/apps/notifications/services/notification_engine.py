"""Notification generation engine.

Generates in-app notifications when an early-warning alert is triggered.
Notifications are sent to superadmins, central analysts, and district health officers
responsible for the affected district.
"""

import logging
from django.contrib.auth import get_user_model
from apps.notifications.models import Notification

logger = logging.getLogger(__name__)


def create_notifications_for_alert(alert):
    """Create in-app notifications for users eligible to receive the alert.

    Eligible recipients:
      * Super Administrators (role = SUPER_ADMIN)
      * Central Health Managers / Analysts (role = CENTRAL_ANALYST)
      * District Health Officers assigned to the alert's district
    """
    User = get_user_model()
    recipients = set()

    # 1. Super Administrators and Central Analysts
    central_users = User.objects.filter(
        role__in=[User.Role.SUPER_ADMIN, User.Role.CENTRAL_ANALYST],
        is_active=True,
    )
    for u in central_users:
        recipients.add(u)

    # 2. District Officers for the affected district
    # Matches district officers by district code in username (e.g. demo_district_officer_D01)
    district_officers = User.objects.filter(
        role=User.Role.DISTRICT_OFFICER,
        is_active=True,
    )
    dist_code_suffix = alert.district.code.replace("DEMO_", "")  # e.g. "D01"
    for officer in district_officers:
        if (
            dist_code_suffix.lower() in officer.username.lower()
            or alert.district.code.lower() in officer.username.lower()
        ):
            recipients.add(officer)

    created_notifications = []
    for recipient in recipients:
        notification, created = Notification.objects.get_or_create(
            alert=alert,
            recipient=recipient,
            defaults={
                "title": f"Early Warning Alert: {alert.disease.name} in {alert.district.name}",
                "message": (
                    f"Alert triggered for {alert.disease.name} in {alert.district.name} "
                    f"for period {alert.period.name}. Observed cases: {alert.observed_cases}."
                ),
            },
        )
        if created:
            created_notifications.append(notification)
            logger.info(
                "Created notification for user %s on alert %s",
                recipient.username,
                alert.id,
            )

    return created_notifications
