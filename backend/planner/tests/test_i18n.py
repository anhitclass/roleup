import io
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.models import User
from personas.models import Persona

from .factories import WEDNESDAY, ist
from .test_api import ONBOARDING

EN_MORNING = "Drink water and stretch for 5 minutes after waking"
HI_MORNING = "उठते ही पानी पिएँ और 5 मिनट स्ट्रेचिंग करें"


@override_settings(ANTHROPIC_API_KEY="")
class LanguageTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        clock = mock.patch("django.utils.timezone.now", return_value=ist(WEDNESDAY, 7, 0))
        clock.start()
        self.addCleanup(clock.stop)

    def signup(self, lang, username="rahul"):
        self.client.credentials(HTTP_X_APP_LANGUAGE=lang)
        tokens = self.client.post(
            "/api/auth/register/",
            {"username": username, "password": "Champion@2026", "age_confirmed": True},
            format="json",
        ).data
        self.client.credentials(HTTP_X_APP_LANGUAGE=lang, HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = self.client.post("/api/onboarding/", dict(ONBOARDING, language=lang), format="json")
        self.assertEqual(response.status_code, 200, response.data)
        return response.data

    def test_english_everywhere(self):
        self.client.credentials(HTTP_X_APP_LANGUAGE="en")
        bad = self.client.post(
            "/api/auth/register/", {"username": "x", "password": "Champion@2026", "age_confirmed": False}, format="json"
        )
        self.assertIn("18 or older", bad.data["age_confirmed"][0])

        profile = self.signup("en")
        self.assertEqual(profile["persona"]["name"], "Cricketer")
        self.assertEqual(profile["league_tier_name"], "Bronze")
        self.assertIn("Soldier", [p["name"] for p in self.client.get("/api/personas/").data])

        plan = self.client.get("/api/plans/today/").data
        self.assertEqual(plan["tasks"][0]["title"], EN_MORNING)
        self.assertEqual(plan["persona"]["coach_name"], "Coach Arjun")
        self.assertTrue(all(ord(ch) < 0x0900 for task in plan["tasks"] for ch in task["title"]))

        early = self.client.post(f"/api/tasks/{plan['tasks'][-1]['id']}/complete/")
        self.assertIn("You can tick it after", early.data["detail"])
        done = self.client.post(f"/api/tasks/{plan['tasks'][0]['id']}/complete/").data
        self.assertTrue(done["message"].startswith("+"))
        self.assertEqual(done["new_badges"][0]["name"], "First Step")
        self.assertEqual(self.client.get("/api/stats/week/").data["days"][-1]["label"], "Wed")

    def test_hindi_everywhere(self):
        profile = self.signup("hi")
        self.assertEqual(profile["persona"]["name"], "क्रिकेटर")
        self.assertEqual(profile["level"]["name"], "गली प्लेयर")
        self.assertEqual(profile["league_tier_name"], "ब्रॉन्ज़")
        plan = self.client.get("/api/plans/today/").data
        self.assertEqual(plan["tasks"][0]["title"], HI_MORNING)
        self.assertEqual(plan["persona"]["coach_name"], "कोच अर्जुन")
        league = self.client.get("/api/league/current/").data
        self.assertEqual(league["league"]["tier_name"], "ब्रॉन्ज़")
        self.assertEqual(league["members"][0]["level_name"], "गली प्लेयर")
        badges = {b["code"]: b["name"] for b in self.client.get("/api/badges/").data}
        self.assertEqual(badges["weekly_champion"], "वीकली चैंपियन")

    def test_signup_errors_are_translated(self):
        self.client.credentials(HTTP_X_APP_LANGUAGE="hi")
        short = self.client.post(
            "/api/auth/register/", {"username": "ravi", "password": "abc", "age_confirmed": True}, format="json"
        )
        self.assertIn("8 अक्षरों", short.data["password"][0])
        self.client.post(
            "/api/auth/register/", {"username": "ravi", "password": "Champion@2026", "age_confirmed": True}, format="json"
        )
        taken = self.client.post(
            "/api/auth/register/", {"username": "Ravi", "password": "Champion@2026", "age_confirmed": True}, format="json"
        )
        self.assertIn("यूज़रनेम", taken.data["username"][0])

    def test_language_change_rebuilds_untouched_plan_only(self):
        self.signup("hinglish")
        first = self.client.get("/api/plans/today/").data
        self.client.patch("/api/me/", {"language": "en"}, format="json")
        second = self.client.get("/api/plans/today/").data
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual(second["tasks"][0]["title"], EN_MORNING)

        self.client.post(f"/api/tasks/{second['tasks'][0]['id']}/complete/")
        self.client.patch("/api/me/", {"language": "hi"}, format="json")
        third = self.client.get("/api/plans/today/").data
        self.assertEqual(third["id"], second["id"])  # task ho chuka tha, isliye plan wahi raha

    def test_demo_users_join_my_league(self):
        self.signup("en")
        self.client.get("/api/league/current/")
        call_command("seed_demo_users", count=12, stdout=io.StringIO())
        league = self.client.get("/api/league/current/").data
        self.assertEqual(league["league"]["size"], 13)
        self.assertEqual(sum(row["is_me"] for row in league["members"]), 1)
        call_command("seed_demo_users", delete=True, stdout=io.StringIO())
        self.assertFalse(User.objects.filter(username__startswith="demo_").exists())


class TranslationDataTests(TestCase):
    def test_every_persona_is_fully_translated(self):
        for persona in Persona.objects.all():
            keys = {task["key"] for task in persona.task_library}
            self.assertEqual(len(keys), len(persona.task_library))
            for lang in ("en", "hi"):
                data = persona.translations[lang]
                with self.subTest(persona=persona.slug, lang=lang):
                    for field in ("name", "tagline", "description", "coach_name"):
                        self.assertTrue(data[field])
                    self.assertEqual(len(data["coach_lines"]), len(persona.coach_lines))
                    self.assertEqual(len(data["level_names"]), 5)
                    self.assertEqual(set(data["tasks"]), keys)
