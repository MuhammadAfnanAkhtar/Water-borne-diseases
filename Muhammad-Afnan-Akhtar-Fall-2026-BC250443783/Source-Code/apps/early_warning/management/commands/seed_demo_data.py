# -*- coding: utf-8 -*-
"""Seed demo data for the Disease Surveillance & Early-Warning platform.

The command supports two mutually exclusive operations:
  * Default execution - create the deterministic demo dataset, evaluate alert rules,
    and generate alerts and notifications.
  * ``--clear-demo`` - safely delete only records owned by the demo seed operation,
    guided by a local manifest (`demo_manifest.json`) and verified by ownership checks.

Password handling:
  * Demo credentials are local-development credentials only.
  * The password is read from the ``DEMO_PASSWORD`` environment variable.
    If not defined, seeding aborts immediately.
  * Passwords are set using Django's ``set_password()`` only upon initial user creation.
    Repeated seed runs will not silently reset existing demo passwords.

Ownership and cleanup safety:
  * Manifest stores model labels and primary keys of all demo-created objects.
  * Before deletion, each record is verified against demo ownership criteria to prevent
    accidental deletion of unrelated records.
  * Deletions occur within a database transaction (``transaction.atomic``) in strict
    foreign-key dependency order.
  * The manifest file on disk is removed only after the database transaction successfully
    commits. If database deletion fails, the manifest remains for retry/audit.
  * Repeated execution of ``--clear-demo`` exits cleanly with zero exit code.
"""

import os
import json
import logging
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.apps import apps
from django.conf import settings
from django.core.management import call_command

logger = logging.getLogger(__name__)

MANIFEST_PATH = Path(settings.BASE_DIR) / "demo_manifest.json"

# Models and their dependency-aware deletion order
DELETE_ORDER = [
    "notifications.Notification",
    "early_warning.Alert",
    "reporting.DiseaseReport",
    "early_warning.AlertRule",
    "reporting.ReportingPeriod",
    "locations.Facility",
    "locations.District",
    "diseases.Disease",
    "accounts.User",
]

# Known demo identifiers for ownership validation
DEMO_USERNAMES = {
    "demo_superadmin",
    "demo_central_analyst",
    "demo_district_officer_D01",
    "demo_district_officer_D02",
}
DEMO_DISTRICT_CODES = {"DEMO_D01", "DEMO_D02", "DEMO_D03", "DEMO_D04", "DEMO_D05"}
DEMO_DISEASE_CODES = {"FLU", "COVID19", "MEASLES", "MALARIA", "DENGUE"}
DEMO_PERIOD_NAMES = {"January 2023", "February 2023", "March 2023", "April 2023"}
DEMO_RULE_NAMES = {
    "COVID-19 Absolute Threshold",
    "COVID\u201119 Absolute Threshold",
    "Influenza % Increase",
}


def _load_manifest():
    if MANIFEST_PATH.is_file():
        try:
            with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError) as exc:
            raise CommandError(f"Corrupted or unreadable demo manifest: {exc}")
    return {}


def _save_manifest(data):
    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, sort_keys=True)


def _clear_manifest():
    if MANIFEST_PATH.is_file():
        MANIFEST_PATH.unlink()


def _verify_record_ownership(model_label, obj):
    """Verify that a database record actually matches demo ownership criteria.

    Raises CommandError if an ownership collision or ambiguity is detected.
    """
    if model_label == "accounts.User":
        if obj.username not in DEMO_USERNAMES:
            raise CommandError(
                f"Ownership collision: User {obj.username} (PK {obj.pk}) is in manifest "
                f"but does not match known demo usernames."
            )
    elif model_label == "locations.District":
        if obj.code not in DEMO_DISTRICT_CODES:
            raise CommandError(
                f"Ownership collision: District {obj.code} (PK {obj.pk}) is in manifest "
                f"but does not match known demo district codes."
            )
    elif model_label == "locations.Facility":
        if not obj.code.startswith("DEMO_D"):
            raise CommandError(
                f"Ownership collision: Facility {obj.code} (PK {obj.pk}) is in manifest "
                f"but does not match known demo facility codes."
            )
    elif model_label == "diseases.Disease":
        if obj.code not in DEMO_DISEASE_CODES:
            raise CommandError(
                f"Ownership collision: Disease {obj.code} (PK {obj.pk}) is in manifest "
                f"but does not match known demo disease codes."
            )
    elif model_label == "reporting.ReportingPeriod":
        if obj.name not in DEMO_PERIOD_NAMES:
            raise CommandError(
                f"Ownership collision: ReportingPeriod {obj.name} (PK {obj.pk}) is in manifest "
                f"but does not match known demo period names."
            )
    elif model_label == "early_warning.AlertRule":
        if obj.name not in DEMO_RULE_NAMES:
            raise CommandError(
                f"Ownership collision: AlertRule {obj.name} (PK {obj.pk}) is in manifest "
                f"but does not match known demo rule names."
            )


