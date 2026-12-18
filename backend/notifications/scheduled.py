"""
Time ke hisaab se jaane wale reminders. `notifications_tick` (cron, har 5 minute) inhe chalata hai.

Har user ke apne time se:
- Subah (uthne ke 10 se 70 minute baad): aaj ka plan, wapsi ki yaad, mission countdown, journey ka naya padaav,
  duel ka aakhri din.
- Task ke time par: "ab is task ka time hai".
- Shaam (sone se 2 ghante se 1 ghanta pehle): streak khatre me / Perfect Day ke kareeb, challenge check-in,
  Ravivaar ko league ka aakhri din.
Har reminder ek `dedupe_key` ke saath banta hai, isliye cron kitni bhi baar chale, ek hi baar jaata hai.
"""
import logging
from datetime import datetime, time, timedelta

from django.db.models import Q
from django.utils import timezone

from accounts.models import Profile
from core.i18n import persona_text
from planner.models import DailyPlan, Task
from planner.services.timeutils import task_datetime, user_today

from .service import all_langs, notify

logger = logging.getLogger(__name__)

MORNING_FROM, MORNING_TO = 10, 70  # uthne ke baad minutes
EVENING_FROM, EVENING_TO = 60, 120  # sone se pehle minutes
TASK_BEFORE, TASK_AFTER = 5, 10  # task ke time se itne minute pehle/baad tak reminder
MISSION_MILESTONES = (30, 7, 3, 1, 0)
JOURNEY_STAGE_DAYS = (16, 31, 61)
COMEBACK_DAYS = (3, 7, 14)


def _minus(now: datetime, minutes: int) -> time:
    return (now - timedelta(minutes=minutes)).time().replace(second=0, microsecond=0)


def _plus(now: datetime, minutes: int) -> time:
    return (now + timedelta(minutes=minutes)).time().replace(second=0, microsecond=0)


def time_window(field: str, start: time, end: time) -> Q:
    """field >= start aur < end, raat 12 ke paar wala window bhi."""
    if start <= end:
        return Q(**{f"{field}__gte": start, f"{field}__lt": end})
    return Q(**{f"{field}__gte": start}) | Q(**{f"{field}__lt": end})


def _eligible_profiles():
    return (
        Profile.objects.filter(onboarding_complete=True, user__is_active=True, user__push_devices__is_active=True)
        .select_related("user", "persona")
        .distinct()
    )


def _clock(value: time) -> str:
    hour = value.hour % 12 or 12
    return f"{hour}:{value.minute:02d} {'AM' if value.hour < 12 else 'PM'}"


def run_scheduled(now=None) -> int:
    now = timezone.localtime(now) if now else timezone.localtime()
    sent = 0
    for runner in (_morning, _evening, _task_reminders):
        try:
            sent += runner(now)
        except Exception:  # ek reminder ki galti baaki ko na roke
            logger.exception("Scheduled reminder %s fail hua", runner.__name__)
    return sent


# ---------------- Subah ----------------


