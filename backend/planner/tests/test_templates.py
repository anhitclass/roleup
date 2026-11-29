from datetime import time

from django.test import TestCase

from personas.models import Persona
from planner.services.guardrails import EXTRA_MINUTES, MAX_PLAN_POINTS
from planner.services.templates import generate_template_plan
from planner.services.timeutils import busy_applies, offset, overlaps_busy, span

from .factories import SUNDAY, WEDNESDAY, make_user

PROFILES = [
    {"busy_start": time(9, 0), "busy_end": time(16, 0), "wake_time": time(6, 30), "sleep_time": time(22, 30), "free_minutes": 120},
    {"busy_start": time(10, 0), "busy_end": time(19, 0), "wake_time": time(7, 30), "sleep_time": time(23, 30), "free_minutes": 60},
    {"busy_start": None, "busy_end": None, "wake_time": time(5, 30), "sleep_time": time(22, 0), "free_minutes": 180},
    {"busy_start": time(8, 0), "busy_end": time(14, 0), "wake_time": time(8, 0), "sleep_time": time(0, 30), "free_minutes": 30},
]


class TemplatePlanTests(TestCase):
    def assert_valid(self, tasks, profile, day):
        self.assertGreaterEqual(len(tasks), 3)
        self.assertLessEqual(len(tasks), 8)
        self.assertLessEqual(sum(t.duration_min for t in tasks), profile.free_minutes + EXTRA_MINUTES)
        self.assertLessEqual(sum(t.points for t in tasks), MAX_PLAN_POINTS)
        awake = span(profile.wake_time, profile.sleep_time)
        previous_end = -1
        for t in tasks:
            start = offset(t.time, profile.wake_time)
            self.assertLessEqual(start + t.duration_min, awake, t.title)
            self.assertGreaterEqual(start, previous_end, f"overlap: {t.title}")
            previous_end = start + t.duration_min
            if busy_applies(profile, day):
                self.assertFalse(overlaps_busy(t.time, t.duration_min, profile), t.title)

    def test_every_persona_and_profile_gets_a_valid_plan(self):
        user = make_user()
        profile = user.profile
        for persona in Persona.objects.all():
            for values in PROFILES:
                for intensity in ("easy", "normal", "pro"):
                    for day in (WEDNESDAY, SUNDAY):
                        for key, value in values.items():
                            setattr(profile, key, value)
                        profile.intensity = intensity
                        with self.subTest(persona=persona.slug, profile=values, intensity=intensity, day=day):
                            tasks, coach = generate_template_plan(profile, persona, day)
                            self.assert_valid(tasks, profile, day)
                            self.assertTrue(coach)

    def test_difficulty_adjustments(self):
        profile = make_user(intensity="normal", free_minutes=180).profile
        persona = profile.persona
        normal, _ = generate_template_plan(profile, persona, SUNDAY, "same")
        easier, coach = generate_template_plan(profile, persona, SUNDAY, "easier")
        harder, _ = generate_template_plan(profile, persona, SUNDAY, "harder")
        self.assertLess(len(easier), len(normal))
        self.assertIn("halka", coach)
        self.assertTrue(any(t.title.startswith("Level-up Challenge") for t in harder))

    def test_regeneration_variants_differ(self):
        profile = make_user().profile
        plans = {
            tuple(t.title for t in generate_template_plan(profile, profile.persona, SUNDAY, variant=v)[0])
            for v in range(4)
        }
        self.assertGreater(len(plans), 1)

    def test_short_sleep_gets_a_reminder(self):
        profile = make_user(wake_time=time(5, 0), sleep_time=time(23, 30)).profile
        _, coach = generate_template_plan(profile, profile.persona, SUNDAY)
        self.assertIn("jaldi sone", coach)
