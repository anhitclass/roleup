from datetime import date, timedelta
from unittest import mock

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.models import Profile, User
from arena.models import ChallengeEntry, Duel, FocusSession, SeasonResult
from competition.models import LeagueMembership, UserBadge
from competition.services import ensure_membership
from planner.models import DailyPlan
from planner.services.scoring import complete_task
from planner.tests.factories import WEDNESDAY, ist, make_plan, make_user
from social.models import Post


def client_for(user, lang="en"):
    client = APIClient()
    client.force_authenticate(user)
    client.credentials(HTTP_X_APP_LANGUAGE=lang)
    return client


class Clock:
    """timezone.now ko test me aage-peeche karne ke liye."""

    def __init__(self, testcase, moment):
        self.patcher = mock.patch("django.utils.timezone.now", return_value=moment)
        self.mock = self.patcher.start()
        testcase.addCleanup(self.patcher.stop)

    def set(self, moment):
        self.mock.return_value = moment


@override_settings(ANTHROPIC_API_KEY="")
class ArenaTests(TestCase):
    def setUp(self):
        self.clock = Clock(self, ist(WEDNESDAY, 9, 0))
        self.rahul = make_user("rahul")
        self.priya = make_user("priya", persona_slug="doctor")
        for user in (self.rahul, self.priya):
            ensure_membership(user, WEDNESDAY)

    # ---------- Focus ----------
    def test_focus_full_session_earns_points_and_early_stop_does_not(self):
        rahul = client_for(self.rahul)
        self.assertEqual(rahul.post("/api/focus/start/", {"minutes": 30}, format="json").status_code, 400)
        session = rahul.post("/api/focus/start/", {"minutes": 25}, format="json").data
        early = rahul.post(f"/api/focus/{session['id']}/finish/", {}, format="json").data
        self.assertEqual((early["status"], early["points"]), ("abandoned", 0))

        session = rahul.post("/api/focus/start/", {"minutes": 50}, format="json").data
        self.clock.set(ist(WEDNESDAY, 9, 50))
        done = rahul.post(f"/api/focus/{session['id']}/finish/", {}, format="json").data
        self.assertEqual((done["status"], done["points"]), ("completed", 10))
        self.assertEqual(LeagueMembership.objects.get(user=self.rahul).weekly_points, 10)
        summary = rahul.get("/api/focus/").data
        self.assertEqual((summary["today_minutes"], summary["board"][0]["username"]), (50, "rahul"))

    def test_focus_daily_cap(self):
        for i in range(4):
            FocusSession.objects.create(user=self.rahul, date=WEDNESDAY, planned_minutes=50, started_at=ist(WEDNESDAY, 6, 0),
                                        status="completed", focused_minutes=50, points=10 if i < 3 else 0)
        rahul = client_for(self.rahul)
        session = rahul.post("/api/focus/start/", {"minutes": 25}, format="json").data
        self.clock.set(ist(WEDNESDAY, 9, 25))
        done = rahul.post(f"/api/focus/{session['id']}/finish/", {}, format="json").data
        self.assertEqual(done["points"], 0)
        self.assertIn("limit", done["detail"])

    # ---------- Duels ----------
    def test_duel_flow_and_winner(self):
        rahul, priya = client_for(self.rahul), client_for(self.priya)
        sent = rahul.post("/api/duels/", {"username": "priya"}, format="json")
        self.assertEqual(sent.status_code, 201)
        self.assertEqual(rahul.post("/api/duels/", {"username": "priya"}, format="json").data["code"], "duel_exists")
        duel_id = sent.data["duel"]["id"]
        self.assertEqual(rahul.post(f"/api/duels/{duel_id}/accept/").status_code, 404)  # sirf opponent accept kare
        self.assertEqual(priya.post(f"/api/duels/{duel_id}/accept/").status_code, 200)

        make_plan(self.rahul, WEDNESDAY, [("08:00", 20)])
        complete_task(self.rahul, DailyPlan.objects.get(user=self.rahul).tasks.first().id, now=ist(WEDNESDAY, 9, 0))
        live = rahul.get("/api/duels/").data["open"][0]
        self.assertGreater(live["my_score"], live["their_score"])

        self.clock.set(ist(WEDNESDAY + timedelta(days=8), 9, 0))
        result = rahul.get("/api/duels/").data["recent"][0]
        self.assertEqual(result["result"], "won")
        self.assertTrue(UserBadge.objects.filter(user=self.rahul, code="duel_winner").exists())
        self.assertTrue(Post.objects.filter(user=self.rahul, meta__code="duel_winner").exists())

    def test_duel_only_with_rivals(self):
        stranger = make_user("stranger", league_tier=4)
        ensure_membership(stranger, WEDNESDAY)
        reply = client_for(self.rahul).post("/api/duels/", {"username": "stranger"}, format="json")
        self.assertEqual(reply.data["code"], "duel_not_rival")

    # ---------- Squads ----------
    def test_squad_create_join_streak_and_leave(self):
        rahul, priya = client_for(self.rahul), client_for(self.priya)
        squad = rahul.post("/api/squad/", {"name": "Early Birds"}, format="json").data["squad"]
        self.assertEqual(rahul.post("/api/squad/", {"name": "Second"}, format="json").data["code"], "squad_already")
        self.assertEqual(priya.post("/api/squad/join/", {"code": squad["code"].lower()}, format="json").status_code, 200)
        for user in (self.rahul, self.priya):
            for back in (1, 0):
                day = WEDNESDAY - timedelta(days=back)
                plan = make_plan(user, day, [("08:00", 10)])
                complete_task(user, plan.tasks.first().id, now=ist(day, 8, 30) + timedelta(minutes=back))
        data = rahul.get("/api/squad/").data["squad"]
        self.assertEqual((len(data["members"]), data["streak"], data["rank"]), (2, 2, 1))
        board = rahul.get("/api/squad/leaderboard/").data
        self.assertTrue(board[0]["is_mine"])
        rahul.post("/api/squad/leave/")
        priya.post("/api/squad/leave/")
        self.assertIsNone(rahul.get("/api/squad/").data["squad"])

    def test_squad_name_moderation(self):
        reply = client_for(self.rahul).post("/api/squad/", {"name": "www.spam.com"}, format="json")
        self.assertEqual(reply.data["code"], "ugc_contact")

    # ---------- Season ----------
    def test_season_ranking_and_trophies(self):
        DailyPlan.objects.create(user=self.rahul, date=date(2026, 11, 10), points_earned=500)
        DailyPlan.objects.create(user=self.priya, date=date(2026, 11, 12), points_earned=300)
        DailyPlan.objects.create(user=self.priya, date=WEDNESDAY, points_earned=40)
        data = client_for(self.priya).get("/api/season/").data
        self.assertEqual((data["label"], data["my_rank"], data["my_points"]), ("December 2026", 1, 40))
        self.assertEqual(SeasonResult.objects.get(user=self.rahul).rank, 1)
        self.assertTrue(UserBadge.objects.filter(user=self.rahul, code="season_gold").exists())
        self.assertTrue(UserBadge.objects.filter(user=self.priya, code="season_silver").exists())
        self.assertEqual(data["hall_of_fame"][0]["label"], "November 2026")
        client_for(self.priya).get("/api/season/")
        self.assertEqual(UserBadge.objects.filter(code="season_gold").count(), 1)

    # ---------- Challenges ----------
    def test_challenge_join_check_in_and_finish(self):
        rahul = client_for(self.rahul, "hi")
        challenges = rahul.get("/api/challenges/").data
        self.assertEqual(len(challenges), 5)
        self.assertEqual(challenges[0]["title"], "21 दिन जल्दी उठें")
        self.assertEqual(rahul.post("/api/challenges/early-riser/checkin/").data["code"], "challenge_join_first")
        rahul.post("/api/challenges/early-riser/join/")
        self.assertEqual(rahul.post("/api/challenges/early-riser/checkin/").status_code, 200)
        self.assertEqual(rahul.post("/api/challenges/early-riser/checkin/").data["code"], "challenge_checked")

        entry = ChallengeEntry.objects.get(user=self.rahul)
        entry.check_in_count, entry.last_check_in = 20, WEDNESDAY - timedelta(days=1)
        entry.save()
        self.clock.set(ist(WEDNESDAY + timedelta(days=1), 9, 0))
        finished = rahul.post("/api/challenges/early-riser/checkin/").data
        self.assertTrue(finished["completed"])
        self.assertTrue(UserBadge.objects.filter(user=self.rahul, code="challenge_finisher").exists())
        feed = client_for(self.priya, "en").get("/api/feed/").data["posts"]
        self.assertIn("21-day early riser", feed[0]["text"])

    # ---------- College / company ----------
    def test_org_join_and_leaderboard(self):
        client_for(self.rahul).post("/api/orgs/join/", {"name": "IIT Delhi", "kind": "college"}, format="json")
        client_for(self.priya).post("/api/orgs/join/", {"name": "iit delhi"}, format="json")
        DailyPlan.objects.create(user=self.priya, date=WEDNESDAY, points_earned=70)
        board = client_for(self.rahul).get("/api/orgs/leaderboard/").data
        self.assertEqual((board["mine"]["name"], board["mine"]["members"], board["mine"]["points"]), ("IIT Delhi", 2, 70))
        self.assertEqual(board["team"][0]["username"], "priya")
        self.assertEqual(client_for(self.rahul).get("/api/me/").data["organization_name"], "IIT Delhi")
        self.assertEqual(len(client_for(self.rahul).get("/api/orgs/", {"q": "iit"}).data), 1)

    # ---------- Mission ----------
    def test_mission(self):
        rahul = client_for(self.rahul)
        self.assertEqual(rahul.put("/api/mission/", {"title": "Prelims", "target_date": "2026-11-01"}, format="json").data["code"], "mission_date")
        saved = rahul.put("/api/mission/", {"title": "Prelims", "target_date": "2027-05-24"}, format="json").data
        self.assertEqual(saved["mission"]["days_left"], 173)
        self.assertIsNone(rahul.delete("/api/mission/").data["mission"])

    # ---------- Coach ----------
    def test_coach_fallback_and_distress(self):
        rahul = client_for(self.rahul, "hinglish")
        self.assertIn("Coach Arjun", rahul.get("/api/coach/").data["greeting"])
        reply = rahul.post("/api/coach/", {"text": "Aaj workout nahi hua"}, format="json").data
        self.assertIn("10 minute", reply["answer"]["text"])
        distress = rahul.post("/api/coach/", {"text": "mujhe jeena nahi hai"}, format="json").data
        self.assertIn("14416", distress["answer"]["text"])
        self.assertEqual(len(rahul.get("/api/coach/").data["messages"]), 4)
        answer_id = reply["answer"]["id"]
        self.assertEqual(rahul.post(f"/api/coach/{answer_id}/report/").status_code, 200)
        self.assertEqual(rahul.post(f"/api/coach/{reply['question']['id']}/report/").status_code, 404)
        self.assertEqual(client_for(self.priya).post(f"/api/coach/{answer_id}/report/").status_code, 404)

    @override_settings(ANTHROPIC_API_KEY="test-key")
    @mock.patch("anthropic.Anthropic")
    def test_coach_uses_ai_but_never_for_distress(self, client_class):
        block = mock.Mock(type="text", text="Chalo, 10 minute ki walk se shuru karte hain!")
        client_class.return_value.messages.create.return_value = mock.Mock(content=[block])
        rahul = client_for(self.rahul)
        self.assertEqual(rahul.post("/api/coach/", {"text": "motivation do"}, format="json").data["answer"]["text"], block.text)
        rahul.post("/api/coach/", {"text": "I want to end my life"}, format="json")
        self.assertEqual(client_class.return_value.messages.create.call_count, 1)

    # ---------- Comeback ----------
    def test_comeback_badge_after_break(self):
        self.rahul.profile.last_active_date = WEDNESDAY - timedelta(days=5)
        self.rahul.profile.current_streak = 4
        self.rahul.profile.save()
        plan = make_plan(self.rahul, WEDNESDAY, [("08:00", 10)])
        result = complete_task(self.rahul, plan.tasks.first().id, now=ist(WEDNESDAY, 9, 0))
        self.assertTrue(result["comeback"])
        self.assertIn("comeback", [b["code"] for b in result["new_badges"]])


