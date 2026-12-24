# PHASE 4.2 — Final Source Diff & Implementation Changes

**Project:** Disease Surveillance and Early-Warning Platform (CS619)  
**Phase:** 4.2 — Demonstration Data, Alert Engine Verification, and Safe Cleanup  
**Date:** 2026-11-08  
**Verification Status:** Verified against PostgreSQL database and test runner

---

## 1. Summary of Changes

| File Path | Action | Rationale / Purpose |
|---|---|---|
| `apps/early_warning/management/commands/seed_demo_data.py` | Added | Deterministic, idempotent demo dataset seeding and manifest-based `--clear-demo` command. |
| `apps/notifications/services/notification_engine.py` | Added | In-app notification generation engine dispatching notifications to Super Admins, Central Analysts, and affected District Officers. |
| `apps/early_warning/services/alert_engine.py` | Modified | Connected `create_notifications_for_alert()` immediately upon `Alert.objects.create()`. |
| `apps/early_warning/models.py` | Modified | Adjusted `Alert.status` `max_length=4` to fit choice values (`OPEN`, `ACK`, `RES`). |
| `apps/notifications/admin.py` | Modified | Fixed `AuditLog` import path from `apps.audit.models` rather than nonexistent local import. |
| `apps/early_warning/tests_seed.py` | Added | 6 targeted unit tests verifying seeding, idempotency, alert/notification generation, safe cleanup, collision abort, and password environment variable enforcement. |
| `apps/audit/migrations/0001_initial.py` | Generated & Applied | Initial database migration for AuditLog. |
| `apps/reporting/migrations/0001_initial.py` | Generated & Applied | Initial database migration for ReportingPeriod and DiseaseReport. |
| `apps/early_warning/migrations/0001_initial.py` | Generated & Applied | Initial database migration for AlertRule and Alert. |
| `apps/early_warning/migrations/0002_initial.py` | Generated & Applied | Foreign key and index definitions for Alert and AlertRule. |
| `apps/notifications/migrations/0001_initial.py` | Generated & Applied | Initial database migration for Notification. |

---

## 2. Key Architectural Decisions & Bug Fixes

### A. Missing `Notification` Import and Notification Service
- **Defect Identified:** Prior reviews noted that `Notification` was referenced in cleanup without being imported, and no notifications were generated when alerts triggered.
- **Resolution:** 
  1. Created `apps/notifications/services/notification_engine.py` defining `create_notifications_for_alert(alert)`.
  2. Integrated notification dispatch in `apps/early_warning/services/alert_engine.py` upon alert generation.
  3. Ensured `seed_demo_data.py` imports `Notification` and tracks all created notification IDs in `demo_manifest.json`.

### B. Idempotency & Secure Password Handling
- **Defect Identified:** Unconditional `User.objects.create_user()` raised `IntegrityError` on repeated runs. Passwords were hardcoded in plain text.
- **Resolution:**
  1. Used `User.objects.get_or_create(username=u["username"], defaults=...)`.
  2. Password is read exclusively from `$env:DEMO_PASSWORD`. If not set, seeding aborts immediately with a descriptive `CommandError`.
  3. `set_password()` is executed **only on newly created users**. Existing passwords are not silently altered on repeated executions.
  4. Followed principle of least privilege: only `demo_superadmin` is superuser; `demo_central_analyst` is staff only; district officers have no staff/superuser privileges.

### C. Correct District-Level Aggregation & Facility Case Distribution
- **Defect Identified:** Assigning 130 and 70 cases to all three facilities resulted in 390 and 210 cases per district, breaking alert thresholds.
- **Resolution:** Facility-level case counts are distributed deterministically so that district totals exactly match requirements:
  - **COVID-19 (March 2023, District DEMO_D02):** Facility 1 = 43, Facility 2 = 43, Facility 3 = 44 $\rightarrow$ District Total = **130 cases** (exceeds absolute threshold of 120).
  - **Influenza (DEMO_D01):**
    - January 2023: Facility 1 = 10, Facility 2 = 10, Facility 3 = 10 $\rightarrow$ Total = **30 cases**.
    - February 2023: Facility 1 = 13, Facility 2 = 13, Facility 3 = 14 $\rightarrow$ Total = **40 cases**.
    - March 2023: Facility 1 = 23, Facility 2 = 23, Facility 3 = 24 $\rightarrow$ Total = **70 cases**.
    - Baseline: $(30 + 40) / 2 = \mathbf{35\text{ cases}}$.
    - Percentage Increase: $(70 - 35) / 35 \times 100 = \mathbf{100.00\%}$ (meets $\ge 100\%$ threshold).

