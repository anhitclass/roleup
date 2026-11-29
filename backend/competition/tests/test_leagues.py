from datetime import timedelta

from django.test import TestCase

from competition.models import League, LeagueMembership, UserBadge
from competition.services import add_points, close_pending_weeks, ensure_membership, week_start_for
from planner.tests.factories import WEDNESDAY, ist, make_user

NEXT_MONDAY = week_start_for(WEDNESDAY) + timedelta(days=7)


class LeagueTests(TestCase):
    def make_league_users(self, count, tier=0, prefix="u"):
        users = []
        for i in range(count):
            user = make_user(username=f"{prefix}{i}", league_tier=tier)
            ensure_membership(user, WEDNESDAY)
            users.append(user)
        return users

    def test_league_fills_to_30_then_opens_a_new_one(self):
        self.make_league_users(31)
        sizes = sorted(league.memberships.count() for league in League.objects.all())
        self.assertEqual(sizes, [1, 30])

    def test_same_tier_only(self):
        self.make_league_users(2, tier=0, prefix="b")
        self.make_league_users(2, tier=2, prefix="g")
        self.assertEqual(League.objects.count(), 2)

    def test_week_close_promotes_and_demotes(self):
        users = self.make_league_users(30, tier=2)
        for points, user in enumerate(reversed(users), start=1):
            add_points(user, WEDNESDAY, points)  # users[0] ke 30 points, users[29] ka 1

        closed = close_pending_weeks(now=ist(NEXT_MONDAY, 7, 0))
        self.assertEqual(closed, 1)
        tiers = [user.profile.__class__.objects.get(user=user).league_tier for user in users]
        self.assertEqual(tiers[:5], [3] * 5)
        self.assertEqual(tiers[5:25], [2] * 20)
        self.assertEqual(tiers[25:], [1] * 5)
        champion = LeagueMembership.objects.get(user=users[0])
        self.assertEqual((champion.final_rank, champion.result), (1, "promoted"))
        self.assertTrue(UserBadge.objects.filter(user=users[0], code="weekly_champion").exists())

    def test_results_wait_until_monday_morning(self):
        self.make_league_users(6)
        self.assertEqual(close_pending_weeks(now=ist(NEXT_MONDAY, 5, 0)), 0)
        self.assertEqual(close_pending_weeks(now=ist(NEXT_MONDAY, 6, 30)), 1)
        self.assertEqual(close_pending_weeks(now=ist(NEXT_MONDAY, 7, 0)), 0)

    def test_bronze_has_no_demotion_and_small_leagues_move_fewer(self):
        users = self.make_league_users(7, tier=0)
        for points, user in enumerate(reversed(users), start=1):
            add_points(user, WEDNESDAY, points)
        close_pending_weeks(now=ist(NEXT_MONDAY, 7, 0))
        results = [LeagueMembership.objects.get(user=user).result for user in users]
        self.assertEqual(results.count("promoted"), 1)
        self.assertEqual(results.count("demoted"), 0)

    def test_zero_points_never_promote(self):
        self.make_league_users(12, tier=1)
        close_pending_weeks(now=ist(NEXT_MONDAY, 7, 0))
        self.assertFalse(LeagueMembership.objects.filter(result="promoted").exists())
        self.assertFalse(UserBadge.objects.exists())

    def test_solo_mode_skips_leagues(self):
        user = make_user(username="solo", solo_mode=True)
        self.assertIsNone(ensure_membership(user, WEDNESDAY))
        add_points(user, WEDNESDAY, 50)
        self.assertFalse(LeagueMembership.objects.exists())

    def test_points_ignored_after_week_closed(self):
        (user,) = self.make_league_users(1)
        add_points(user, WEDNESDAY, 10)
        close_pending_weeks(now=ist(NEXT_MONDAY, 7, 0))
        add_points(user, WEDNESDAY, 10)
        self.assertEqual(LeagueMembership.objects.get(user=user).weekly_points, 10)
