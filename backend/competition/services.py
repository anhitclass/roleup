import logging
from datetime import date, timedelta

from django.db import transaction
from django.db.models import Count, F
from django.db.models.functions import Greatest
from django.utils import timezone

from accounts.models import Profile

from social.services import share_achievement

from .badges import award
from .models import LEAGUE_SIZE, MAX_TIER, MOVE_COUNT_MAX, League, LeagueMembership

logger = logging.getLogger(__name__)


def week_start_for(day: date) -> date:
    return day - timedelta(days=day.weekday())


def move_count(member_count: int) -> int:
    """Kitne log promote/demote honge. 30 ke group me 5, chhote group me kam."""
    return min(MOVE_COUNT_MAX, member_count // 6)


def ensure_membership(user, day: date | None = None) -> LeagueMembership | None:
    """User ko is hafte ki league me daalta hai (agar pehle se nahi hai). Solo Mode me None."""
    day = day or timezone.localdate()
    profile = Profile.objects.get(user=user)
    if profile.solo_mode or not profile.onboarding_complete:
        return None
    week = week_start_for(day)
    existing = LeagueMembership.objects.select_related("league").filter(user=user, week_start=week).first()
    if existing:
        return existing

    track = profile.league_track()
    league = (
        League.objects.filter(tier=profile.league_tier, track=track, week_start=week, is_closed=False)
        .annotate(member_count=Count("memberships"))
        .filter(member_count__lt=LEAGUE_SIZE)
        .order_by("created_at")
        .first()
    )
    if league is None:
        league = League.objects.create(tier=profile.league_tier, track=track, week_start=week)
    membership, _ = LeagueMembership.objects.get_or_create(
        user=user, week_start=week, defaults={"league": league}
    )
    return membership


def leave_current_league(user, day: date | None = None) -> None:
    day = day or timezone.localdate()
    LeagueMembership.objects.filter(user=user, week_start=week_start_for(day), league__is_closed=False).delete()


def add_points(user, day: date, delta: int) -> None:
    if delta == 0:
        return
    membership = ensure_membership(user, day)
    if membership is None or membership.league.is_closed:
        return
    LeagueMembership.objects.filter(pk=membership.pk).update(
        weekly_points=Greatest(F("weekly_points") + delta, 0)
    )


def close_league(league_id: int) -> bool:
    """Hafta khatam: rank final, promotion/demotion, Weekly Champion badge."""
    with transaction.atomic():
        league = League.objects.select_for_update().get(pk=league_id)
        if league.is_closed:
            return False
        members = list(
            league.memberships.select_related("user__profile").order_by("-weekly_points", "joined_at")
        )
        total = len(members)
        moves = move_count(total)
        for rank, member in enumerate(members, start=1):
            profile = member.user.profile
            result = LeagueMembership.Result.STAYED
            if rank <= moves and member.weekly_points > 0 and league.tier < MAX_TIER:
                result = LeagueMembership.Result.PROMOTED
                profile.league_tier = league.tier + 1
            elif rank > total - moves and league.tier > 0:
                result = LeagueMembership.Result.DEMOTED
                profile.league_tier = league.tier - 1
            member.final_rank = rank
            member.result = result
            member.save(update_fields=["final_rank", "result"])
            profile.save(update_fields=["league_tier"])
            if rank == 1 and member.weekly_points > 0:
                award(member.user, "weekly_champion", meta={"week_start": league.week_start.isoformat(), "tier": league.tier})
                share_achievement(member.user, profile, {"type": "badge", "code": "weekly_champion"})
        league.is_closed = True
        league.save(update_fields=["is_closed"])
    return True


RESULT_DELAY = timedelta(hours=6)


def close_pending_weeks(now=None) -> int:
    """
    Pichhle hafton ki khuli leagues band karta hai. Cron ke bina bhi chal jaata hai (lazy).
    Result Monday subah 6 baje ke baad aata hai, taaki Sunday raat der tak jaagne wale
    users ke points bhi gin liye jayein.
    """
    now = timezone.localtime(now) if now else timezone.localtime()
    current_week = week_start_for((now - RESULT_DELAY).date())
    pending = list(
        League.objects.filter(is_closed=False, week_start__lt=current_week).values_list("id", flat=True)
    )
    closed = sum(1 for league_id in pending if close_league(league_id))
    if closed:
        # Har naye hafte 1 streak freeze free.
        Profile.objects.filter(streak_freezes__lt=1).update(streak_freezes=1)
        logger.info("%s leagues close huin", closed)
    return closed
