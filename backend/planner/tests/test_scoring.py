from datetime import time, timedelta

from django.test import TestCase

from competition.models import LeagueMembership
from planner.models import Task
from planner.services.scoring import DAILY_CAP, PERFECT_DAY_BONUS, ScoringError, complete_task, undo_task

from .factories import WEDNESDAY, ist, make_plan, make_user


class ScoringTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.plan = make_plan(
            self.user, WEDNESDAY, [("06:30", 10), ("06:45", 25), ("17:00", 30), ("18:00", 20), ("22:00", 15)]
        )
        self.tasks = list(self.plan.tasks.order_by("order"))

    def league_points(self):
        return LeagueMembership.objects.get(user=self.user).weekly_points

    def test_on_time_gets_full_points_and_streak_starts(self):
        result = complete_task(self.user, self.tasks[1].id, now=ist(WEDNESDAY, 7, 0))
        self.assertEqual(result["awarded"], 25)  # 25 * 1.01 = 25.25
        self.assertEqual(result["streak"], 1)
        self.assertFalse(result["late"])
        self.assertEqual(self.league_points(), 25)
        self.assertEqual(result["new_badges"][0]["code"], "first_task")

    def test_too_early_is_blocked(self):
        with self.assertRaises(ScoringError) as ctx:
            complete_task(self.user, self.tasks[2].id, now=ist(WEDNESDAY, 7, 0))
        self.assertEqual(ctx.exception.code, "too_early")

    def test_late_tick_gets_half_points(self):
        result = complete_task(self.user, self.tasks[0].id, now=ist(WEDNESDAY, 10, 0))
        self.assertTrue(result["late"])
        self.assertEqual(result["awarded"], 5)
        self.assertTrue(Task.objects.get(pk=self.tasks[0].id).was_late)

    def test_rapid_ticking_is_blocked(self):
        now = ist(WEDNESDAY, 21, 0)
        for index, task in enumerate(self.tasks[1:4]):
            complete_task(self.user, task.id, now=now + timedelta(seconds=30 * index))
        with self.assertRaises(ScoringError) as ctx:
            complete_task(self.user, self.tasks[4].id, now=now + timedelta(seconds=90))
        self.assertEqual(ctx.exception.code, "too_fast")

    def test_already_done_and_wrong_user(self):
        complete_task(self.user, self.tasks[1].id, now=ist(WEDNESDAY, 7, 0))
        with self.assertRaises(ScoringError):
            complete_task(self.user, self.tasks[1].id, now=ist(WEDNESDAY, 7, 5))
        other = make_user(username="other")
        with self.assertRaises(ScoringError) as ctx:
            complete_task(other, self.tasks[2].id, now=ist(WEDNESDAY, 17, 0))
        self.assertEqual(ctx.exception.code, "task_not_found")

    def test_only_todays_plan_counts(self):
        with self.assertRaises(ScoringError) as ctx:
            complete_task(self.user, self.tasks[1].id, now=ist(WEDNESDAY + timedelta(days=1), 7, 0))
        self.assertEqual(ctx.exception.code, "not_today")

    def test_daily_cap(self):
        user = make_user(username="capper")
        plan = make_plan(user, WEDNESDAY, [("07:00", 30)] * 8)
        start = ist(WEDNESDAY, 7, 0)
        total = 0
        for index, task in enumerate(plan.tasks.all()):
            result = complete_task(user, task.id, now=start + timedelta(seconds=61 * index))
            total += result["gained"]
        self.assertEqual(total, DAILY_CAP)
        self.assertTrue(result["capped"])
        self.assertEqual(user.profile.__class__.objects.get(user=user).total_xp, DAILY_CAP)

    def test_perfect_day_bonus_and_undo(self):
        when = ist(WEDNESDAY, 21, 0)
        gained = 0
        for index, task in enumerate([self.tasks[i] for i in (1, 2, 3, 4)]):
            result = complete_task(self.user, task.id, now=when + timedelta(minutes=index * 3))
            gained += result["gained"]
        self.assertEqual(result["bonus"], PERFECT_DAY_BONUS)
        self.assertEqual(self.league_points(), gained)

        undone = undo_task(self.user, self.tasks[4].id, now=when + timedelta(minutes=20))
        self.plan.refresh_from_db()
        self.assertFalse(self.plan.perfect_bonus_awarded)
        self.assertEqual(undone["removed"], result["awarded"] + PERFECT_DAY_BONUS)
        self.assertEqual(self.league_points(), gained - undone["removed"])
        self.assertEqual(self.user.profile.__class__.objects.get(user=self.user).total_xp, gained - undone["removed"])

    def test_streak_grows_and_freeze_saves_one_missed_day(self):
        user = make_user(username="streaky")
        day = WEDNESDAY
        streaks = []
        for gap in (0, 1, 2, 2):  # din 1, din 2, (1 din miss) din 4, (1 din miss) din 6
            day = day + timedelta(days=gap)
            plan = make_plan(user, day, [("07:00", 10)])
            streaks.append(complete_task(user, plan.tasks.first().id, now=ist(day, 7, 0))["streak"])
        self.assertEqual(streaks, [1, 2, 3, 1])

    def test_late_night_belongs_to_previous_day(self):
        user = make_user(username="owl", wake_time=time(8, 0), sleep_time=time(0, 30), busy_start=None, busy_end=None)
        plan = make_plan(user, WEDNESDAY, [("23:50", 10), ("00:00", 15)])
        late_task, midnight_task = plan.tasks.order_by("order")
        # Thursday 00:20 abhi bhi Wednesday ka din hai (din 4 baje badalta hai)
        result = complete_task(user, midnight_task.id, now=ist(WEDNESDAY + timedelta(days=1), 0, 20))
        self.assertFalse(result["late"])
        result = complete_task(user, late_task.id, now=ist(WEDNESDAY + timedelta(days=1), 0, 25))
        self.assertFalse(result["late"])