@override_settings(ANTHROPIC_API_KEY="")
class SignupGrowthTests(TestCase):
    def setUp(self):
        self.clock = Clock(self, ist(WEDNESDAY, 9, 0))
        self.client = APIClient()

    def register(self, username, **extra):
        return self.client.post("/api/auth/register/", {"username": username, "password": "Champion@2026", **extra}, format="json")

    def test_date_of_birth_checks_age(self):
        self.assertEqual(self.register("young", date_of_birth="2010-05-01").status_code, 400)
        self.assertEqual(self.register("future", date_of_birth="2030-01-01").status_code, 400)
        self.assertEqual(self.register("adult", date_of_birth="2000-05-01").status_code, 201)
        self.assertEqual(Profile.objects.get(user__username="adult").date_of_birth, date(2000, 5, 1))

    def test_referral_rewards_both_after_three_days(self):
        inviter = make_user("inviter")
        code = inviter.profile.referral_code
        self.assertEqual(len(code), 6)
        self.assertEqual(self.register("friend", age_confirmed=True, referral_code="NOPE12").status_code, 400)
        self.assertEqual(self.register("friend", age_confirmed=True, referral_code=code.lower()).status_code, 201)
        friend = User.objects.get(username="friend")
        profile = friend.profile
        profile.persona = inviter.profile.persona
        profile.onboarding_complete = True
        profile.save()
        for back in (2, 1, 0):
            day = WEDNESDAY - timedelta(days=back)
            plan = make_plan(friend, day, [("08:00", 10)])
            complete_task(friend, plan.tasks.first().id, now=ist(day, 8, 30))
        self.assertTrue(Profile.objects.get(user=friend).referral_rewarded)
        self.assertEqual(Profile.objects.get(user=inviter).streak_freezes, 2)
        self.assertTrue(UserBadge.objects.filter(user=inviter, code="recruiter").exists())
        stats = client_for(inviter).get("/api/referral/").data
        self.assertEqual((stats["invited"], stats["rewarded"]), (1, 1))
        self.assertIn(code, stats["share_text"])

    def test_goal_tracks_split_leagues_and_wrapped(self):
        student = make_user("student1", goal="discipline", occupation="student")
        aspirant = make_user("aspirant1", goal="exam")
        self.assertNotEqual(ensure_membership(student, WEDNESDAY).league_id, ensure_membership(aspirant, WEDNESDAY).league_id)
        self.assertEqual(client_for(aspirant).get("/api/league/current/").data["league"]["track_name"], "Exam aspirants")
        plan = make_plan(student, WEDNESDAY, [("08:00", 10)])
        complete_task(student, plan.tasks.first().id, now=ist(WEDNESDAY, 9, 0))
        wrapped = client_for(student).get("/api/wrapped/").data
        self.assertEqual((wrapped["label"], wrapped["tasks_done"], wrapped["active_days"]), ("December 2026", 1, 1))
