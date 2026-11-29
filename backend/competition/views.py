from datetime import timedelta

from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.views import get_profile
from core.i18n import persona_text, request_lang, tier_name, track_name
from personas.models import Persona
from planner.services.timeutils import user_today
from social.services import blocked_ids, chat_unlocked

from .badges import BADGES, public_badge
from .models import LeagueMembership, UserBadge
from .serializers import member_row
from .services import close_pending_weeks, ensure_membership, move_count, week_start_for


class CurrentLeagueView(APIView):
    def get(self, request):
        lang = request_lang(request)
        close_pending_weeks()
        profile = get_profile(request.user)
        today = user_today(profile)
        week = week_start_for(today)

        last = (
            LeagueMembership.objects.filter(user=request.user, week_start__lt=week, league__is_closed=True)
            .order_by("-week_start")
            .first()
        )
        last_week = None
        if last:
            last_week = {"rank": last.final_rank, "result": last.result, "points": last.weekly_points}

        if profile.solo_mode:
            return Response({"solo": True, "last_week": last_week})

        membership = ensure_membership(request.user, today)
        if membership is None:
            return Response({"solo": False, "league": None, "members": [], "last_week": last_week})

        league = membership.league
        members = list(
            league.memberships.select_related("user__profile__persona").order_by("-weekly_points", "joined_at")
        )
        moves = move_count(len(members))
        me_unlocked = chat_unlocked(profile, today) and not profile.solo_mode
        hidden = blocked_ids(request.user)

        def can_chat(member) -> bool:
            other = member.user.profile
            return (
                me_unlocked
                and member.user_id != request.user.id
                and member.user_id not in hidden
                and not other.solo_mode
                and chat_unlocked(other, today)
            )

        return Response(
            {
                "solo": False,
                "league": {
                    "id": league.id,
                    "tier": league.tier,
                    "tier_name": tier_name(league.tier, lang),
                    "track": league.track,
                    "track_name": track_name(league.track, lang),
                    "week_start": league.week_start,
                    "week_end": league.week_start + timedelta(days=6),
                    "size": len(members),
                    "promote_count": moves,
                    "demote_count": moves if league.tier > 0 else 0,
                },
                "members": [
                    member_row(i, m, request.user.id, lang, can_chat=can_chat(m)) for i, m in enumerate(members, start=1)
                ],
                "chat_unlocked": me_unlocked,
                "last_week": last_week,
            }
        )


class PersonaLeaderboardView(APIView):
    def get(self, request, slug):
        lang = request_lang(request)
        persona = get_object_or_404(Persona, slug=slug, is_active=True)
        week = week_start_for(user_today(get_profile(request.user)))
        rows = list(
            LeagueMembership.objects.filter(week_start=week, user__profile__persona=persona)
            .select_related("user__profile__persona")
            .order_by("-weekly_points", "joined_at")[:50]
        )
        return Response(
            {
                "persona": {"slug": persona.slug, "name": persona_text(persona, lang)["name"], "emoji": persona.emoji},
                "members": [member_row(i, m, request.user.id, lang) for i, m in enumerate(rows, start=1)],
            }
        )


class BadgesView(APIView):
    def get(self, request):
        lang = request_lang(request)
        counts: dict[str, int] = {}
        for badge in UserBadge.objects.filter(user=request.user):
            counts[badge.code] = counts.get(badge.code, 0) + 1
        items = []
        for code in BADGES:
            data = public_badge(code, lang)
            data["earned"] = code in counts
            data["count"] = counts.get(code, 0)
            items.append(data)
        return Response(items)
