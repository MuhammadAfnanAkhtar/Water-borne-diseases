"""Core automated tests: alert engine maths, workflow rules and permission scoping.

Run with:  python manage.py test
"""
import datetime

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User
from apps.diseases.models import Disease
from apps.early_warning.models import Alert, AlertRule
from apps.early_warning.services import engine, workflow
from apps.locations.models import District, Facility
from apps.surveillance.models import DiseaseReport, ReportingPeriod

PW = "Test@12345"


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.d1 = District.objects.create(code="PB-RWP", name="Rawalpindi", province="PB", population=5_400_000)
        cls.d2 = District.objects.create(code="SD-KHI", name="Karachi East", province="SD", population=3_000_000)
        cls.f1 = Facility.objects.create(code="F1", name="Rawalpindi DHQ", district=cls.d1)
        cls.f2 = Facility.objects.create(code="F2", name="Karachi Civil", district=cls.d2)
        cls.dengue = Disease.objects.create(code="DENGUE", name="Dengue")
        cls.admin = User.objects.create_user("admin1", password=PW, role=User.Role.SUPER_ADMIN)
        cls.do1 = User.objects.create_user("do1", password=PW, role=User.Role.DISTRICT_OFFICER, district=cls.d1)
        cls.do2 = User.objects.create_user("do2", password=PW, role=User.Role.DISTRICT_OFFICER, district=cls.d2)
        cls.rep1 = User.objects.create_user("rep1", password=PW, role=User.Role.FACILITY_REPORTER, facility=cls.f1, district=cls.d1)
        start = datetime.date(2026, 10, 5)  # a Monday
        cls.periods = []
        for i in range(6):
            s = start + datetime.timedelta(days=7 * i)
            cls.periods.append(ReportingPeriod.objects.create(
                period_type="WEEKLY", start_date=s, end_date=s + datetime.timedelta(days=6), is_closed=True))
        for p, n in zip(cls.periods, [20, 22, 18, 20, 21, 80]):  # last week spikes
            DiseaseReport.objects.create(facility=cls.f1, disease=cls.dengue, period=p, case_count=n,
                                         status="APPROVED", created_by=cls.rep1)
        cls.rule = AlertRule.objects.create(
            name="Dengue +60%", disease=cls.dengue, comparison_method="PERCENT", percentage_threshold=60,
            minimum_current_cases=30, baseline_period_count=4, severity="HIGH")


class EngineTests(Base):
    def test_spike_creates_one_alert_with_evidence(self):
        engine.run_evaluation(trigger="test")
        alerts = Alert.objects.filter(rule=self.rule)
        self.assertEqual(alerts.count(), 1)
        a = alerts.get()
        self.assertEqual(a.district, self.d1)
        self.assertEqual(a.observed_cases, 80)
        self.assertEqual(a.status, Alert.Status.NEW)
        self.assertTrue(a.evidence)

    def test_evaluation_is_idempotent(self):
        engine.run_evaluation(trigger="test")
        engine.run_evaluation(trigger="test")
        self.assertEqual(Alert.objects.filter(rule=self.rule).count(), 1)

    def test_only_approved_reports_count(self):
        DiseaseReport.objects.filter(period=self.periods[-1]).update(status="SUBMITTED")
        engine.run_evaluation(trigger="test")
        self.assertEqual(Alert.objects.count(), 0)

    def test_small_counts_are_suppressed(self):
        self.rule.minimum_current_cases = 100
        self.rule.save()
        engine.run_evaluation(trigger="test")
        self.assertEqual(Alert.objects.count(), 0)


class WorkflowTests(Base):
    def setUp(self):
        engine.run_evaluation(trigger="test")
        self.alert = Alert.objects.get()

    def test_happy_path(self):
        S = Alert.Status
        workflow.transition(self.alert, S.ACKNOWLEDGED, self.do1)
        workflow.transition(self.alert, S.ASSIGNED, self.do1, assignee=self.do1)
        workflow.transition(self.alert, S.UNDER_INVESTIGATION, self.do1)
        workflow.transition(self.alert, S.RESOLVED, self.do1, "Contained")
        self.alert.refresh_from_db()
        self.assertEqual(self.alert.status, S.RESOLVED)
        self.assertEqual(self.alert.history.count() >= 4, True)

    def test_cannot_skip_steps(self):
        with self.assertRaises(workflow.WorkflowError):
            workflow.transition(self.alert, Alert.Status.RESOLVED, self.do1, "x")

    def test_other_district_officer_is_refused(self):
        with self.assertRaises(workflow.WorkflowError):
            workflow.transition(self.alert, Alert.Status.ACKNOWLEDGED, self.do2)

    def test_reason_required_to_close(self):
        S = Alert.Status
        workflow.transition(self.alert, S.ACKNOWLEDGED, self.do1)
        workflow.transition(self.alert, S.ASSIGNED, self.do1, assignee=self.do1)
        workflow.transition(self.alert, S.UNDER_INVESTIGATION, self.do1)
        with self.assertRaises(workflow.WorkflowError):
            workflow.transition(self.alert, S.DISMISSED, self.do1, "")


class ScopingTests(Base):
    def test_reporter_sees_only_own_facility(self):
        DiseaseReport.objects.create(facility=self.f2, disease=self.dengue, period=self.periods[0], case_count=5, status="APPROVED")
        self.client.login(username="rep1", password=PW)
        r = self.client.get(reverse("surveillance:report_list"))
        self.assertEqual(r.status_code, 200)
        for rep in r.context["page"]:
            self.assertEqual(rep.facility_id, self.f1.pk)

    def test_officer_cannot_open_other_district_alert(self):
        engine.run_evaluation(trigger="test")
        a = Alert.objects.get()
        self.client.login(username="do2", password=PW)
        self.assertEqual(self.client.get(reverse("early_warning:alert_detail", args=[a.pk])).status_code, 404)

    def test_reporter_cannot_see_alerts(self):
        self.client.login(username="rep1", password=PW)
        self.assertIn(self.client.get(reverse("early_warning:alert_list")).status_code, (302, 403))

    def test_anonymous_redirected_to_login(self):
        r = self.client.get(reverse("dashboard"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("login", r["Location"])


class PageSmokeTests(Base):
    def test_main_pages_render_for_admin(self):
        engine.run_evaluation(trigger="test")
        a = Alert.objects.get()
        self.client.login(username="admin1", password=PW)
        names = [("dashboard", []), ("surveillance:report_list", []), ("early_warning:alert_list", []),
                 ("early_warning:alert_detail", [a.pk]), ("analytics:trends", []), ("analytics:comparison", []),
                 ("analytics:completeness", []), ("analytics:map", []), ("notifications:list", []),
                 ("audit:log_list", []), ("reporting:export_center", []), ("core:system_status", []),
                 ("accounts:user_list", []), ("early_warning:rule_list", [])]
        for name, args in names:
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 200)

    def test_exports(self):
        self.client.login(username="admin1", password=PW)
        for fmt, ctype in (("csv", "text/csv"), ("xlsx", "spreadsheetml"), ("pdf", "application/pdf")):
            with self.subTest(fmt=fmt):
                r = self.client.get(reverse("reporting:export_reports", args=[fmt]))
                self.assertEqual(r.status_code, 200)
                self.assertIn(ctype, r["Content-Type"])
