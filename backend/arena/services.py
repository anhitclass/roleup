import secrets
from datetime import date, timedelta

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from accounts.models import Profile
from competition.badges import award
from core.i18n import month_label
from notifications.service import all_langs, notify
from planner.models import DailyPlan, Task
from social.services import share_achievement

from .models import ChallengeEntry, Duel, FocusSession, SeasonResult, Squad, SquadMember

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
DUEL_DAYS = 7
MAX_OPEN_DUELS = 3
DUEL_PENDING_HOURS = 48
SQUAD_MAX = 5
CHALLENGE_GRACE_DAYS = 9  # 21 din ka challenge 30 din ke andar
REFERRAL_DAYS = 3
MAX_FREEZES = 3


def new_code(model, field: str = "code", length: int = 6) -> str:
    while True:
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(length))
        if not model.objects.filter(**{field: code}).exists():
            return code


def week_bounds(day: date) -> tuple[date, date]:
    start = day - timedelta(days=day.weekday())
    return start, start + timedelta(days=6)


def month_bounds(day: date) -> tuple[date, date]:
    start = day.replace(day=1)
    next_month = (start + timedelta(days=32)).replace(day=1)
    return start, next_month - timedelta(days=1)


def season_key(day: date) -> str:
    return f"{day.year:04d}-{day.month:02d}"


def points_by_user(start: date, end: date, user_ids=None) -> dict[int, int]:
    """Tasks aur focus dono ke points, user ke hisaab se."""
    plans = DailyPlan.objects.filter(date__gte=start, date__lte=end)
    focus = FocusSession.objects.filter(date__gte=start, date__lte=end, status=FocusSession.Status.COMPLETED)
    if user_ids is not None:
        plans = plans.filter(user_id__in=user_ids)
        focus = focus.filter(user_id__in=user_ids)
    totals: dict[int, int] = {}
    for row in plans.values("user_id").annotate(total=Sum("points_earned")):
        totals[row["user_id"]] = row["total"] or 0
    for row in focus.values("user_id").annotate(total=Sum("points")):
        totals[row["user_id"]] = totals.get(row["user_id"], 0) + (row["total"] or 0)
    return totals


def points_between(user, start: date, end: date) -> int:
    return points_by_user(start, end, [user.id]).get(user.id, 0)


# ---------------- Duels ----------------


def duel_scores(duel: Duel, today: date) -> tuple[int, int]:
    if duel.status == Duel.Status.FINISHED:
        return duel.challenger_score, duel.opponent_score
    if duel.status != Duel.Status.ACTIVE:
        return 0, 0
    end = min(duel.end_date, today)
    return points_between(duel.challenger, duel.start_date, end), points_between(duel.opponent, duel.start_date, end)


def settle_duels(today: date) -> None:
    """Khatam hue duels ka result, aur 48 ghante se pending challenges expire."""
    expired = list(
        Duel.objects.filter(
            status=Duel.Status.PENDING, created_at__lt=timezone.now() - timedelta(hours=DUEL_PENDING_HOURS)
        ).select_related("challenger", "opponent")
    )
    if expired:
        Duel.objects.filter(id__in=[duel.id for duel in expired], status=Duel.Status.PENDING).update(status=Duel.Status.CANCELLED)
        for duel in expired:
            notify(duel.challenger, "duels", "duel_expired", {"name": duel.opponent.username}, url="/duels",
                   dedupe_key=f"duel-expired:{duel.id}")
    for duel_id in Duel.objects.filter(status=Duel.Status.ACTIVE, end_date__lt=today).values_list("id", flat=True):
        with transaction.atomic():
            duel = (
                Duel.objects.select_for_update(of=("self",))
                .select_related("challenger__profile", "opponent__profile")
                .get(pk=duel_id)
            )
            if duel.status != Duel.Status.ACTIVE:
                continue
            mine = points_between(duel.challenger, duel.start_date, duel.end_date)
            theirs = points_between(duel.opponent, duel.start_date, duel.end_date)
            duel.challenger_score, duel.opponent_score = mine, theirs
            duel.winner = duel.challenger if mine > theirs else duel.opponent if theirs > mine else None
            duel.status = Duel.Status.FINISHED
            duel.save()
            if duel.winner:
                award(duel.winner, "duel_winner", meta={"duel": duel.id})
                share_achievement(duel.winner, duel.winner.profile, {"type": "badge", "code": "duel_winner"})
            for player, other, own, rival in (
                (duel.challenger, duel.opponent, mine, theirs),
                (duel.opponent, duel.challenger, theirs, mine),
            ):
                key = "duel_draw" if duel.winner_id is None else "duel_won" if duel.winner_id == player.id else "duel_lost"
                notify(player, "duels", key, {"name": other.username, "mine": own, "theirs": rival}, url="/duels",
                       dedupe_key=f"duel-result:{duel.id}:{player.id}")


# ---------------- Seasons ----------------


def close_previous_season(today: date) -> None:
    """Pichhle mahine ke top 3 ko trophy (pehli request par, cron ki zaroorat nahi)."""
    previous_day = today.replace(day=1) - timedelta(days=1)
    key = season_key(previous_day)
    if SeasonResult.objects.filter(season=key).exists():
        return
    start, end = month_bounds(previous_day)
    ranked = sorted(((points, uid) for uid, points in points_by_user(start, end).items() if points > 0), reverse=True)[:3]
    codes = {1: "season_gold", 2: "season_silver", 3: "season_bronze"}
    for rank, (points, uid) in enumerate(ranked, start=1):
        result, created = SeasonResult.objects.get_or_create(
            season=key, user_id=uid, defaults={"rank": rank, "points": points}
        )
        if created:
            award(result.user, codes[rank], meta={"season": key})
            if rank == 1:
                share_achievement(result.user, result.user.profile, {"type": "season", "season": key})
            notify(result.user, "rewards", "season_trophy",
                   {"emoji": {1: "🥇", 2: "🥈", 3: "🥉"}[rank], "rank": rank,
                    "season": all_langs(lambda lang: month_label(key, lang))},
                   url="/season", dedupe_key=f"season:{key}:{uid}")


