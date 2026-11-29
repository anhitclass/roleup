from unittest import mock

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from planner.models import ContentReport

from .factories import WEDNESDAY, ist, make_plan, make_user


@override_settings(ANTHROPIC_API_KEY="")
class ReportTests(TestCase):
    def setUp(self):
        clock = mock.patch("django.utils.timezone.now", return_value=ist(WEDNESDAY, 7, 0))
        clock.start()
        self.addCleanup(clock.stop)
        self.user = make_user()
        self.plan = make_plan(self.user, WEDNESDAY, [("07:00", 10), ("18:00", 20)])
        self.plan.coach_message = "Aaj ka din tumhara hai!"
        self.plan.save()
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_report_task_and_coach_message(self):
        task = self.plan.tasks.first()
        response = self.client.post(
            "/api/reports/", {"kind": "task", "task_id": task.id, "reason": "harmful"}, format="json", HTTP_X_APP_LANGUAGE="en"
        )
        self.assertEqual(response.status_code, 201)
        self.assertIn("Thanks", response.data["detail"])
        response = self.client.post("/api/reports/", {"kind": "coach", "plan_id": self.plan.id, "reason": "wrong"}, format="json")
        self.assertEqual(response.status_code, 201)
        reports = list(ContentReport.objects.order_by("id"))
        self.assertEqual([r.kind for r in reports], ["task", "coach"])
        self.assertEqual(reports[1].content, "Aaj ka din tumhara hai!")
        self.assertEqual(reports[0].status, "open")

    def test_cannot_report_someone_elses_content_or_bad_input(self):
        other = make_user(username="other")
        other_plan = make_plan(other, WEDNESDAY, [("07:00", 10)])
        missing = self.client.post("/api/reports/", {"kind": "coach", "plan_id": other_plan.id, "reason": "wrong"}, format="json")
        self.assertEqual(missing.status_code, 404)
        bad = self.client.post("/api/reports/", {"kind": "task", "task_id": "abc", "reason": "spam"}, format="json")
        self.assertEqual(bad.status_code, 400)
        self.assertFalse(ContentReport.objects.exists())

    def test_reports_are_deleted_with_account(self):
        self.client.post("/api/reports/", {"kind": "coach", "plan_id": self.plan.id, "reason": "wrong"}, format="json")
        self.user.delete()
        self.assertFalse(ContentReport.objects.exists())
