from datetime import time

from django.test import TestCase

from planner.services.guardrails import MAX_PLAN_POINTS, PlanRejected, clean_plan
from planner.services.timeutils import offset

from .factories import SUNDAY, WEDNESDAY, make_user


def task(clock, title, pillar="body", duration=15, points=15):
    return {"time": clock, "title": title, "why": "test", "pillar": pillar, "duration_min": duration, "points": points, "proof": "none"}


class GuardrailTests(TestCase):
    def setUp(self):
        self.profile = make_user().profile

    def test_unsafe_tasks_are_removed_without_false_positives(self):
        raw = [
            task("06:40", "Crash diet shuru karo"),
            task("07:00", "Intermittent fasting try karo"),
            task("07:20", "Whey protein shake piyo"),
            task("07:40", "Aaj breakfast skip karo"),
            task("17:00", "Fast bowling ki practice"),
            task("18:00", "Protein wala nashta"),
            task("21:00", "Sone ki taiyari", pillar="discipline"),
        ]
        tasks, notes = clean_plan(raw, self.profile, WEDNESDAY)
        titles = [t.title for t in tasks]
        self.assertEqual(titles, ["Fast bowling ki practice", "Protein wala nashta", "Sone ki taiyari"])
        self.assertEqual(sum("unsafe" in note for note in notes), 4)

    def test_busy_hours_blocked_on_weekdays_only(self):
        raw = [task("06:40", "A"), task("10:00", "College ke beech task"), task("17:00", "B"), task("21:00", "C")]
        weekday, _ = clean_plan(raw, self.profile, WEDNESDAY)
        sunday, _ = clean_plan(raw, self.profile, SUNDAY)
        self.assertNotIn("College ke beech task", [t.title for t in weekday])
        self.assertIn("College ke beech task", [t.title for t in sunday])

    def test_task_running_into_busy_time_is_dropped(self):
        raw = [task("08:50", "Lamba task", duration=30), task("06:40", "A"), task("17:00", "B"), task("21:00", "C")]
        tasks, _ = clean_plan(raw, self.profile, WEDNESDAY)
        self.assertNotIn("Lamba task", [t.title for t in tasks])

    def test_tasks_during_sleep_are_dropped(self):
        raw = [task("05:00", "Bahut jaldi"), task("23:30", "Bahut der"), task("06:40", "A"), task("17:00", "B"), task("22:10", "C", duration=10)]
        tasks, _ = clean_plan(raw, self.profile, WEDNESDAY)
        self.assertEqual([t.title for t in tasks], ["A", "B", "C"])

    def test_awake_window_crossing_midnight(self):
        self.profile.wake_time = time(8, 0)
        self.profile.sleep_time = time(0, 30)
        raw = [task("08:10", "A"), task("17:00", "B"), task("23:45", "Raat ka task", duration=10)]
        tasks, _ = clean_plan(raw, self.profile, WEDNESDAY)
        self.assertEqual([t.title for t in tasks], ["A", "B", "Raat ka task"])

    def test_rejects_when_too_few_valid_tasks(self):
        with self.assertRaises(PlanRejected):
            clean_plan([task("06:40", "A"), task("17:00", "B")], self.profile, WEDNESDAY)
        with self.assertRaises(PlanRejected):
            clean_plan("not a list", self.profile, WEDNESDAY)

    def test_total_points_are_capped(self):
        raw = [task(f"{17 + i // 2}:{(i % 2) * 30:02d}", f"T{i}", duration=10, points=30) for i in range(8)]
        tasks, _ = clean_plan(raw, self.profile, WEDNESDAY)
        self.assertLessEqual(sum(t.points for t in tasks), MAX_PLAN_POINTS)

    def test_time_budget_is_enforced(self):
        self.profile.free_minutes = 30
        raw = [task("06:40", "A", duration=10), task("17:00", "Bada", duration=60), task("19:00", "B", duration=15), task("21:00", "C", duration=10)]
        tasks, _ = clean_plan(raw, self.profile, WEDNESDAY)
        self.assertNotIn("Bada", [t.title for t in tasks])
        self.assertLessEqual(sum(t.duration_min for t in tasks), 60)

    def test_values_are_clamped_and_sorted(self):
        raw = [task("21:00", "C", points=500, duration=1), task("06:40", "A", points=-3), {**task("17:00", "B"), "proof": "selfie"}]
        tasks, _ = clean_plan(raw, self.profile, WEDNESDAY)
        self.assertEqual([t.title for t in tasks], ["A", "B", "C"])
        self.assertEqual(tasks[2].points, 30)
        self.assertEqual(tasks[2].duration_min, 5)
        self.assertEqual(tasks[0].points, 5)
        self.assertEqual(tasks[1].proof, "none")
        offsets = [offset(t.time, self.profile.wake_time) for t in tasks]
        self.assertEqual(offsets, sorted(offsets))
