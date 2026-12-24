"""Seed the platform with clearly-labelled SYNTHETIC Pakistan surveillance data.

    python manage.py seed_demo_data            # only if the database is empty
    python manage.py seed_demo_data --reset    # wipe reference + surveillance data and reseed

All dates are relative to today, so the dashboard always looks "live".
"""
import datetime
import random

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.audit.models import AuditEvent
from apps.audit.services import log_event
from apps.core import demo_generator as gen
from apps.core import pakistan_data as pk
from apps.diseases.models import Disease
from apps.early_warning.models import (Alert, AlertRule, AlertStatusHistory, EvaluationRun, Investigation)
from apps.early_warning.services.engine import run_evaluation
from apps.locations.models import District, Facility
from apps.notifications.models import Notification
from apps.surveillance.models import DiseaseReport, ReportRevision, ReportingPeriod

S = Alert.Status


def _aware(date, hour=9, minute=0):
    return timezone.make_aware(datetime.datetime.combine(date, datetime.time(hour, minute)))


class Command(BaseCommand):
    help = "Seed synthetic Pakistan demo data (districts, facilities, diseases, 52 weeks of reports, rules, alerts, users)."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing surveillance/reference data first.")

    # ------------------------------------------------------------------ entry
    def handle(self, *args, **options):
        if District.objects.exists() and not options["reset"]:
            self.stdout.write(self.style.WARNING("Data already present – use --reset to wipe and reseed."))
            return
        if options["reset"]:
            self._wipe()
        today = timezone.localdate()
        rng = random.Random(gen.SEED)
        with transaction.atomic():
            districts, facilities, diseases = self._reference()
            users = self._users(districts, facilities)
            periods = self._periods(today)
        with transaction.atomic():
            self._reports(today, facilities, diseases, periods, users, rng)
            rules = self._rules(users["admin"], diseases)
        self.stdout.write("Running the early-warning engine on the last 14 closed weeks …")
        run = run_evaluation(trigger="seed", last_n=14)
        self.stdout.write(f"  engine: {run.alerts_created} alerts created, {run.skipped} skipped")
        with transaction.atomic():
            self._shape_alerts(today, users, rng)
            self._audit(today, users)
        self._summary(users)

    # ------------------------------------------------------------------ wipe
    def _wipe(self):
        self.stdout.write("Wiping existing demo data …")
        Notification.objects.all().delete()
        AuditEvent.objects.all().delete()  # queryset delete bypasses the instance guard on purpose (reset only)
        AlertStatusHistory.objects.all().delete()
        Investigation.objects.all().delete()
        Alert.objects.all().delete()
        EvaluationRun.objects.all().delete()
        AlertRule.objects.all().delete()
        ReportRevision.objects.all().delete()
        DiseaseReport.objects.all().delete()
        ReportingPeriod.objects.all().delete()
        User.objects.filter(is_demo=True).delete()
        Facility.objects.all().delete()
        District.objects.all().delete()
        Disease.objects.all().delete()

    # ------------------------------------------------------------------ reference data
    def _reference(self):
        districts = {}
        for d in pk.DISTRICTS:
            districts[d["code"]] = District.objects.create(
                code=d["code"], name=d["name"], province=d["province"], population=d["population"],
                latitude=d["latitude"], longitude=d["longitude"],
            )
        facilities = {}
        for f in pk.FACILITIES:
            facilities[f["code"]] = Facility.objects.create(
                code=f["code"], name=f["name"], facility_type=f["facility_type"], district=districts[f["district"]],
                address_text=f"{districts[f['district']].name}, Pakistan",
            )
        diseases = {}
        for code, name, category, description in pk.DISEASES:
            diseases[code] = Disease.objects.create(code=code, name=name, category=category, description=description)
        self.stdout.write(f"  {len(districts)} districts, {len(facilities)} facilities, {len(diseases)} diseases")
        return districts, facilities, diseases

    def _users(self, districts, facilities):
        users = {}
        for username, first, last, role, dcode, designation in pk.DEMO_USERS:
            user = User(
                username=username, first_name=first, last_name=last, role=role, designation=designation,
                email=f"{username}@demo.example", is_demo=True, phone="+92-300-0000000",
            )
            if role == "SUPER_ADMIN":
                user.is_staff = True
                user.is_superuser = True
            if role == "DISTRICT_OFFICER":
                user.district = districts[dcode]
            if role == "FACILITY_REPORTER":
                user.district = districts[dcode]
                user.facility = facilities[f"{dcode}-01"]
            user.set_password(settings.DEMO_PASSWORD)
            user.save()
            users[username] = user
        self.stdout.write(f"  {len(users)} demo users")
        return users

    def _periods(self, today):
        starts, _ = gen.week_starts(today)
        periods = []
        for i, start in enumerate(starts):
            periods.append(ReportingPeriod(
                period_type="WEEKLY", start_date=start, end_date=start + datetime.timedelta(days=6),
                label=ReportingPeriod.default_label("WEEKLY", start), is_closed=(i < len(starts) - 1),
            ))
        ReportingPeriod.objects.bulk_create(periods)
        return list(ReportingPeriod.objects.order_by("start_date"))

    # ------------------------------------------------------------------ reports
    def _reports(self, today, facilities, diseases, periods, users, rng):
        starts, latest, matrix = gen.generate_matrix(today)
        exceptions = gen.choose_review_exceptions(matrix, latest)
        officers = {u.district_id: u for u in users.values() if u.role == "DISTRICT_OFFICER"}
        reporters = {u.facility_id: u for u in users.values() if u.role == "FACILITY_REPORTER"}
        admin = users["admin"]
        current_idx = latest + 1
        started = {code for code in facilities if rng.random() < 0.6}  # facilities that began this week's reports

        rows, revisions_for = [], []
        for (fcode, dcode_, w), vals in sorted(matrix.items(), key=lambda kv: (kv[0][2], kv[0][0], kv[0][1])):
            facility = facilities[fcode]
            period = periods[w]
            cases, confirmed, suspected, hosp, deaths = vals
            officer = officers.get(facility.district_id, admin)
            reporter = reporters.get(facility.id, admin)
            if w == current_idx:
                if fcode not in started:
                    continue
                status = "SUBMITTED" if rng.random() < 0.6 else "DRAFT"
                submitted_at = _aware(period.start_date + datetime.timedelta(days=rng.randint(1, 3)), rng.randint(8, 17)) if status == "SUBMITTED" else None
                reviewed_by = reviewed_at = None
            else:
                status = exceptions.get((fcode, dcode_, w), "APPROVED")
                submitted_at = _aware(period.end_date, rng.randint(9, 20), rng.randint(0, 59))
                reviewed_at = _aware(period.end_date + datetime.timedelta(days=1), rng.randint(9, 15), rng.randint(0, 59))
                reviewed_by = officer
                if status in ("REJECTED", "RETURNED"):
                    pass
            report = DiseaseReport(
                facility=facility, disease=diseases[dcode_], period=period,
                case_count=cases, confirmed_count=confirmed, suspected_count=suspected,
                hospitalized_count=hosp, deaths_count=deaths, status=status,
                created_by=reporter, submitted_by=reporter if status != "DRAFT" else None,
                submitted_at=submitted_at, reviewed_by=reviewed_by if status != "SUBMITTED" else None,
                reviewed_at=reviewed_at if status != "SUBMITTED" else None, is_demo_data=True,
                review_comment={
                    "REJECTED": "Case total does not match the line list for the week – please re-check and resubmit.",
                    "RETURNED": "Late laboratory confirmations received; please update confirmed counts.",
                }.get(status, ""),
            )
            if status in ("REJECTED", "RETURNED"):
                report.version_number = 2
                revisions_for.append((fcode, dcode_, w, reporter))
            rows.append(report)
        DiseaseReport.objects.bulk_create(rows, batch_size=1000)
        self.stdout.write(f"  {len(rows)} weekly disease reports")

        # revisions for corrected reports
        for fcode, dcode_, w, reporter in revisions_for:
            rep = DiseaseReport.objects.get(facility=facilities[fcode], disease=diseases[dcode_], period=periods[w])
            prev = rep.snapshot()
            new = dict(prev)
            new["case_count"] = prev["case_count"] + 1
            ReportRevision.objects.create(
                report=rep, revision_number=1, previous_values=prev, new_values=new,
                reason="Corrected after reconciliation with the facility register.", changed_by=reporter,
            )

    def _rules(self, admin, diseases):
        rules = []
        for name, dis, method, absolute, pct, mult, min_cases, n, severity in pk.DEMO_RULES:
            rules.append(AlertRule.objects.create(
                name=name, disease=diseases[dis], comparison_method=method, absolute_threshold=absolute,
                percentage_threshold=pct, multiplier_threshold=mult, minimum_current_cases=min_cases,
                baseline_period_count=n, severity=severity, period_type="WEEKLY", created_by=admin,
                description="Demonstration default – not an official public-health threshold.",
            ))
        self.stdout.write(f"  {len(rules)} alert rules")
        return rules

    # ------------------------------------------------------------------ alert lifecycle
    def _shape_alerts(self, today, users, rng):
        officers = {u.district_id: u for u in users.values() if u.role == "DISTRICT_OFFICER"}
        admin = users["admin"]
        latest_start = today - datetime.timedelta(days=today.weekday()) - datetime.timedelta(weeks=1)
        alerts = list(Alert.objects.select_related("district", "disease").order_by("period_start", "id"))
        for i, alert in enumerate(alerts):
            age = (latest_start - alert.period_start).days // 7
            officer = officers.get(alert.district_id, admin)
            t0 = _aware(alert.period_end + datetime.timedelta(days=1), 8, rng.randint(0, 40))
            chain = [(S.NEW, None, "Signal generated by the early-warning engine.", t0)]
            final, assigned = S.NEW, None
            if age >= 5:
                steps = [(S.ACKNOWLEDGED, officer, "Signal acknowledged for review."),
                         (S.ASSIGNED, officer, f"Assigned to {officer.display_name}."),
                         (S.UNDER_INVESTIGATION, officer, "Field verification started.")]
                if i % 4 == 0:
                    steps.append((S.ESCALATED, officer, "Escalated to provincial surveillance cell for support."))
                    steps.append((S.UNDER_INVESTIGATION, officer, "Provincial team joined the investigation."))
                dismissed = i % 3 == 0
                steps.append((S.DISMISSED if dismissed else S.RESOLVED, officer,
                              "Reporting artefact after laboratory re-check; no sustained transmission." if dismissed
                              else "Response measures completed and weekly counts returned to baseline."))
                final, assigned = steps[-1][0], officer
            elif age >= 2:
                options = [(S.ACKNOWLEDGED, S.ASSIGNED, S.UNDER_INVESTIGATION),
                           (S.ACKNOWLEDGED, S.ASSIGNED, S.UNDER_INVESTIGATION, S.ESCALATED),
                           (S.ACKNOWLEDGED, S.ASSIGNED)]
                picked = options[i % len(options)]
                steps = [(s, officer, {S.ACKNOWLEDGED: "Signal acknowledged for review.",
                                       S.ASSIGNED: f"Assigned to {officer.display_name}.",
                                       S.UNDER_INVESTIGATION: "Field verification started.",
                                       S.ESCALATED: "Escalated for provincial support."}[s]) for s in picked]
                final, assigned = steps[-1][0], officer
            elif age == 1 and i % 3 == 0:
                steps = [(S.ACKNOWLEDGED, officer, "Signal acknowledged for review.")]
                final = S.ACKNOWLEDGED
            else:
                steps = []
            t = t0
            previous = S.NEW
            for status, actor, comment in steps:
                t = t + datetime.timedelta(hours=rng.randint(5, 30))
                chain.append((status, actor, comment, t))
            AlertStatusHistory.objects.filter(alert=alert).delete()
            prev = ""
            for status, actor, comment, when in chain:
                row = AlertStatusHistory.objects.create(alert=alert, from_status=prev, to_status=status, changed_by=actor, comment=comment)
                AlertStatusHistory.objects.filter(pk=row.pk).update(created_at=when)
                prev = status
            fields = {"status": final, "generated_at": t0, "assigned_to": assigned}
            if len(chain) > 1:
                fields["acknowledged_at"] = chain[1][3]
            if final in (S.RESOLVED, S.DISMISSED):
                fields["closed_at"] = chain[-1][3]
                fields["resolution_summary"] = chain[-1][2]
            Alert.objects.filter(pk=alert.pk).update(**fields)
            if final in (S.UNDER_INVESTIGATION, S.ESCALATED, S.RESOLVED, S.DISMISSED):
                outcome = {S.RESOLVED: "CONFIRMED_SIGNAL", S.DISMISSED: "NOT_CONFIRMED"}.get(final, "OPEN")
                inv = Investigation.objects.create(
                    alert=alert, investigator=officer, outcome=outcome,
                    finding=f"Rapid assessment in {alert.district.name}: reviewed facility registers and laboratory results for {alert.disease.name}.",
                    action_taken="Surveillance team deployed; health education and case management reinforced in affected union councils.",
                )
                Investigation.objects.filter(pk=inv.pk).update(started_at=chain[-1][3] - datetime.timedelta(hours=6),
                                                               completed_at=chain[-1][3] if outcome != "OPEN" else None)

        # notifications: keep only the recent ones, backdated; mix of read/unread
        recent_ids = set(Alert.objects.filter(period_start__gte=latest_start - datetime.timedelta(weeks=2)).values_list("pk", flat=True))
        Notification.objects.exclude(alert_id__in=recent_ids).delete()
        for n in Notification.objects.select_related("alert"):
            Notification.objects.filter(pk=n.pk).update(
                created_at=n.alert.generated_at,
                is_read=(n.alert.period_start < latest_start),
                read_at=n.alert.generated_at + datetime.timedelta(hours=3) if n.alert.period_start < latest_start else None,
            )
        for alert in Alert.objects.filter(severity__in=["HIGH", "CRITICAL"], period_start__gte=latest_start - datetime.timedelta(weeks=1)).select_related("district", "disease")[:8]:
            n = Notification.objects.create(
                recipient=admin, alert=alert, notification_type="ALERT", severity=alert.severity,
                title=f"{alert.get_severity_display()} signal: {alert.disease.name} in {alert.district.name}",
                message=alert.signal_summary, link_url=f"/alerts/{alert.pk}/",
            )
            Notification.objects.filter(pk=n.pk).update(created_at=alert.generated_at)
        self.stdout.write(f"  {Alert.objects.count()} alerts shaped across all workflow states")

    def _audit(self, today, users):
        admin = users["admin"]
        for u in users.values():
            log_event("user.created", actor=admin, obj=u, summary=f"Account created for {u.display_name} ({u.get_role_display()})")
        log_event("rules.configured", actor=admin, object_type="AlertRule", summary="Demo alert rules configured")
        log_event("seed.completed", actor=admin, object_type="System", summary="Synthetic demo dataset loaded")
        base = _aware(today - datetime.timedelta(days=30), 10)
        for i, ev in enumerate(AuditEvent.objects.order_by("id")):
            AuditEvent.objects.filter(pk=ev.pk).update(created_at=base + datetime.timedelta(minutes=7 * i))

    def _summary(self, users):
        self.stdout.write(self.style.SUCCESS("\nDemo data ready. All records are SYNTHETIC."))
        self.stdout.write(f"{'Username':<16}{'Role':<36}Password")
        for u in users.values():
            self.stdout.write(f"{u.username:<16}{u.get_role_display():<36}{settings.DEMO_PASSWORD}")