def _morning(now: datetime) -> int:
    from arena.models import Duel, Mission
    from arena.services import duel_scores
    from journeys.services import active_journey, stage_for

    count = 0
    window = time_window("wake_time", _minus(now, MORNING_TO), _minus(now, MORNING_FROM))
    for profile in _eligible_profiles().filter(window):
        user = profile.user
        today = user_today(profile, now)

        # Wapsi ki yaad: 3, 7 ya 14 din se kuch nahi kiya
        if profile.last_active_date:
            away = (today - profile.last_active_date).days
            if away in COMEBACK_DAYS:
                count += bool(notify(user, "daily", "comeback", {"n": away}, url="/today", inbox=False,
                                     dedupe_key=f"comeback:{user.id}:{profile.last_active_date}:{away}", now=now))

        # Aaj ka plan
        plan = DailyPlan.objects.filter(user=user, date=today).prefetch_related("tasks").first()
        first = None
        if plan:
            first = next((t for t in sorted(plan.tasks.all(), key=lambda t: t.order) if t.status == Task.Status.PENDING), None)
        if first and profile.persona:
            coach = all_langs(lambda lang: persona_text(profile.persona, lang)["coach_name"])
            count += bool(notify(user, "daily", "morning_plan", {"coach": coach, "time": _clock(first.time), "task": first.title},
                                 url="/today", inbox=False, dedupe_key=f"morning:{user.id}:{today}", now=now))
        elif not plan:
            count += bool(notify(user, "daily", "morning_open", url="/today", inbox=False,
                                 dedupe_key=f"morning:{user.id}:{today}", now=now))

        # Mission countdown
        mission = Mission.objects.filter(user=user).first()
        if mission:
            left = (mission.target_date - today).days
            if left in MISSION_MILESTONES:
                key = "mission_today" if left == 0 else "mission_countdown"
                count += bool(notify(user, "goals", key, {"title": mission.title, "n": left}, url="/mission",
                                     dedupe_key=f"mission:{mission.id}:{mission.target_date}:{left}", now=now))

        # 90 din ki journey ka naya padaav
        journey = active_journey(user.id)
        if journey and journey.persona_id == profile.persona_id:
            day = (today - journey.started_on).days + 1
            stage = stage_for(journey, today)
            if day in JOURNEY_STAGE_DAYS and stage:
                count += bool(notify(user, "goals", "journey_stage", {"stage": stage["title"]}, url="/journey",
                                     dedupe_key=f"journey:{journey.id}:{day}", now=now))

        # Duel ka aakhri din
        for duel in Duel.objects.filter(Q(challenger=user) | Q(opponent=user), status=Duel.Status.ACTIVE, end_date=today).select_related("challenger", "opponent"):
            challenger_score, opponent_score = duel_scores(duel, today)
            mine, theirs = (challenger_score, opponent_score) if duel.challenger_id == user.id else (opponent_score, challenger_score)
            other = duel.opponent if duel.challenger_id == user.id else duel.challenger
            count += bool(notify(user, "duels", "duel_last_day", {"name": other.username, "mine": mine, "theirs": theirs},
                                 url="/duels", inbox=False, dedupe_key=f"duel-last:{duel.id}:{user.id}", now=now))
    return count


# ---------------- Shaam ----------------


def _evening(now: datetime) -> int:
    from arena.models import ChallengeEntry
    from arena.services import CHALLENGE_GRACE_DAYS
    from competition.models import LeagueMembership
    from competition.services import week_start_for

    count = 0
    window = time_window("sleep_time", _plus(now, EVENING_FROM), _plus(now, EVENING_TO))
    for profile in _eligible_profiles().filter(window):
        user = profile.user
        today = user_today(profile, now)
        streak = profile.effective_streak(today)
        plan = DailyPlan.objects.filter(user=user, date=today).prefetch_related("tasks").first()
        tasks = list(plan.tasks.all()) if plan else []
        done = sum(1 for task in tasks if task.status == Task.Status.DONE)
        dedupe = f"evening:{user.id}:{today}"
        if done == 0 and streak >= 1:
            count += bool(notify(user, "streak", "streak_risk", {"n": streak}, url="/today", inbox=False, dedupe_key=dedupe, now=now))
        elif done == 0:
            count += bool(notify(user, "daily", "evening_start", url="/today", inbox=False, dedupe_key=dedupe, now=now))
        elif tasks and done / len(tasks) < 0.8:
            needed = max(1, _perfect_day_needed(len(tasks)) - done)
            count += bool(notify(user, "daily", "evening_perfect", {"k": needed}, url="/today", inbox=False, dedupe_key=dedupe, now=now))

        # 21 din ke challenge ka check-in
        entries = ChallengeEntry.objects.filter(user=user, completed_on__isnull=True).exclude(last_check_in=today).select_related("challenge")
        for entry in entries:
            if today > entry.joined_on + timedelta(days=entry.challenge.days + CHALLENGE_GRACE_DAYS):
                continue
            texts = entry.challenge.texts or {}
            title = {lang: (texts.get(lang) or texts.get("hinglish") or {}).get("title", entry.challenge.slug) for lang in ("hinglish", "hi", "en")}
            count += bool(notify(user, "challenges", "challenge_reminder",
                                 {"title": title, "n": entry.check_in_count, "days": entry.challenge.days},
                                 url=f"/challenge/{entry.challenge.slug}", inbox=False,
                                 dedupe_key=f"challenge:{entry.id}:{today}", now=now))

        # Ravivaar: league ka aakhri din
        if today.weekday() == 6 and not profile.solo_mode:
            week = week_start_for(today)
            membership = LeagueMembership.objects.filter(user=user, week_start=week, league__is_closed=False).first()
            if membership:
                rank = LeagueMembership.objects.filter(league_id=membership.league_id).filter(
                    Q(weekly_points__gt=membership.weekly_points)
                    | Q(weekly_points=membership.weekly_points, joined_at__lt=membership.joined_at)
                ).count() + 1
                count += bool(notify(user, "league", "league_last_day", {"rank": rank}, url="/league", inbox=False,
                                     dedupe_key=f"league-last:{user.id}:{week}", now=now))
    return count


