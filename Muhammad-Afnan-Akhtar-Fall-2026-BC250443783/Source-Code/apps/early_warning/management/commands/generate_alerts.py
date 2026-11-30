import sys
from django.core.management.base import BaseCommand
from apps.early_warning.services.alert_engine import evaluate_and_generate_alerts
from django.db import connection

class Command(BaseCommand):
    help = "Generate early‑warning alerts based on active rules and approved reports."

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Starting alert generation..."))
        try:
            evaluate_and_generate_alerts()
            self.stdout.write(self.style.SUCCESS("Alert generation completed successfully."))
        except Exception as exc:
            self.stderr.write(self.style.ERROR(f"Error during alert generation: {exc}"))
            raise
