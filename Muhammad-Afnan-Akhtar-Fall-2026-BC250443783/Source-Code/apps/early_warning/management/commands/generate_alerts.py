from django.core.management.base import BaseCommand

from apps.early_warning.services.engine import run_evaluation


class Command(BaseCommand):
    help = "Evaluate active alert rules against approved reports (safe to run repeatedly)."

    def add_arguments(self, parser):
        parser.add_argument("--last", type=int, default=None, help="Only evaluate the most recent N periods.")
        parser.add_argument("--include-open", action="store_true", help="Also evaluate periods that are not closed.")

    def handle(self, *args, **options):
        run = run_evaluation(trigger="command", include_open=options["include_open"], last_n=options["last"])
        self.stdout.write(self.style.SUCCESS(
            f"Evaluated {run.periods_evaluated} period(s), {run.rules_evaluated} rule run(s): "
            f"{run.alerts_created} created, {run.alerts_updated} updated, {run.skipped} skipped."
        ))
