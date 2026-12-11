import logging
from datetime import date, timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from ..models import DailyPlan, Task
from .guardrails import PlanRejected
from .templates import generate_template_plan, minimal_plan

logger = logging.getLogger(__name__)

MAX_REGENERATIONS = 2


class RegenerateNotAllowed(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def daily_history(user, day: date, days: int = 7) -> list[dict]:
    """Pichhle dino ka completion, naya pehle. Jis din plan khola hi nahi, wo 0%."""
    joined = timezone.localtime(user.profile.created_at).date()
    plans = {
        plan.date: plan
        for plan in DailyPlan.objects.filter(
            user=user, date__lt=day, date__gte=day - timedelta(days=days)
        ).prefetch_related("tasks")
    }
    history = []
    for back in range(1, days + 1):
        current = day - timedelta(days=back)
        if current < joined:
            break
        plan = plans.get(current)
        tasks = list(plan.tasks.all()) if plan else []
        done = sum(1 for task in tasks if task.status == Task.Status.DONE)
        history.append(
            {"date": current, "done": done, "total": len(tasks), "ratio": done / len(tasks) if tasks else 0.0}
        )
    return history


def difficulty_adjustment(history: list[dict]) -> str:
    # 3 din se kuch nahi kiya, par pehle active tha: halka "comeback" plan
    if len(history) >= 4 and all(item["done"] == 0 for item in history[:3]) and any(item["done"] > 0 for item in history[3:]):
        return "comeback"
    if len(history) >= 3 and all(item["ratio"] < 0.5 for item in history[:3]):
        return "easier"
    if len(history) >= 5 and all(item["ratio"] >= 0.9 for item in history[:5]):
        return "harder"
    return "same"


def _generate(user, day: date, variant: int = 0):
    profile = user.profile
    persona = profile.persona
    history = daily_history(user, day)
    adjust = difficulty_adjustment(history)

    if settings.ANTHROPIC_API_KEY and persona is not None:
        try:
            from .ai_client import generate_with_ai

            tasks, coach = generate_with_ai(profile, persona, day, history, adjust)
            return tasks, coach, DailyPlan.Source.AI
        except Exception:  # network, quota, invalid plan: template se kaam chalao
            logger.exception("AI plan fail hua, template use ho raha hai")

    try:
        tasks, coach = generate_template_plan(profile, persona, day, adjust, variant)
    except PlanRejected:
        tasks, coach = minimal_plan(profile, day)
    return tasks, coach, DailyPlan.Source.TEMPLATE


def _save_tasks(plan: DailyPlan, tasks) -> None:
    Task.objects.bulk_create(
        [
            Task(
                plan=plan,
                order=index,
                time=task.time,
                title=task.title,
                why=task.why,
                pillar=task.pillar,
                duration_min=task.duration_min,
                points=task.points,
                proof=task.proof,
            )
            for index, task in enumerate(tasks)
        ]
    )


def get_or_create_plan(user, day: date) -> DailyPlan:
    plan = DailyPlan.objects.filter(user=user, date=day).first()
    if plan:
        return plan
    tasks, coach, source = _generate(user, day)
    try:
        with transaction.atomic():
            plan = DailyPlan.objects.create(
                user=user, date=day, persona=user.profile.persona, source=source, coach_message=coach
            )
            _save_tasks(plan, tasks)
    except IntegrityError:  # do request ek saath aayi
        plan = DailyPlan.objects.get(user=user, date=day)
    return plan


def regenerate_plan(user, day: date) -> DailyPlan:
    plan = DailyPlan.objects.filter(user=user, date=day).first()
    if plan is None:
        return get_or_create_plan(user, day)
    if plan.tasks.filter(status=Task.Status.DONE).exists():
        raise RegenerateNotAllowed("regen_started")
    if plan.regenerations >= MAX_REGENERATIONS:
        raise RegenerateNotAllowed("regen_limit")

    tasks, coach, source = _generate(user, day, variant=plan.regenerations + 1)
    with transaction.atomic():
        plan = DailyPlan.objects.select_for_update().get(pk=plan.pk)
        if plan.tasks.filter(status=Task.Status.DONE).exists():
            raise RegenerateNotAllowed("regen_started")
        if plan.regenerations >= MAX_REGENERATIONS:
            raise RegenerateNotAllowed("regen_limit")
        plan.tasks.all().delete()
        plan.source = source
        plan.coach_message = coach
        plan.persona = user.profile.persona
        plan.regenerations += 1
        plan.save(update_fields=["source", "coach_message", "persona", "regenerations"])
        _save_tasks(plan, tasks)
    return plan


def discard_untouched_plan(user, day: date) -> None:
    """Bhasha ya role model badla aur aaj ka koi task tick nahi hua: purana plan hatao, naya banega."""
    DailyPlan.objects.filter(user=user, date=day).exclude(tasks__status=Task.Status.DONE).delete()