def _perfect_day_needed(total: int) -> int:
    """Perfect Day (80%) ke liye kitne tasks chahiye."""
    needed = 0
    while total and needed / total < 0.8:
        needed += 1
    return needed


# ---------------- Task ke time par ----------------


def _task_reminders(now: datetime) -> int:
    count = 0
    start, end = now - timedelta(minutes=TASK_AFTER), now + timedelta(minutes=TASK_BEFORE)
    calendar_today = now.date()
    tasks = (
        Task.objects.filter(status=Task.Status.PENDING, plan__date__in=[calendar_today, calendar_today - timedelta(days=1)])
        .filter(time_window("time", start.time().replace(second=0, microsecond=0), end.time().replace(second=0, microsecond=0)))
        .filter(plan__user__is_active=True, plan__user__push_devices__is_active=True)
        .select_related("plan__user__profile")
        .distinct()
        .order_by("plan__user_id", "time")
    )
    due: dict[int, list[Task]] = {}
    for task in tasks:
        profile = task.plan.user.profile
        if task.plan.date != user_today(profile, now):
            continue
        if not start <= task_datetime(task.plan.date, task.time, profile) <= end:
            continue
        due.setdefault(task.plan.user_id, []).append(task)
    for user_tasks in due.values():
        fresh = [task for task in user_tasks if not _already(f"task:{task.id}")]
        if not fresh:
            continue
        user = fresh[0].plan.user
        first = fresh[0]
        if len(fresh) == 1:
            notification = notify(user, "tasks", "task_due", {"time": _clock(first.time), "task": first.title}, url="/today",
                                  inbox=False, dedupe_key=f"task:{first.id}", now=now)
        else:
            notification = notify(user, "tasks", "tasks_due", {"n": len(fresh), "task": first.title}, url="/today",
                                  inbox=False, dedupe_key=f"task:{first.id}", now=now)
            # Baaki tasks ke liye bhi "ho gaya" mark karo, taaki agle tick me alag se na jayein
            for task in fresh[1:]:
                _mark(user, f"task:{task.id}")
        count += bool(notification)
    return count


def _already(key: str) -> bool:
    from .models import Notification

    return Notification.objects.filter(dedupe_key=key).exists()


def _mark(user, key: str) -> None:
    from django.db import IntegrityError

    from .models import Notification

    try:
        Notification.objects.create(user=user, category="tasks", kind="task_due_grouped", title="", in_inbox=False,
                                    dedupe_key=key, push_state=Notification.Push.SKIPPED, push_error="grouped")
    except IntegrityError:
        pass
