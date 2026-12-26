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


class WeeklyEntryTests(Base):
    """One-screen entry: blank rows are skipped, zero is saved, bad rows block the whole save."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        s = cls.periods[-1].end_date + datetime.timedelta(days=1)
        cls.open_period = ReportingPeriod.objects.create(
            period_type="WEEKLY", start_date=s, end_date=s + datetime.timedelta(days=6), is_closed=False)
        cls.measles = Disease.objects.create(code="MEASLES", name="Measles")

    def _post(self, **extra):
        data = {"facility": self.f1.pk, "period": self.open_period.pk}
        data.update(extra)
        return self.client.post(reverse("surveillance:report_bulk"), data)

    def test_blank_skipped_and_zero_saved(self):
        self.client.login(username="rep1", password=PW)
        self._post(**{f"d{self.dengue.pk}-total": "12", f"d{self.measles.pk}-total": "0"})
        qs = DiseaseReport.objects.filter(period=self.open_period, facility=self.f1)
        self.assertEqual(qs.count(), 2)
        self.assertEqual(qs.get(disease=self.measles).case_count, 0)
        self.assertTrue(all(r.status == "DRAFT" for r in qs))

    def test_invalid_row_saves_nothing(self):
        self.client.login(username="rep1", password=PW)
        self._post(**{f"d{self.dengue.pk}-total": "10", f"d{self.measles.pk}-total": "5", f"d{self.measles.pk}-confirmed": "9"})
        self.assertEqual(DiseaseReport.objects.filter(period=self.open_period).count(), 0)

    def test_submit_marks_submitted(self):
        self.client.login(username="rep1", password=PW)
        self._post(submit="1", **{f"d{self.dengue.pk}-total": "7"})
        self.assertEqual(DiseaseReport.objects.get(period=self.open_period).status, "SUBMITTED")

    def test_reporter_cannot_target_other_facility(self):
        self.client.login(username="rep1", password=PW)
        self.client.post(reverse("surveillance:report_bulk"),
                         {"facility": self.f2.pk, "period": self.open_period.pk, f"d{self.dengue.pk}-total": "3"})
        self.assertFalse(DiseaseReport.objects.filter(facility=self.f2, period=self.open_period).exists())

    def test_officer_cannot_use_entry_screen(self):
        self.client.login(username="do1", password=PW)
        self.assertNotEqual(self.client.get(reverse("surveillance:report_bulk")).status_code, 200)


class ReviewQueueTests(Base):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        p = cls.periods[-1]
        cls.mine = DiseaseReport.objects.create(facility=cls.f1, disease=cls.dengue, period=cls.periods[0],
                                                case_count=5, status="SUBMITTED", created_by=cls.rep1)
        cls.theirs = DiseaseReport.objects.create(facility=cls.f2, disease=cls.dengue, period=p,
                                                  case_count=4, status="SUBMITTED", created_by=cls.rep1)

    def test_officer_sees_only_own_district(self):
        self.client.login(username="do1", password=PW)
        resp = self.client.get(reverse("surveillance:review_queue"))
        self.assertEqual(resp.status_code, 200)
        ids = [r["report"].pk for r in resp.context["rows"]]
        self.assertEqual(ids, [self.mine.pk])

    def test_bulk_approve_respects_scope(self):
        self.client.login(username="do1", password=PW)
        self.client.post(reverse("surveillance:review_bulk"), {"ids": [self.mine.pk, self.theirs.pk]})
        self.mine.refresh_from_db(); self.theirs.refresh_from_db()
        self.assertEqual(self.mine.status, "APPROVED")
        self.assertEqual(self.theirs.status, "SUBMITTED")

    def test_reporter_refused(self):
        self.client.login(username="rep1", password=PW)
        self.assertNotEqual(self.client.get(reverse("surveillance:review_queue")).status_code, 200)


class DistrictAndHelpTests(Base):
    def test_district_page_scoped(self):
        self.client.login(username="do1", password=PW)
        self.assertEqual(self.client.get(reverse("locations:district_detail", args=[self.d1.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("locations:district_detail", args=[self.d2.pk])).status_code, 404)

    def test_admin_can_open_any_district(self):
        self.client.login(username="admin1", password=PW)
        self.assertEqual(self.client.get(reverse("locations:district_detail", args=[self.d2.pk])).status_code, 200)

    def test_help_page(self):
        self.client.login(username="rep1", password=PW)
        self.assertEqual(self.client.get(reverse("core:help")).status_code, 200)


class SearchTests(Base):
    def test_search_finds_district_facility_and_disease(self):
        self.client.login(username="admin1", password=PW)
        resp = self.client.get(reverse("core:search"), {"q": "rawal"})
        keys = {s["key"] for s in resp.context["sections"]}
        self.assertIn("districts", keys)
        self.assertIn("facilities", keys)
        resp = self.client.get(reverse("core:search"), {"q": "dengue"})
        self.assertIn("diseases", {s["key"] for s in resp.context["sections"]})
        self.assertIn("reports", {s["key"] for s in resp.context["sections"]})

    def test_province_name_matches_its_districts(self):
        self.client.login(username="admin1", password=PW)
        resp = self.client.get(reverse("core:search"), {"q": "punjab"})
        titles = [i["title"] for s in resp.context["sections"] if s["key"] == "districts" for i in s["items"]]
        self.assertEqual(titles, ["Rawalpindi"])

    def test_results_are_scoped_to_the_user(self):
        self.client.login(username="do1", password=PW)
        resp = self.client.get(reverse("core:search"), {"q": "karachi"})
        self.assertEqual(resp.context["total"], 0)

    def test_users_only_visible_to_admin(self):
        self.client.login(username="do1", password=PW)
        self.assertNotIn("users", {t["key"] for t in self.client.get(reverse("core:search"), {"q": "rep1"}).context["tabs"]})
        self.client.login(username="admin1", password=PW)
        self.assertIn("users", {s["key"] for s in self.client.get(reverse("core:search"), {"q": "rep1"}).context["sections"]})

    def test_short_query_returns_nothing(self):
        self.client.login(username="admin1", password=PW)
        self.assertEqual(self.client.get(reverse("core:search"), {"q": "r"}).context["total"], 0)

    def test_type_filter(self):
        self.client.login(username="admin1", password=PW)
        resp = self.client.get(reverse("core:search"), {"q": "rawal", "type": "districts"})
        self.assertEqual([s["key"] for s in resp.context["sections"]], ["districts"])


class AlertBoardAndRuleTestTests(Base):
    def test_board_scoped_by_district(self):
        engine.run_evaluation(trigger="test")
        self.client.login(username="do1", password=PW)
        resp = self.client.get(reverse("early_warning:alert_board"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(sum(c["count"] for c in resp.context["columns"]), 1)
        self.client.login(username="do2", password=PW)
        resp = self.client.get(reverse("early_warning:alert_board"))
        self.assertEqual(sum(c["count"] for c in resp.context["columns"]), 0)

    def test_rule_test_creates_nothing(self):
        before = Alert.objects.count()
        self.client.login(username="admin1", password=PW)
        resp = self.client.get(reverse("early_warning:rule_test", args=[self.rule.pk]))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context["hit_count"], 1)
        self.assertEqual(Alert.objects.count(), before)

    def test_rule_test_is_admin_only(self):
        self.client.login(username="do1", password=PW)
        self.assertNotEqual(self.client.get(reverse("early_warning:rule_test", args=[self.rule.pk])).status_code, 200)


class SystemSettingsTests(Base):
    def test_admin_can_change_and_value_takes_effect(self):
        self.client.login(username="admin1", password=PW)
        data = {"platform_name": "Sehat Alert", "platform_tagline": "Pakistan", "show_demo_banner": "on",
                "recheck_on_late_approval": "on"}
        resp = self.client.post(reverse("core:system_settings"), data)
        self.assertEqual(resp.status_code, 302)
        page = self.client.get(reverse("dashboard"))
        self.assertContains(page, "Sehat Alert")

    def test_non_admin_refused(self):
        self.client.login(username="do1", password=PW)
        self.assertNotEqual(self.client.get(reverse("core:system_settings")).status_code, 200)

    def test_blank_name_rejected(self):
        self.client.login(username="admin1", password=PW)
        resp = self.client.post(reverse("core:system_settings"), {"platform_name": "", "platform_tagline": "x"})
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.context["form"].errors)
