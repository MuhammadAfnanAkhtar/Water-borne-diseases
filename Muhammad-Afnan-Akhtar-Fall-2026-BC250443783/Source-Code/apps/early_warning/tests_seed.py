import os
import json
from pathlib import Path
from django.test import TestCase
from django.core.management import call_command
from django.core.management.base import CommandError
from django.conf import settings
from apps.accounts.models import User
from apps.locations.models import District, Facility
from apps.diseases.models import Disease
from apps.reporting.models import ReportingPeriod, DiseaseReport
from apps.early_warning.models import AlertRule, Alert
from apps.notifications.models import Notification


class SeedDemoDataCommandTests(TestCase):
    """Targeted tests for seed_demo_data and --clear-demo functionality."""

    def setUp(self):
        super().setUp()
        os.environ["DEMO_PASSWORD"] = "test_demo_password_123"
        self.manifest_path = Path(settings.BASE_DIR) / "demo_manifest.json"

    def tearDown(self):
        if self.manifest_path.is_file():
            self.manifest_path.unlink()
        super().tearDown()

    def test_seed_requires_password_env_var(self):
        """Seeding without DEMO_PASSWORD must raise CommandError."""
        del os.environ["DEMO_PASSWORD"]
        with self.assertRaises(CommandError) as ctx:
            call_command("seed_demo_data")
        self.assertIn("DEMO_PASSWORD is not set", str(ctx.exception))

    def test_seed_creates_expected_records(self):
        """Seeding must create 4 users, 5 districts, 15 facilities, 5 diseases, 4 periods, 300 reports."""
        call_command("seed_demo_data")

        self.assertEqual(User.objects.filter(username__startswith="demo_").count(), 4)
        self.assertEqual(District.objects.filter(code__startswith="DEMO_").count(), 5)
        self.assertEqual(Facility.objects.filter(code__startswith="DEMO_").count(), 15)
        self.assertEqual(Disease.objects.count(), 5)
        self.assertEqual(ReportingPeriod.objects.count(), 4)
        self.assertEqual(DiseaseReport.objects.count(), 300)
        self.assertEqual(AlertRule.objects.count(), 2)
        self.assertEqual(Alert.objects.count(), 2)
        self.assertGreaterEqual(Notification.objects.count(), 6)

        # Check manifest created
        self.assertTrue(self.manifest_path.is_file())

    def test_seed_idempotency(self):
        """Running seed twice must not duplicate records."""
        call_command("seed_demo_data")
        first_report_count = DiseaseReport.objects.count()
        first_alert_count = Alert.objects.count()
        first_notif_count = Notification.objects.count()

        call_command("seed_demo_data")
        self.assertEqual(DiseaseReport.objects.count(), first_report_count)
        self.assertEqual(Alert.objects.count(), first_alert_count)
        self.assertEqual(Notification.objects.count(), first_notif_count)

    def test_cleanup_removes_demo_and_preserves_unrelated(self):
        """Cleanup removes demo records while preserving unrelated sentinel records."""
        # Create unrelated sentinel record
        sentinel_user = User.objects.create(
            username="unrelated_analyst",
            email="unrelated@example.com",
            role=User.Role.CENTRAL_ANALYST,
        )
        sentinel_dist = District.objects.create(
            code="REAL_D01",
            name="Real Non-Demo District",
        )

        call_command("seed_demo_data")
        call_command("seed_demo_data", "--clear-demo")

        # Demo records removed
        self.assertEqual(User.objects.filter(username__startswith="demo_").count(), 0)
        self.assertEqual(District.objects.filter(code__startswith="DEMO_").count(), 0)
        self.assertEqual(Facility.objects.count(), 0)
        self.assertEqual(DiseaseReport.objects.count(), 0)
        self.assertEqual(AlertRule.objects.count(), 0)
        self.assertEqual(Alert.objects.count(), 0)
        self.assertEqual(Notification.objects.count(), 0)

        # Sentinel records preserved
        self.assertTrue(User.objects.filter(username="unrelated_analyst").exists())
        self.assertTrue(District.objects.filter(code="REAL_D01").exists())

    def test_repeated_cleanup_succeeds_safely(self):
        """Running cleanup when no manifest exists must exit safely without error."""
        call_command("seed_demo_data")
        call_command("seed_demo_data", "--clear-demo")
        # Second cleanup
        call_command("seed_demo_data", "--clear-demo")
        self.assertFalse(self.manifest_path.is_file())

    def test_collision_detection_aborts_cleanup(self):
        """If manifest contains a PK belonging to an unrelated record, cleanup must abort."""
        sentinel_user = User.objects.create(
            username="real_health_admin",
            email="real@example.com",
            role=User.Role.SUPER_ADMIN,
        )
        # Create a corrupted manifest pointing to sentinel_user
        fake_manifest = {
            "accounts.User": [str(sentinel_user.pk)],
        }
        with open(self.manifest_path, "w") as f:
            json.dump(fake_manifest, f)

        with self.assertRaises(CommandError) as ctx:
            call_command("seed_demo_data", "--clear-demo")
        self.assertIn("Ownership collision", str(ctx.exception))
        # Sentinel user must not have been deleted
        self.assertTrue(User.objects.filter(username="real_health_admin").exists())
