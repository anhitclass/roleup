from datetime import date, datetime, time

from django.utils import timezone

from accounts.models import User
from personas.models import Persona
from planner.models import DailyPlan, Task

WEDNESDAY = date(2026, 12, 2)
SUNDAY = date(2026, 12, 6)


def ist(day: date, hour: int, minute: int = 0, second: int = 0) -> datetime:
    return timezone.make_aware(datetime.combine(day, time(hour, minute, second)))


def make_user(username="rahul", persona_slug="cricketer", **profile_fields) -> User:
    user = User.objects.create_user(username=username, password="test-pass-12345", age_confirmed=True)
    profile = user.profile
    values = {
        "persona": Persona.objects.get(slug=persona_slug),
        "occupation": "student",
        "busy_start": time(9, 0),
        "busy_end": time(16, 0),
        "wake_time": time(6, 30),
        "sleep_time": time(22, 30),
        "free_minutes": 120,
        "fitness_level": "beginner",
        "goal": "fitness",
        "intensity": "normal",
        "onboarding_complete": True,
    }
    values.update(profile_fields)
    for key, value in values.items():
        setattr(profile, key, value)
    profile.save()
    return user


def make_plan(user, day: date, specs) -> DailyPlan:
    """specs: [(\"HH:MM\", points), ...]"""
    plan = DailyPlan.objects.create(user=user, date=day, persona=user.profile.persona)
    for index, (clock, points) in enumerate(specs):
        hours, minutes = map(int, clock.split(":"))
        Task.objects.create(
            plan=plan,
            order=index,
            time=time(hours, minutes),
            title=f"Task {index + 1}",
            pillar="body",
            duration_min=10,
            points=points,
        )
    return plan