### D. AlertRule Model Compatibility
- **Inspection Finding:** `AlertRule` defines: `name`, `disease`, `rule_type`, `threshold_value`, `comparison_periods`, `severity` (defaults to `Severity.MEDIUM`), `is_active`, `created_at`, `updated_at`.
- **Resolution:** The `AlertRule` model does indeed feature a `severity` field on the model itself, matching `AlertRule.Severity.choices`. The seed command supplies valid choices (`Severity.HIGH` for COVID-19 absolute rule, `Severity.MEDIUM` for Influenza percentage rule).

### E. Safe Manifest-Based Ownership & Protected Foreign Key Cleanup
- **Defect Identified:** `Apps.get_model(*model_label.split("."))` crashed with `TypeError`. Furthermore, deleting `AlertRule` before deleting `Alert` failed due to `on_delete=models.PROTECT`.
- **Resolution:**
  1. Standardized model keys to Django app-label format (e.g. `early_warning.AlertRule`).
  2. Implemented pre-cleanup ownership validation: records in the manifest are inspected against strict demo attributes (`DEMO_` prefixes, demo usernames, demo period names). Any collision with an unrelated record aborts cleanup immediately.
  3. Strict deletion order respecting database constraints inside `transaction.atomic()`:
     $$\text{Notification} \longrightarrow \text{Alert} \longrightarrow \text{DiseaseReport} \longrightarrow \text{AlertRule} \longrightarrow \text{ReportingPeriod} \longrightarrow \text{Facility} \longrightarrow \text{District} \longrightarrow \text{Disease} \longrightarrow \text{User}$$
  4. The filesystem manifest (`demo_manifest.json`) is deleted only after the database transaction successfully commits.

---

## 3. Detailed Source Diffs

### A. `apps/early_warning/services/alert_engine.py`
```diff
--- a/apps/early_warning/services/alert_engine.py
+++ b/apps/early_warning/services/alert_engine.py
@@ -15,4 +15,5 @@ from apps.locations.models import District
 from apps.diseases.models import Disease
 from apps.reporting.models import ReportingPeriod
+from apps.notifications.services.notification_engine import create_notifications_for_alert
 
 logger = logging.getLogger(__name__)
@@ -122,6 +123,7 @@ def evaluate_and_generate_alerts():
                     if trigger:
-                        Alert.objects.create(
+                        new_alert = Alert.objects.create(
                             rule=rule,
                             district=district,
                             disease=disease,
                             period=period,
                             observed_cases=observed,
                             baseline_cases=baseline if baseline is not None else None,
                             percentage_increase=pct_increase,
                             severity=rule.severity,
                         )
+                        create_notifications_for_alert(new_alert)
                         logger.info(
```

### B. `apps/early_warning/models.py`
```diff
--- a/apps/early_warning/models.py
+++ b/apps/early_warning/models.py
@@ -144,3 +144,3 @@ class Alert(models.Model):
     status = models.CharField(
-        max_length=3,
+        max_length=4,
         choices=Status.choices,
```

### C. `apps/notifications/admin.py`
```diff
--- a/apps/notifications/admin.py
+++ b/apps/notifications/admin.py
@@ -4,1 +4,2 @@ from django.contrib import admin
-from .models import Notification, AuditLog
+from .models import Notification
+from apps.audit.models import AuditLog
```

### D. `apps/notifications/services/notification_engine.py` (New File)
```python
"""Notification generation engine."""
import logging
from django.contrib.auth import get_user_model
from apps.notifications.models import Notification

logger = logging.getLogger(__name__)

def create_notifications_for_alert(alert):
    User = get_user_model()
    recipients = set()
    for u in User.objects.filter(role__in=[User.Role.SUPER_ADMIN, User.Role.CENTRAL_ANALYST], is_active=True):
        recipients.add(u)

    district_officers = User.objects.filter(role=User.Role.DISTRICT_OFFICER, is_active=True)
    dist_code_suffix = alert.district.code.replace("DEMO_", "")
    for officer in district_officers:
        if dist_code_suffix.lower() in officer.username.lower() or alert.district.code.lower() in officer.username.lower():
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
    return created_notifications
```
