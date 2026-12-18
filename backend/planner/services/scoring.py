"""
Points, streak aur anti-cheat (Layer 1) ke rules. Saara hisaab server par hota hai.
"""
from datetime import date, datetime, timedelta

from django.db import transaction
from django.utils import timezone

from accounts.models import Profile
from competition import badges
from competition.services import add_points
from core.i18n import DEFAULT_LANG, persona_level_names, tr
from social.services import SHAREABLE_BADGES, share_achievement

from ..models import Task
from .levels import level_index, level_info
from .timeutils import task_datetime, user_today

DAILY_CAP = 150
PERFECT_DAY_RATIO = 0.8
PERFECT_DAY_BONUS = 20
STREAK_BONUS_PER_DAY = 0.01
STREAK_BONUS_MAX = 0.25
OPENS_BEFORE_MIN = 120   # task apne time se 2 ghante pehle tak tick ho sakta hai
LATE_AFTER_MIN = 180     # 3 ghante baad tick karne par aadhe points
RAPID_WINDOW_SECONDS = 120
RAPID_MAX = 3            # 2 minute me 3 se zyada tick nahi


class ScoringError(Exception):
    """code se message user ki bhasha me banta hai (core/i18n.py)."""

    def __init__(self, code: str, **params):
        super().__init__(code)
        self.code = code
        self.params = params


def task_window(plan_date: date, task: Task, profile) -> tuple[datetime, datetime]:
    scheduled = task_datetime(plan_date, task.time, profile)
    return (
        scheduled - timedelta(minutes=OPENS_BEFORE_MIN),
        scheduled + timedelta(minutes=LATE_AFTER_MIN),
    )


def update_streak(profile: Profile, day: date) -> None:
    last = profile.last_active_date
    if last is not None and day <= last:
        profile.current_streak = max(profile.current_streak, 1)
        return
    if last is None:
        profile.current_streak = 1
    else:
        gap = (day - last).days
        if gap == 1:
            profile.current_streak += 1
        elif gap == 2 and profile.streak_freezes > 0:
            profile.streak_freezes -= 1  # ek missed din freeze se bach gaya
            profile.current_streak += 1
        else:
            profile.current_streak = 1
    profile.longest_streak = max(profile.longest_streak, profile.current_streak)
    profile.last_active_date = day


def _locked(user, task_id: int):
    # of=("self",): Postgres nullable JOIN (persona) wali row lock nahi kar sakta, sirf profile lock karo
    profile = Profile.objects.select_for_update(of=("self",)).select_related("persona").get(user=user)
    try:
        task = Task.objects.select_for_update().select_related("plan").get(pk=task_id, plan__user=user)
    except Task.DoesNotExist:
        raise ScoringError("task_not_found")
    return profile, task


def _feedback(lang: str, awarded: int, bonus: int, late: bool, capped: bool, streak: int) -> str:
    parts = [tr("fb_points", lang, n=awarded + bonus)]
    if bonus:
        parts.append(tr("fb_bonus", lang, n=bonus))
    if late:
        parts.append(tr("fb_late", lang))
    if capped:
        parts.append(tr("fb_capped", lang, cap=DAILY_CAP))
    if streak > 1:
        parts.append(tr("fb_streak", lang, n=streak))
    return " ".join(parts)


