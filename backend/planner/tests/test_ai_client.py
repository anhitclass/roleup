from types import SimpleNamespace
from unittest import mock

from django.test import TestCase, override_settings

from planner.models import DailyPlan
from planner.services.generator import get_or_create_plan

from .factories import WEDNESDAY, make_user

VALID_PLAN = {
    "coach_message": "Chalo champion, aaj ki innings shuru!",
    "tasks": [
        {"time": "06:30", "title": "Uthkar stretching", "why": "Body jagao", "pillar": "discipline", "duration_min": 10, "points": 10, "proof": "none"},
        {"time": "06:45", "title": "20 minute running", "why": "Stamina", "pillar": "body", "duration_min": 20, "points": 25, "proof": "steps"},
        {"time": "17:15", "title": "Catching drill", "why": "Fielding", "pillar": "skill", "duration_min": 30, "points": 30, "proof": "photo"},
        {"time": "22:00", "title": "Sone ki taiyari", "why": "Neend", "pillar": "discipline", "duration_min": 10, "points": 15, "proof": "none"},
    ],
}
INVALID_PLAN = {"coach_message": "x", "tasks": VALID_PLAN["tasks"][:2]}


def tool_response(data, call_id="toolu_1"):
    block = SimpleNamespace(type="tool_use", id=call_id, name="save_daily_plan", input=data)
    return SimpleNamespace(content=[block])


@override_settings(ANTHROPIC_API_KEY="test-key", AI_MODEL="claude-haiku-5-5")
class AiPlanTests(TestCase):
    def setUp(self):
        self.user = make_user()

    @mock.patch("anthropic.Anthropic")
    def test_ai_plan_is_used_when_valid(self, client_class):
        create = client_class.return_value.messages.create
        create.return_value = tool_response(VALID_PLAN)
        plan = get_or_create_plan(self.user, WEDNESDAY)
        self.assertEqual(plan.source, DailyPlan.Source.AI)
        self.assertEqual(plan.coach_message, VALID_PLAN["coach_message"])
        self.assertEqual([t.title for t in plan.tasks.order_by("order")], [t["title"] for t in VALID_PLAN["tasks"]])
        kwargs = create.call_args.kwargs
        self.assertEqual(kwargs["model"], "claude-haiku-5-5")
        self.assertEqual(kwargs["tool_choice"], {"type": "tool", "name": "save_daily_plan"})
        self.assertIn("Cricketer", kwargs["messages"][0]["content"])

    @mock.patch("anthropic.Anthropic")
    def test_invalid_plan_gets_one_retry_with_feedback(self, client_class):
        create = client_class.return_value.messages.create
        create.side_effect = [tool_response(INVALID_PLAN, "toolu_bad"), tool_response(VALID_PLAN, "toolu_good")]
        plan = get_or_create_plan(self.user, WEDNESDAY)
        self.assertEqual(plan.source, DailyPlan.Source.AI)
        retry_messages = create.call_args_list[1].kwargs["messages"]
        feedback = retry_messages[-1]["content"][0]
        self.assertEqual(feedback["type"], "tool_result")
        self.assertEqual(feedback["tool_use_id"], "toolu_bad")
        self.assertTrue(feedback["is_error"])

    @mock.patch("anthropic.Anthropic")
    def test_falls_back_to_template_when_ai_fails(self, client_class):
        client_class.return_value.messages.create.side_effect = RuntimeError("network down")
        with self.assertLogs("planner", level="ERROR"):
            plan = get_or_create_plan(self.user, WEDNESDAY)
        self.assertEqual(plan.source, DailyPlan.Source.TEMPLATE)
        self.assertGreaterEqual(plan.tasks.count(), 3)