# ---------------- Squads ----------------


def squad_streak(user_ids: list[int], today: date) -> int:
    """Lagatar kitne din squad ke HAR member ne kam se kam ek task kiya."""
    if not user_ids:
        return 0
    rows = (
        Task.objects.filter(plan__user_id__in=user_ids, plan__date__gte=today - timedelta(days=90), status=Task.Status.DONE)
        .values_list("plan__user_id", "plan__date")
        .distinct()
    )
    active: dict[date, set[int]] = {}
    for user_id, day in rows:
        active.setdefault(day, set()).add(user_id)
    need = set(user_ids)
    day = today if need <= active.get(today, set()) else today - timedelta(days=1)
    streak = 0
    while need <= active.get(day, set()):
        streak += 1
        day -= timedelta(days=1)
    return streak


def squad_totals(week_start: date, week_end: date) -> list[tuple[Squad, int]]:
    members = list(SquadMember.objects.select_related("squad"))
    points = points_by_user(week_start, week_end, [m.user_id for m in members])
    totals: dict[int, list] = {}
    for member in members:
        entry = totals.setdefault(member.squad_id, [member.squad, 0])
        entry[1] += points.get(member.user_id, 0)
    return sorted(((squad, total) for squad, total in totals.values()), key=lambda item: (-item[1], item[0].id))


# ---------------- Challenges ----------------


def check_in(entry: ChallengeEntry, today: date) -> str:
    """Return: message code. Galat halat me ValueError(code)."""
    challenge = entry.challenge
    if entry.completed_on:
        raise ValueError("challenge_done")
    if today > entry.joined_on + timedelta(days=challenge.days + CHALLENGE_GRACE_DAYS):
        raise ValueError("challenge_expired")
    if entry.last_check_in == today:
        raise ValueError("challenge_checked")
    entry.check_in_count += 1
    entry.last_check_in = today
    if entry.check_in_count >= challenge.days:
        entry.completed_on = today
    entry.save()
    if entry.completed_on:
        award(entry.user, "challenge_finisher", meta={"challenge": challenge.slug})
        share_achievement(entry.user, entry.user.profile, {"type": "challenge", "slug": challenge.slug})
        texts = challenge.texts or {}
        title = all_langs(lambda lang: (texts.get(lang) or texts.get("hinglish") or {}).get("title", challenge.slug))
        notify(entry.user, "challenges", "challenge_done", {"title": title, "days": challenge.days},
               url=f"/challenge/{challenge.slug}", push=False, dedupe_key=f"challenge-done:{entry.id}")
        return "challenge_completed"
    return "challenge_checkin_ok"


# ---------------- Referral ----------------


def reward_referral(user, profile) -> bool:
    """Dost ne 3 alag din tasks kiye: dono ko ek streak freeze, laane wale ko badge."""
    if not profile.referred_by_id or profile.referral_rewarded:
        return False
    active_days = Task.objects.filter(plan__user=user, status=Task.Status.DONE).values("plan__date").distinct().count()
    if active_days < REFERRAL_DAYS:
        return False
    profile.referral_rewarded = True
    profile.streak_freezes = min(profile.streak_freezes + 1, MAX_FREEZES)
    profile.save(update_fields=["referral_rewarded", "streak_freezes", "updated_at"])
    referrer = Profile.objects.select_for_update().filter(user_id=profile.referred_by_id).first()
    if referrer:
        referrer.streak_freezes = min(referrer.streak_freezes + 1, MAX_FREEZES)
        referrer.save(update_fields=["streak_freezes", "updated_at"])
        award(referrer.user, "recruiter", meta={"friend": user.id})
        notify(referrer.user, "rewards", "referral_rewarded", {"name": user.username}, url="/invite",
               dedupe_key=f"ref-reward:{user.id}")
    notify(user, "rewards", "referral_bonus", url="/profile", push=False, dedupe_key=f"ref-bonus:{user.id}")
    return True


# ---------------- Monthly Wrapped ----------------


def wrapped_stats(user, start: date, end: date) -> dict:
    done = Task.objects.filter(plan__user=user, plan__date__gte=start, plan__date__lte=end, status=Task.Status.DONE)
    days = sorted(set(done.values_list("plan__date", flat=True)))
    best = run = 0
    previous = None
    for day in days:
        run = run + 1 if previous and (day - previous).days == 1 else 1
        best = max(best, run)
        previous = day
    pillars: dict[str, int] = {}
    for pillar in done.values_list("pillar", flat=True):
        pillars[pillar] = pillars.get(pillar, 0) + 1
    focus = FocusSession.objects.filter(
        user=user, date__gte=start, date__lte=end, status=FocusSession.Status.COMPLETED
    ).aggregate(total=Sum("focused_minutes"))["total"] or 0
    from competition.models import UserBadge

    return {
        "tasks_done": done.count(),
        "points": points_between(user, start, end),
        "active_days": len(days),
        "best_streak": best,
        "focus_minutes": focus,
        "top_pillar": max(pillars, key=pillars.get) if pillars else None,
        "badges": UserBadge.objects.filter(user=user, awarded_at__date__gte=start, awarded_at__date__lte=end).count(),
        "challenges_completed": ChallengeEntry.objects.filter(user=user, completed_on__gte=start, completed_on__lte=end).count(),
    }