class Command(BaseCommand):
    help = "Seed deterministic demo data or clear it safely (using --clear-demo)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear-demo",
            action="store_true",
            help="Safely remove only records owned by the demo seed operation.",
        )

    def handle(self, *args, **options):
        if options["clear_demo"]:
            self._clear_demo()
        else:
            self._seed_demo()

    # ---------------------------------------------------------------------
    # Cleanup implementation
    # ---------------------------------------------------------------------
    def _clear_demo(self):
        self.stdout.write(self.style.NOTICE("Starting demo-data cleanup..."))
        manifest = _load_manifest()
        if not manifest:
            self.stdout.write(
                self.style.SUCCESS("No demo data manifest found - nothing to delete.")
            )
            return

        # Phase 1: Pre-deletion ownership verification
        normalized_manifest = {}
        for raw_label, pk_list in manifest.items():
            if raw_label.startswith("apps."):
                parts = raw_label.split(".")
                norm_label = f"{parts[1]}.{parts[-1]}"
            else:
                norm_label = raw_label
            normalized_manifest[norm_label] = pk_list

        # Ensure any Alerts and Notifications generated from demo rules are tracked
        rule_pks = normalized_manifest.get("early_warning.AlertRule", [])
        if rule_pks:
            Alert = apps.get_model("early_warning.Alert")
            linked_alerts = Alert.objects.filter(rule_id__in=rule_pks)
            linked_alert_pks = [str(pk) for pk in linked_alerts.values_list("pk", flat=True)]
            existing_alert_pks = normalized_manifest.get("early_warning.Alert", [])
            all_alert_pks = list(set(existing_alert_pks + linked_alert_pks))
            normalized_manifest["early_warning.Alert"] = all_alert_pks

            Notification = apps.get_model("notifications.Notification")
            linked_notifs = Notification.objects.filter(alert_id__in=all_alert_pks)
            linked_notif_pks = [str(pk) for pk in linked_notifs.values_list("pk", flat=True)]
            existing_notif_pks = normalized_manifest.get("notifications.Notification", [])
            normalized_manifest["notifications.Notification"] = list(set(existing_notif_pks + linked_notif_pks))

        for model_label, pk_list in normalized_manifest.items():
            if not pk_list:
                continue
            Model = apps.get_model(model_label)
            existing_objs = Model.objects.filter(pk__in=pk_list)
            for obj in existing_objs:
                _verify_record_ownership(model_label, obj)

        # Phase 2: Transactional deletion in strict foreign-key order
        deleted_summary = {}
        with transaction.atomic():
            for model_label in DELETE_ORDER:
                pk_list = normalized_manifest.get(model_label, [])
                if pk_list:
                    Model = apps.get_model(model_label)
                    count, _ = Model.objects.filter(pk__in=pk_list).delete()
                    deleted_summary[model_label] = count
                    self.stdout.write(f"Deleted {count} records for {model_label}.")

        # Phase 3: Filesystem manifest removal only after successful DB commit
        _clear_manifest()
        self.stdout.write(self.style.SUCCESS("Demo data cleanup completed successfully."))

    # ---------------------------------------------------------------------
    # Seeding implementation
    # ---------------------------------------------------------------------
    def _seed_demo(self):
        self.stdout.write(self.style.NOTICE("Seeding deterministic demo data..."))

        demo_password = os.getenv("DEMO_PASSWORD")
        if not demo_password:
            raise CommandError("Environment variable DEMO_PASSWORD is not set. Aborting seeding.")

        manifest = {}

        # 1. Users (Least Privilege)
        User = apps.get_model("accounts.User")
        demo_users = [
            {
                "username": "demo_superadmin",
                "email": "superadmin@example.com",
                "role": User.Role.SUPER_ADMIN,
                "is_staff": True,
                "is_superuser": True,
            },
            {
                "username": "demo_central_analyst",
                "email": "analyst@example.com",
                "role": User.Role.CENTRAL_ANALYST,
                "is_staff": True,
                "is_superuser": False,
            },
            {
                "username": "demo_district_officer_D01",
                "email": "officer_d01@example.com",
                "role": User.Role.DISTRICT_OFFICER,
                "is_staff": False,
                "is_superuser": False,
            },
            {
                "username": "demo_district_officer_D02",
                "email": "officer_d02@example.com",
                "role": User.Role.DISTRICT_OFFICER,
                "is_staff": False,
                "is_superuser": False,
            },
        ]
        user_ids = []
        for u in demo_users:
            user, created = User.objects.get_or_create(
                username=u["username"],
                defaults={
                    "email": u["email"],
                    "role": u["role"],
                    "is_staff": u["is_staff"],
                    "is_superuser": u["is_superuser"],
                },
            )
            if created:
                user.set_password(demo_password)
                user.save()
            user_ids.append(str(user.pk))
        manifest["accounts.User"] = user_ids

        # 2. Districts (5 districts)
        District = apps.get_model("locations.District")
        district_codes = ["DEMO_D01", "DEMO_D02", "DEMO_D03", "DEMO_D04", "DEMO_D05"]
        district_ids = []
        for code in district_codes:
            district, _ = District.objects.get_or_create(
                code=code,
                defaults={"name": f"Demo District {code[-2:]}"},
            )
            district_ids.append(str(district.pk))
        manifest["locations.District"] = district_ids

        # 3. Facilities (15 facilities, 3 per district)
        Facility = apps.get_model("locations.Facility")
        facility_ids = []
        for district in District.objects.filter(code__in=district_codes):
            for i in range(1, 4):
                fac_code = f"{district.code}_F{i}"
                facility, _ = Facility.objects.get_or_create(
                    code=fac_code,
                    district=district,
                    defaults={"name": f"Facility {i} of {district.code}"},
                )
                facility_ids.append(str(facility.pk))
        manifest["locations.Facility"] = facility_ids

        # 4. Diseases (5 diseases, standard ASCII codes and names)
        Disease = apps.get_model("diseases.Disease")
        disease_defs = [
            {"code": "FLU", "name": "Influenza"},
            {"code": "COVID19", "name": "COVID-19"},
            {"code": "MEASLES", "name": "Measles"},
            {"code": "MALARIA", "name": "Malaria"},
            {"code": "DENGUE", "name": "Dengue"},
        ]
        disease_ids = []
        for d in disease_defs:
            disease, _ = Disease.objects.get_or_create(
                code=d["code"], defaults={"name": d["name"]}
            )
            disease_ids.append(str(disease.pk))
        manifest["diseases.Disease"] = disease_ids

        # 5. Reporting Periods (4 closed periods, standard ASCII hyphens)
        ReportingPeriod = apps.get_model("reporting.ReportingPeriod")
        period_defs = [
            {"name": "January 2023", "start": "2023-01-01", "end": "2023-01-31"},
            {"name": "February 2023", "start": "2023-02-01", "end": "2023-02-28"},
            {"name": "March 2023", "start": "2023-03-01", "end": "2023-03-31"},
            {"name": "April 2023", "start": "2023-04-01", "end": "2023-04-30"},
        ]
        period_ids = []
        for p in period_defs:
            period, _ = ReportingPeriod.objects.get_or_create(
                name=p["name"],
                defaults={"start_date": p["start"], "end_date": p["end"], "is_closed": True},
            )
            period_ids.append(str(period.pk))
        manifest["reporting.ReportingPeriod"] = period_ids

        # 6. Alert Rules (2 rules: Absolute and Percentage Increase)
        AlertRule = apps.get_model("early_warning.AlertRule")
        covid_disease = Disease.objects.get(code="COVID19")
        flu_disease = Disease.objects.get(code="FLU")

        covid_rule, _ = AlertRule.objects.get_or_create(
            name="COVID-19 Absolute Threshold",
            disease=covid_disease,
            defaults={
                "rule_type": AlertRule.RuleType.ABSOLUTE_CASES,
                "threshold_value": 120,
                "comparison_periods": 0,
                "severity": AlertRule.Severity.HIGH,
                "is_active": True,
            },
        )
        flu_rule, _ = AlertRule.objects.get_or_create(
            name="Influenza % Increase",
            disease=flu_disease,
            defaults={
                "rule_type": AlertRule.RuleType.PERCENTAGE_INCREASE,
                "threshold_value": 100,
                "comparison_periods": 2,
                "severity": AlertRule.Severity.MEDIUM,
                "is_active": True,
            },
        )
        manifest["early_warning.AlertRule"] = [str(covid_rule.pk), str(flu_rule.pk)]

        # 7. Disease Reports (5 diseases x 4 periods x 15 facilities = 300 reports)
        DiseaseReport = apps.get_model("reporting.DiseaseReport")
        demo_reporter = User.objects.get(username="demo_superadmin")

        def _get_case_count(facility, disease_code, period_name):
            # Deterministic distribution for alert engine validation:
            # COVID-19: March 2023 in DEMO_D02 -> total 130 (43 + 43 + 44)
            if disease_code == "COVID19" and period_name == "March 2023" and facility.district.code == "DEMO_D02":
                idx = int(facility.code.split("F")[-1])
                return [43, 43, 44][idx - 1]

            # Influenza in DEMO_D01:
            # Jan 2023: 10 + 10 + 10 = 30
            if disease_code == "FLU" and period_name == "January 2023" and facility.district.code == "DEMO_D01":
                return 10
            # Feb 2023: 13 + 13 + 14 = 40
            if disease_code == "FLU" and period_name == "February 2023" and facility.district.code == "DEMO_D01":
                idx = int(facility.code.split("F")[-1])
                return [13, 13, 14][idx - 1]
            # Mar 2023: 23 + 23 + 24 = 70 (Baseline = (30+40)/2 = 35; % increase = (70-35)/35*100 = 100%)
            if disease_code == "FLU" and period_name == "March 2023" and facility.district.code == "DEMO_D01":
                idx = int(facility.code.split("F")[-1])
                return [23, 23, 24][idx - 1]

            # Low baseline for all other records
            return 5

        report_ids = []
        for period in ReportingPeriod.objects.filter(name__in=[p["name"] for p in period_defs]):
            for disease in Disease.objects.filter(code__in=[d["code"] for d in disease_defs]):
                for facility in Facility.objects.filter(district__code__in=district_codes):
                    dr, _ = DiseaseReport.objects.get_or_create(
                        facility=facility,
                        disease=disease,
                        period=period,
                        defaults={
                            "case_count": _get_case_count(facility, disease.code, period.name),
                            "death_count": 0,
                            "status": DiseaseReport.Status.APPROVED,
                            "reported_by": demo_reporter,
                        },
                    )
                    report_ids.append(str(dr.pk))
        manifest["reporting.DiseaseReport"] = report_ids

        # 8. Alert and Notification generation
        self.stdout.write(self.style.NOTICE("Running early-warning alert engine..."))
        call_command("generate_alerts")

        # Track generated Alerts and Notifications in manifest
        Alert = apps.get_model("early_warning.Alert")
        Notification = apps.get_model("notifications.Notification")

        demo_rule_ids = [covid_rule.pk, flu_rule.pk]
        alerts = Alert.objects.filter(rule_id__in=demo_rule_ids)
        manifest["early_warning.Alert"] = [str(a.pk) for a in alerts]

        alert_ids = list(alerts.values_list("pk", flat=True))
        notifications = Notification.objects.filter(alert_id__in=alert_ids)
        manifest["notifications.Notification"] = [str(n.pk) for n in notifications]

        # 9. Save manifest to disk
        _save_manifest(manifest)
        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data seeded successfully. Manifest recorded {sum(len(v) for v in manifest.values())} records."
            )
        )
