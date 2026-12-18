from django.test import TestCase
from rest_framework.test import APIClient

from journeys.roadmaps import ROADMAPS
from personas.models import Persona
from planner.services.guardrails import PILLARS, PROOFS, is_unsafe

GOVT_SLUGS = {"ias-officer", "bank-po", "ssc-officer", "railway-officer", "police-officer", "govt-teacher"}


class GovtPersonaTests(TestCase):
    def test_govt_section_is_seeded_and_translated(self):
        govt = Persona.objects.filter(category=Persona.Category.GOVT)
        self.assertEqual(set(govt.values_list("slug", flat=True)), GOVT_SLUGS)
        self.assertEqual(Persona.objects.filter(category=Persona.Category.GENERAL).count(), 6)
        for persona in govt:
            with self.subTest(persona=persona.slug):
                self.assertEqual(len(persona.task_library), 9)
                self.assertAlmostEqual(sum(persona.pillar_focus.values()), 1.0)
                self.assertIn(persona.slug, ROADMAPS)
                for task in persona.task_library:
                    self.assertIn(task["pillar"], PILLARS)
                    self.assertIn(task["proof"], PROOFS)
                    self.assertLessEqual(task["points"], 30)
                    self.assertFalse(is_unsafe(f"{task['title']} {task['why']}"), task["key"])
                for lang in ("en", "hi"):
                    for title, why in persona.translations[lang]["tasks"].values():
                        self.assertFalse(is_unsafe(f"{title} {why}"))

    def test_api_returns_category_in_each_language(self):
        client = APIClient()
        client.credentials(HTTP_X_APP_LANGUAGE="hi")
        rows = {row["slug"]: row for row in client.get("/api/personas/").data}
        self.assertEqual(rows["ias-officer"]["category"], "govt")
        self.assertEqual(rows["ias-officer"]["name"], "आईएएस अफ़सर")
        self.assertEqual(rows["cricketer"]["category"], "general")
