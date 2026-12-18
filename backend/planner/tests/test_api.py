from unittest import mock

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from competition.models import LeagueMembership

from .factories import WEDNESDAY, ist

ONBOARDING = {
    "language": "hinglish",
    "persona_slug": "cricketer",
    "occupation": "student",
    "busy_start": "09:00",
    "busy_end": "16:00",
    "wake_time": "06:30",
    "sleep_time": "22:30",
    "free_minutes": 120,
    "fitness_level": "beginner",
    "goal": "fitness",
    "intensity": "normal",
    "health_notes": "",
}


@override_settings(ANTHROPIC_API_KEY="")
class ApiFlowTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.clock = mock.patch("django.utils.timezone.now", return_value=ist(WEDNESDAY, 7, 0))
        self.clock.start()
        self.addCleanup(self.clock.stop)

    def register(self, username="rahul", age_confirmed=True):
        return self.client.post(
            "/api/auth/register/",
            {"username": username, "password": "Champion@2026", "age_confirmed": age_confirmed},
            format="json",
        )

    def test_full_mvp_flow(self):
        self.assertEqual(self.register(age_confirmed=False).status_code, 400)
        response = self.register()
        self.assertEqual(response.status_code, 201)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")

        me = self.client.get("/api/me/").data
        self.assertFalse(me["onboarding_complete"])
        self.assertEqual(self.client.get("/api/plans/today/").status_code, 400)

        personas = self.client.get("/api/personas/").data
        self.assertEqual(len(personas), 12)
        # Pehle 6 aam role models, phir 6 "Sarkari Naukri" wale
        self.assertEqual([p["category"] for p in personas], ["general"] * 6 + ["govt"] * 6)
        self.assertIn("ias-officer", {p["slug"] for p in personas})

        bad = dict(ONBOARDING, wake_time="06:30", sleep_time="04:30")
        self.assertEqual(self.client.post("/api/onboarding/", bad, format="json").status_code, 400)
        response = self.client.post("/api/onboarding/", ONBOARDING, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(response.data["onboarding_complete"])
        self.assertEqual(response.data["persona"]["slug"], "cricketer")
        self.assertEqual(response.data["level"]["name"], "Gully Player")

        plan = self.client.get("/api/plans/today/").data
        self.assertEqual(plan["source"], "template")
        self.assertEqual(plan["date"], WEDNESDAY.isoformat())
        self.assertGreaterEqual(len(plan["tasks"]), 3)
        self.assertTrue(plan["can_regenerate"])
        first = plan["tasks"][0]
        self.assertEqual(first["time"], "06:30")

        done = self.client.post(f"/api/tasks/{first['id']}/complete/")
        self.assertEqual(done.status_code, 200, done.data)
        self.assertGreater(done.data["gained"], 0)
        self.assertEqual(done.data["new_badges"][0]["code"], "first_task")

        later_task = plan["tasks"][-1]
        early = self.client.post(f"/api/tasks/{later_task['id']}/complete/")
        self.assertEqual(early.status_code, 400)
        self.assertEqual(early.data["code"], "too_early")

        self.assertEqual(self.client.post("/api/plans/today/regenerate/").status_code, 400)

        league = self.client.get("/api/league/current/").data
        self.assertFalse(league["solo"])
        self.assertEqual(league["league"]["tier_name"], "Bronze")
        mine = [row for row in league["members"] if row["is_me"]][0]
        self.assertEqual(mine["weekly_points"], done.data["gained"])

        board = self.client.get("/api/leaderboard/persona/cricketer/").data
        self.assertEqual(board["members"][0]["username"], "rahul")

        stats = self.client.get("/api/stats/week/").data
        self.assertEqual(stats["days"][-1]["done"], 1)
        self.assertEqual(stats["pillars"]["discipline"], 1)

        badges = {b["code"]: b for b in self.client.get("/api/badges/").data}
        self.assertTrue(badges["first_task"]["earned"])
        self.assertFalse(badges["streak_7"]["earned"])

        undo = self.client.post(f"/api/tasks/{first['id']}/undo/")
        self.assertEqual(undo.status_code, 200)

        solo = self.client.patch("/api/me/", {"solo_mode": True}, format="json")
        self.assertTrue(solo.data["solo_mode"])
        self.assertTrue(self.client.get("/api/league/current/").data["solo"])
        self.assertFalse(LeagueMembership.objects.exists())

        self.assertEqual(self.client.delete("/api/me/").status_code, 204)
        self.assertEqual(self.client.get("/api/me/").status_code, 401)

    def test_regenerate_before_starting(self):
        token = self.register().data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        self.client.post("/api/onboarding/", dict(ONBOARDING, busy_start=None, busy_end=None), format="json")
        first = self.client.get("/api/plans/today/").data
        second = self.client.post("/api/plans/today/regenerate/")
        self.assertEqual(second.status_code, 200)
        self.assertNotEqual(first["tasks"][0]["id"], second.data["tasks"][0]["id"])

    def test_login_and_refresh(self):
        self.register()
        login = self.client.post("/api/auth/login/", {"username": "rahul", "password": "Champion@2026"}, format="json")
        self.assertEqual(login.status_code, 200)
        refresh = self.client.post("/api/auth/refresh/", {"refresh": login.data["refresh"]}, format="json")
        self.assertEqual(refresh.status_code, 200)
        self.assertIn("access", refresh.data)