@transaction.atomic
def complete_task(user, task_id: int, now: datetime | None = None, lang: str = DEFAULT_LANG) -> dict:
    now = timezone.localtime(now) if now else timezone.localtime()
    profile, task = _locked(user, task_id)
    plan = task.plan

    if plan.date != user_today(profile, now):
        raise ScoringError("not_today")
    if task.status == Task.Status.DONE:
        raise ScoringError("already_done")

    opens_at, late_after = task_window(plan.date, task, profile)
    if now < opens_at:
        raise ScoringError("too_early", time=f"{task.time:%H:%M}", opens=f"{timezone.localtime(opens_at):%H:%M}")
    recent = Task.objects.filter(
        plan__user=user,
        status=Task.Status.DONE,
        completed_at__gte=now - timedelta(seconds=RAPID_WINDOW_SECONDS),
    ).count()
    if recent >= RAPID_MAX:
        raise ScoringError("too_fast")

    late = now > late_after
    base = (task.points + 1) // 2 if late else task.points
    previous_active = profile.last_active_date
    update_streak(profile, plan.date)
    # 3+ din gayab rehne ke baad pehla task: comeback
    comeback = bool(previous_active and (plan.date - previous_active).days >= 4)
    multiplier = 1 + min(STREAK_BONUS_MAX, STREAK_BONUS_PER_DAY * profile.current_streak)
    earned = round(base * multiplier)
    awarded = min(earned, max(0, DAILY_CAP - plan.points_earned))

    task.status = Task.Status.DONE
    task.completed_at = now
    task.awarded_points = awarded
    task.was_late = late
    task.save(update_fields=["status", "completed_at", "awarded_points", "was_late"])

    plan.points_earned += awarded
    statuses = list(plan.tasks.values_list("status", flat=True))
    done = sum(1 for status in statuses if status == Task.Status.DONE)
    bonus = 0
    if not plan.perfect_bonus_awarded and statuses and done / len(statuses) >= PERFECT_DAY_RATIO:
        bonus = min(PERFECT_DAY_BONUS, max(0, DAILY_CAP - plan.points_earned))
        plan.perfect_bonus_awarded = True
        plan.bonus_points = bonus
        plan.points_earned += bonus
    plan.save(update_fields=["points_earned", "perfect_bonus_awarded", "bonus_points"])

    gained = awarded + bonus
    old_level = level_index(profile.total_xp)
    profile.total_xp += gained
    profile.save(
        update_fields=["total_xp", "current_streak", "longest_streak", "last_active_date", "streak_freezes", "updated_at"]
    )
    add_points(user, plan.date, gained)
    new_badges = badges.check_after_completion(user, profile, plan, lang)
    for badge in new_badges:
        if badge["code"] in SHAREABLE_BADGES:
            share_achievement(user, profile, {"type": "badge", "code": badge["code"]})
    if level_index(profile.total_xp) > old_level:
        share_achievement(user, profile, {"type": "level", "number": level_index(profile.total_xp) + 1})
    if comeback:
        badge = badges.award(user, "comeback", lang=lang)
        if badge:
            new_badges.append(badge)
    from arena.services import reward_referral

    reward_referral(user, profile)
    _inbox_rewards(user, profile, new_badges, old_level, plan.date)
    names = persona_level_names(profile.persona, lang)

    return {
        "task_id": task.id,
        "awarded": awarded,
        "bonus": bonus,
        "gained": gained,
        "late": late,
        "capped": earned > awarded,
        "streak": profile.current_streak,
        "plan_points": plan.points_earned,
        "done_count": done,
        "task_count": len(statuses),
        "total_xp": profile.total_xp,
        "level": level_info(profile.total_xp, names),
        "level_up": level_index(profile.total_xp) > old_level,
        "new_badges": new_badges,
        "comeback": comeback,
        "message": _feedback(lang, awarded, bonus, late, earned > awarded, profile.current_streak),
    }


def _inbox_rewards(user, profile, new_badges: list[dict], old_level: int, day: date) -> None:
    """Naye badge aur level-up Notifications inbox me (push nahi: user isi waqt app me hai)."""
    from core.i18n import badge_text
    from notifications.service import all_langs, notify

    for badge in new_badges:
        code = badge["code"]
        repeat = f":{day.isoformat()}" if badges.BADGES[code].get("repeatable") else ""
        notify(user, "rewards", "badge_earned",
               {"emoji": badge["emoji"], "badge": all_langs(lambda lang: badge_text(code, lang)[0])},
               url="/profile", push=False, dedupe_key=f"badge:{user.id}:{code}{repeat}")
    new_level = level_index(profile.total_xp)
    if new_level > old_level:
        notify(user, "rewards", "level_up",
               {"level": all_langs(lambda lang: level_info(profile.total_xp, persona_level_names(profile.persona, lang))["name"])},
               url="/profile", push=False, dedupe_key=f"level:{user.id}:{new_level}")


@transaction.atomic
def undo_task(user, task_id: int, now: datetime | None = None, lang: str = DEFAULT_LANG) -> dict:
    now = timezone.localtime(now) if now else timezone.localtime()
    profile, task = _locked(user, task_id)
    plan = task.plan

    if plan.date != user_today(profile, now):
        raise ScoringError("undo_not_today")
    if task.status != Task.Status.DONE:
        raise ScoringError("not_done")

    removed = task.awarded_points
    task.status = Task.Status.PENDING
    task.completed_at = None
    task.awarded_points = 0
    task.was_late = False
    task.save(update_fields=["status", "completed_at", "awarded_points", "was_late"])

    plan.points_earned = max(0, plan.points_earned - removed)
    statuses = list(plan.tasks.values_list("status", flat=True))
    done = sum(1 for status in statuses if status == Task.Status.DONE)
    if plan.perfect_bonus_awarded and (not statuses or done / len(statuses) < PERFECT_DAY_RATIO):
        removed += plan.bonus_points
        plan.points_earned = max(0, plan.points_earned - plan.bonus_points)
        plan.perfect_bonus_awarded = False
        plan.bonus_points = 0
    plan.save(update_fields=["points_earned", "perfect_bonus_awarded", "bonus_points"])

    profile.total_xp = max(0, profile.total_xp - removed)
    profile.save(update_fields=["total_xp", "updated_at"])
    add_points(user, plan.date, -removed)
    names = persona_level_names(profile.persona, lang)
    return {
        "task_id": task.id,
        "removed": removed,
        "plan_points": plan.points_earned,
        "done_count": done,
        "task_count": len(statuses),
        "total_xp": profile.total_xp,
        "level": level_info(profile.total_xp, names),
        "message": tr("undo_done", lang, n=removed),
    }
