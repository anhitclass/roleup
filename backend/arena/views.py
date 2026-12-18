from datetime import date, datetime, timedelta

from django.db import transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Profile, User
from accounts.views import get_profile
from competition.models import LeagueMembership
from competition.services import add_points
from core.i18n import month_label, persona_text, request_lang, tr
from planner.services.levels import level_index
from planner.services.timeutils import user_today
from social.moderation import check_text
from social.serializers import user_card
from social.services import is_blocked, league_id_for, share_achievement

from notifications.service import notify

from . import services
from .coach import coach_reply
from .models import (
    Challenge,
    ChallengeEntry,
    CoachMessage,
    Duel,
    FocusSession,
    Mission,
    Organization,
    SeasonResult,
    Squad,
    SquadMember,
)

FOCUS_CHOICES = (25, 50)
FOCUS_DAILY_POINT_CAP = 30  # har 5 minute = 1 point
FOCUS_TOLERANCE_SECONDS = 60
COACH_DAILY_LIMIT = 20


def _error(code: str, lang: str, http_status: int, **params) -> Response:
    return Response({"detail": tr(code, lang, **params), "code": code}, status=http_status)


def _ok(code: str, lang: str, extra=None, http_status: int = status.HTTP_200_OK, **params) -> Response:
    return Response({"detail": tr(code, lang, **params), **(extra or {})}, status=http_status)


def _as_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _parse_date(value) -> date | None:
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


# ---------------- Focus timer ----------------


def _session_payload(session) -> dict:
    return {
        "id": session.id,
        "planned_minutes": session.planned_minutes,
        "started_at": session.started_at,
        "ends_at": session.started_at + timedelta(minutes=session.planned_minutes),
        # Phone ki ghadi aage-peeche ho sakti hai, isliye app isi se timer chalata hai
        "elapsed_seconds": max(0, int((timezone.now() - session.started_at).total_seconds())),
        "status": session.status,
    }


class FocusView(APIView):
    def get(self, request):
        lang = request_lang(request)
        me = request.user
        profile = get_profile(me)
        today = user_today(profile)
        week_start, week_end = services.week_bounds(today)
        done = FocusSession.objects.filter(user=me, status=FocusSession.Status.COMPLETED)
        running = FocusSession.objects.filter(user=me, status=FocusSession.Status.RUNNING).first()

        league_id = league_id_for(me, today)
        member_ids = (
            list(LeagueMembership.objects.filter(league_id=league_id).values_list("user_id", flat=True)) if league_id else [me.id]
        )
        minutes = {
            row["user_id"]: row["total"] or 0
            for row in FocusSession.objects.filter(
                user_id__in=member_ids, date__gte=week_start, date__lte=week_end, status=FocusSession.Status.COMPLETED
            )
            .values("user_id")
            .annotate(total=Sum("focused_minutes"))
        }
        users = {u.id: u for u in User.objects.filter(id__in=member_ids).select_related("profile__persona")}
        ranked = sorted(member_ids, key=lambda uid: (-minutes.get(uid, 0), uid))[:30]
        return Response(
            {
                "running": _session_payload(running) if running else None,
                "today_minutes": done.filter(date=today).aggregate(t=Sum("focused_minutes"))["t"] or 0,
                "today_points": done.filter(date=today).aggregate(t=Sum("points"))["t"] or 0,
                "week_minutes": done.filter(date__gte=week_start, date__lte=week_end).aggregate(t=Sum("focused_minutes"))["t"] or 0,
                "daily_point_cap": FOCUS_DAILY_POINT_CAP,
                "choices": list(FOCUS_CHOICES),
                "board": [
                    {"rank": i, **user_card(users[uid], lang), "minutes": minutes.get(uid, 0), "is_me": uid == me.id}
                    for i, uid in enumerate(ranked, start=1)
                    if uid in users
                ],
            }
        )


class FocusStartView(APIView):
    def post(self, request):
        lang = request_lang(request)
        minutes = _as_int(request.data.get("minutes"))
        if minutes not in FOCUS_CHOICES:
            return _error("focus_invalid", lang, status.HTTP_400_BAD_REQUEST)
        now = timezone.now()
        FocusSession.objects.filter(user=request.user, status=FocusSession.Status.RUNNING).update(
            status=FocusSession.Status.ABANDONED, ended_at=now
        )
        session = FocusSession.objects.create(
            user=request.user, date=user_today(get_profile(request.user)), planned_minutes=minutes, started_at=now
        )
        return Response(_session_payload(session), status=status.HTTP_201_CREATED)


class FocusFinishView(APIView):
    """Time server par naapa jaata hai: poora session hone par hi points."""

    def post(self, request, pk):
        lang = request_lang(request)
        me = request.user
        with transaction.atomic():
            session = FocusSession.objects.select_for_update().filter(pk=pk, user=me, status=FocusSession.Status.RUNNING).first()
            if session is None:
                return _error("focus_not_found", lang, status.HTTP_404_NOT_FOUND)
            now = timezone.now()
            elapsed = (now - session.started_at).total_seconds()
            session.ended_at = now
            if request.data.get("gave_up") or elapsed < session.planned_minutes * 60 - FOCUS_TOLERANCE_SECONDS:
                session.status = FocusSession.Status.ABANDONED
                session.save()
                return _ok("focus_abandoned", lang, {"status": "abandoned", "points": 0})

            earned_today = FocusSession.objects.filter(
                user=me, date=session.date, status=FocusSession.Status.COMPLETED
            ).aggregate(t=Sum("points"))["t"] or 0
            points = min(session.planned_minutes // 5, max(0, FOCUS_DAILY_POINT_CAP - earned_today))
            session.status = FocusSession.Status.COMPLETED
            session.focused_minutes = session.planned_minutes
            session.points = points
            session.save()
            if points:
                profile = Profile.objects.select_for_update().get(user=me)
                old_level = level_index(profile.total_xp)
                profile.total_xp += points
                profile.save(update_fields=["total_xp", "updated_at"])
                add_points(me, session.date, points)
                if level_index(profile.total_xp) > old_level:
                    share_achievement(me, profile, {"type": "level", "number": level_index(profile.total_xp) + 1})
        extra = {"status": "completed", "points": points, "minutes": session.planned_minutes}
        if points:
            return _ok("focus_done", lang, extra, n=points, minutes=session.planned_minutes)
        return _ok("focus_capped", lang, extra)


# ---------------- 1v1 Duels ----------------


def _duel_payload(duel, me, lang, today) -> dict:
    mine_first = duel.challenger_id == me.id
    other = duel.opponent if mine_first else duel.challenger
    challenger_score, opponent_score = services.duel_scores(duel, today)
    my_score, their_score = (challenger_score, opponent_score) if mine_first else (opponent_score, challenger_score)
    result = None
    if duel.status == Duel.Status.FINISHED:
        result = "draw" if duel.winner_id is None else "won" if duel.winner_id == me.id else "lost"
    return {
        "id": duel.id,
        "status": duel.status,
        "role": "outgoing" if mine_first else "incoming",
        "other": user_card(other, lang),
        "my_score": my_score,
        "their_score": their_score,
        "start_date": duel.start_date,
        "end_date": duel.end_date,
        "days_left": (duel.end_date - today).days + 1 if duel.status == Duel.Status.ACTIVE else None,
        "result": result,
    }


def _same_squad(first, second) -> bool:
    squad = SquadMember.objects.filter(user=first).values_list("squad_id", flat=True).first()
    return bool(squad) and SquadMember.objects.filter(user=second, squad_id=squad).exists()


class DuelsView(APIView):
    def get(self, request):
        lang = request_lang(request)
        me = request.user
        today = user_today(get_profile(me))
        services.settle_duels(today)
        duels = list(
            Duel.objects.filter(Q(challenger=me) | Q(opponent=me))
            .select_related("challenger__profile__persona", "opponent__profile__persona")
            .order_by("-created_at")[:40]
        )
        open_duels = [d for d in duels if d.status in (Duel.Status.PENDING, Duel.Status.ACTIVE)]
        finished = [d for d in duels if d.status == Duel.Status.FINISHED][:10]
        return Response(
            {
                "open": [_duel_payload(d, me, lang, today) for d in open_duels],
                "recent": [_duel_payload(d, me, lang, today) for d in finished],
                "max_open": services.MAX_OPEN_DUELS,
            }
        )

    def post(self, request):
        lang = request_lang(request)
        me = request.user
        profile = get_profile(me)
        today = user_today(profile)
        services.settle_duels(today)
        if profile.solo_mode:
            return _error("duel_solo", lang, status.HTTP_403_FORBIDDEN)
        other = User.objects.filter(username__iexact=str(request.data.get("username", "")).strip()).first()
        if other is None:
            return _error("user_not_found", lang, status.HTTP_404_NOT_FOUND)
        if other.id == me.id:
            return _error("duel_self", lang, status.HTTP_400_BAD_REQUEST)
        if is_blocked(me, other):
            return _error("duel_blocked", lang, status.HTTP_403_FORBIDDEN)
        other_profile = get_profile(other)
        if other_profile.solo_mode or not other_profile.onboarding_complete:
            return _error("duel_unavailable", lang, status.HTTP_403_FORBIDDEN, name=other.username)
        my_league = league_id_for(me, today)
        if not ((my_league and my_league == league_id_for(other, today)) or _same_squad(me, other)):
            return _error("duel_not_rival", lang, status.HTTP_403_FORBIDDEN)
        open_states = [Duel.Status.PENDING, Duel.Status.ACTIVE]
        pair = (Q(challenger=me, opponent=other) | Q(challenger=other, opponent=me))
        if Duel.objects.filter(pair, status__in=open_states).exists():
            return _error("duel_exists", lang, status.HTTP_400_BAD_REQUEST, name=other.username)
        for user in (me, other):
            if Duel.objects.filter(Q(challenger=user) | Q(opponent=user), status__in=open_states).count() >= services.MAX_OPEN_DUELS:
                return _error("duel_limit", lang, status.HTTP_400_BAD_REQUEST, n=services.MAX_OPEN_DUELS)
        duel = Duel.objects.create(challenger=me, opponent=other)
        notify(other, "duels", "duel_invite", {"name": me.username}, url="/duels", dedupe_key=f"duel-invite:{duel.id}")
        return _ok("duel_sent", lang, {"duel": _duel_payload(duel, me, lang, today)}, status.HTTP_201_CREATED, name=other.username)


class DuelActionView(APIView):
    def post(self, request, pk, action):
        lang = request_lang(request)
        me = request.user
        today = user_today(get_profile(me))
        with transaction.atomic():
            duel = Duel.objects.select_for_update().filter(pk=pk, status=Duel.Status.PENDING).first()
            if duel is None:
                return _error("duel_not_found", lang, status.HTTP_404_NOT_FOUND)
            if action == "accept" and duel.opponent_id == me.id:
                duel.status = Duel.Status.ACTIVE
                duel.start_date = today
                duel.end_date = today + timedelta(days=services.DUEL_DAYS - 1)
                duel.save()
                notify(duel.challenger, "duels", "duel_accepted", {"name": me.username}, url="/duels",
                       dedupe_key=f"duel-accepted:{duel.id}")
                return _ok("duel_started", lang, {"duel": _duel_payload(duel, me, lang, today)})
            if action == "decline" and duel.opponent_id == me.id:
                duel.status = Duel.Status.DECLINED
                duel.save()
                notify(duel.challenger, "duels", "duel_declined", {"name": me.username}, url="/duels",
                       dedupe_key=f"duel-declined:{duel.id}")
                return _ok("duel_declined", lang)
            if action == "cancel" and duel.challenger_id == me.id:
                duel.status = Duel.Status.CANCELLED
                duel.save()
                notify(duel.opponent, "duels", "duel_cancelled", {"name": me.username}, url="/duels",
                       dedupe_key=f"duel-cancelled:{duel.id}")
                return _ok("duel_cancelled", lang)
        return _error("duel_not_found", lang, status.HTTP_404_NOT_FOUND)


# ---------------- Squads ----------------


def _squad_payload(squad, me, lang, today) -> dict:
    members = list(squad.members.select_related("user__profile__persona"))
    ids = [m.user_id for m in members]
    week_start, week_end = services.week_bounds(today)
    week_points = services.points_by_user(week_start, week_end, ids)
    from planner.models import DailyPlan, Task

    progress = {}
    for plan in DailyPlan.objects.filter(user_id__in=ids, date=today).prefetch_related("tasks"):
        tasks = list(plan.tasks.all())
        progress[plan.user_id] = (sum(1 for t in tasks if t.status == Task.Status.DONE), len(tasks))
    totals = services.squad_totals(week_start, week_end)
    rank = next((i for i, (s, _) in enumerate(totals, start=1) if s.id == squad.id), None)
    return {
        "id": squad.id,
        "name": squad.name,
        "code": squad.code,
        "max_members": services.SQUAD_MAX,
        "week_points": sum(week_points.get(uid, 0) for uid in ids),
        "streak": services.squad_streak(ids, today),
        "rank": rank,
        "squad_count": len(totals),
        "members": [
            {
                **user_card(m.user, lang),
                "today_done": progress.get(m.user_id, (0, 0))[0],
                "today_total": progress.get(m.user_id, (0, 0))[1],
                "week_points": week_points.get(m.user_id, 0),
                "is_me": m.user_id == me.id,
            }
            for m in members
        ],
    }


class SquadView(APIView):
    def get(self, request):
        lang = request_lang(request)
        membership = SquadMember.objects.filter(user=request.user).select_related("squad").first()
        today = user_today(get_profile(request.user))
        return Response({"squad": _squad_payload(membership.squad, request.user, lang, today) if membership else None})

    def post(self, request):
        lang = request_lang(request)
        if SquadMember.objects.filter(user=request.user).exists():
            return _error("squad_already", lang, status.HTTP_400_BAD_REQUEST)
        name = str(request.data.get("name", "")).strip()
        if not 3 <= len(name) <= 30:
            return _error("squad_name", lang, status.HTTP_400_BAD_REQUEST)
        problem = check_text(name)
        if problem:
            return _error(problem, lang, status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            squad = Squad.objects.create(name=name, code=services.new_code(Squad))
            SquadMember.objects.create(squad=squad, user=request.user)
        today = user_today(get_profile(request.user))
        return Response({"squad": _squad_payload(squad, request.user, lang, today)}, status=status.HTTP_201_CREATED)


class SquadJoinView(APIView):
    def post(self, request):
        lang = request_lang(request)
        if SquadMember.objects.filter(user=request.user).exists():
            return _error("squad_already", lang, status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            squad = Squad.objects.select_for_update().filter(code=str(request.data.get("code", "")).strip().upper()).first()
            if squad is None:
                return _error("squad_not_found", lang, status.HTTP_404_NOT_FOUND)
            if squad.members.count() >= services.SQUAD_MAX:
                return _error("squad_full", lang, status.HTTP_400_BAD_REQUEST)
            joined = SquadMember.objects.create(squad=squad, user=request.user)
            for member in squad.members.exclude(user=request.user).select_related("user"):
                notify(member.user, "squad", "squad_joined", {"name": request.user.username, "squad": squad.name},
                       url="/squad", dedupe_key=f"squad-join:{joined.id}:{member.user_id}")
        today = user_today(get_profile(request.user))
        return _ok("squad_joined", lang, {"squad": _squad_payload(squad, request.user, lang, today)}, name=squad.name)


class SquadLeaveView(APIView):
    def post(self, request):
        lang = request_lang(request)
        membership = SquadMember.objects.filter(user=request.user).select_related("squad").first()
        if membership is None:
            return _error("squad_none", lang, status.HTTP_404_NOT_FOUND)
        squad = membership.squad
        left_id = membership.id
        membership.delete()
        if not squad.members.exists():
            squad.delete()
        else:
            for member in squad.members.select_related("user"):
                notify(member.user, "squad", "squad_left", {"name": request.user.username, "squad": squad.name},
                       url="/squad", dedupe_key=f"squad-left:{left_id}:{member.user_id}")
        return _ok("squad_left", lang)


class SquadLeaderboardView(APIView):
    def get(self, request):
        today = user_today(get_profile(request.user))
        totals = services.squad_totals(*services.week_bounds(today))
        mine = SquadMember.objects.filter(user=request.user).values_list("squad_id", flat=True).first()
        counts = dict(SquadMember.objects.values_list("squad_id").annotate(n=Count("id")))
        return Response(
            [
                {"rank": i, "name": squad.name, "points": points, "members": counts.get(squad.id, 0), "is_mine": squad.id == mine}
                for i, (squad, points) in enumerate(totals[:20], start=1)
            ]
        )


# ---------------- Season ----------------


class SeasonView(APIView):
    def get(self, request):
        lang = request_lang(request)
        me = request.user
        today = user_today(get_profile(me))
        services.close_previous_season(today)
        start, end = services.month_bounds(today)
        totals = services.points_by_user(start, end)
        ranked = sorted(((uid, p) for uid, p in totals.items() if p > 0), key=lambda kv: (-kv[1], kv[0]))
        my_rank = next((i for i, (uid, _) in enumerate(ranked, start=1) if uid == me.id), None)
        users = {u.id: u for u in User.objects.filter(id__in=[uid for uid, _ in ranked[:20]]).select_related("profile__persona")}
        hall: dict[str, list] = {}
        for result in SeasonResult.objects.select_related("user__profile__persona").order_by("-season", "rank")[:18]:
            hall.setdefault(result.season, []).append(
                {"rank": result.rank, **user_card(result.user, lang), "points": result.points}
            )
        return Response(
            {
                "key": services.season_key(today),
                "label": month_label(services.season_key(today), lang),
                "days_left": (end - today).days,
                "my_points": totals.get(me.id, 0),
                "my_rank": my_rank,
                "top": [
                    {"rank": i, **user_card(users[uid], lang), "points": p, "is_me": uid == me.id}
                    for i, (uid, p) in enumerate(ranked[:20], start=1)
                    if uid in users
                ],
                "hall_of_fame": [{"key": key, "label": month_label(key, lang), "winners": rows} for key, rows in hall.items()],
            }
        )


# ---------------- 21-day challenges ----------------


def _challenge_payload(challenge, lang, entry, today, participants) -> dict:
    texts = challenge.texts.get(lang) or challenge.texts.get("hinglish") or {}
    mine = None
    if entry:
        window_end = entry.joined_on + timedelta(days=challenge.days + services.CHALLENGE_GRACE_DAYS)
        mine = {
            "check_ins": entry.check_in_count,
            "checked_today": entry.last_check_in == today,
            "completed": bool(entry.completed_on),
            "expired": not entry.completed_on and today > window_end,
            "days_left": max(0, (window_end - today).days),
        }
    return {
        "slug": challenge.slug,
        "emoji": challenge.emoji,
        "days": challenge.days,
        "title": texts.get("title", challenge.slug),
        "description": texts.get("description", ""),
        "task": texts.get("task", ""),
        "participants": participants,
        "my": mine,
    }


class ChallengesView(APIView):
    def get(self, request):
        lang = request_lang(request)
        today = user_today(get_profile(request.user))
        challenges = list(
            Challenge.objects.filter(is_active=True).annotate(people=Count("entries")).order_by("order", "id")
        )
        entries = {e.challenge_id: e for e in ChallengeEntry.objects.filter(user=request.user)}
        return Response([_challenge_payload(c, lang, entries.get(c.id), today, c.people) for c in challenges])


class ChallengeDetailView(APIView):
    def get(self, request, slug):
        lang = request_lang(request)
        challenge = Challenge.objects.filter(slug=slug, is_active=True).first()
        if challenge is None:
            return _error("challenge_not_found", lang, status.HTTP_404_NOT_FOUND)
        today = user_today(get_profile(request.user))
        entry = ChallengeEntry.objects.filter(challenge=challenge, user=request.user).first()
        leaders = (
            ChallengeEntry.objects.filter(challenge=challenge)
            .select_related("user__profile__persona")
            .order_by("-check_in_count", "joined_on")[:20]
        )
        data = _challenge_payload(challenge, lang, entry, today, challenge.entries.count())
        data["leaders"] = [
            {"rank": i, **user_card(e.user, lang), "check_ins": e.check_in_count, "completed": bool(e.completed_on), "is_me": e.user_id == request.user.id}
            for i, e in enumerate(leaders, start=1)
        ]
        return Response(data)


class ChallengeJoinView(APIView):
    def post(self, request, slug):
        lang = request_lang(request)
        challenge = Challenge.objects.filter(slug=slug, is_active=True).first()
        if challenge is None:
            return _error("challenge_not_found", lang, status.HTTP_404_NOT_FOUND)
        today = user_today(get_profile(request.user))
        ChallengeEntry.objects.get_or_create(challenge=challenge, user=request.user, defaults={"joined_on": today})
        return _ok("challenge_joined", lang, http_status=status.HTTP_201_CREATED)


class ChallengeCheckInView(APIView):
    def post(self, request, slug):
        lang = request_lang(request)
        today = user_today(get_profile(request.user))
        with transaction.atomic():
            entry = (
                ChallengeEntry.objects.select_for_update(of=("self",))
                .select_related("challenge", "user__profile")
                .filter(challenge__slug=slug, user=request.user)
                .first()
            )
            if entry is None:
                return _error("challenge_join_first", lang, status.HTTP_400_BAD_REQUEST)
            try:
                code = services.check_in(entry, today)
            except ValueError as exc:
                return _error(str(exc), lang, status.HTTP_400_BAD_REQUEST)
        return _ok(code, lang, {"check_ins": entry.check_in_count, "completed": bool(entry.completed_on)}, n=entry.check_in_count, days=entry.challenge.days)


# ---------------- College & company leagues ----------------


def _org_payload(org, members: int, points: int | None = None, rank: int | None = None) -> dict:
    return {"id": org.id, "name": org.name, "kind": org.kind, "city": org.city, "verified": org.verified, "members": members, "points": points, "rank": rank}


class OrgSearchView(APIView):
    def get(self, request):
        query = str(request.query_params.get("q", "")).strip()
        orgs = Organization.objects.annotate(people=Count("members"))
        if len(query) >= 2:
            orgs = orgs.filter(name__icontains=query)
        orgs = orgs.order_by("-verified", "-people", "name")[:20]
        return Response([_org_payload(o, o.people) for o in orgs])


class OrgJoinView(APIView):
    def post(self, request):
        lang = request_lang(request)
        name = " ".join(str(request.data.get("name", "")).split())
        kind = request.data.get("kind", Organization.Kind.COLLEGE)
        if kind not in Organization.Kind.values:
            kind = Organization.Kind.COLLEGE
        if not 3 <= len(name) <= 80:
            return _error("org_name", lang, status.HTTP_400_BAD_REQUEST)
        problem = check_text(name)
        if problem:
            return _error(problem, lang, status.HTTP_400_BAD_REQUEST)
        org = Organization.objects.filter(name__iexact=name).first()
        if org is None:
            city = " ".join(str(request.data.get("city", "")).split())[:60]
            org = Organization.objects.create(name=name, kind=kind, city=city if not check_text(city) else "")
        profile = get_profile(request.user)
        profile.organization = org
        profile.save(update_fields=["organization", "updated_at"])
        return _ok("org_joined", lang, name=org.name)


class OrgLeaveView(APIView):
    def post(self, request):
        lang = request_lang(request)
        profile = get_profile(request.user)
        name = profile.organization.name if profile.organization_id else ""
        profile.organization = None
        profile.save(update_fields=["organization", "updated_at"])
        return _ok("org_left", lang, name=name)


class OrgLeaderboardView(APIView):
    def get(self, request):
        lang = request_lang(request)
        profile = get_profile(request.user)
        week_start, week_end = services.week_bounds(user_today(profile))
        member_rows = list(Profile.objects.filter(organization__isnull=False).values_list("user_id", "organization_id"))
        points = services.points_by_user(week_start, week_end, [uid for uid, _ in member_rows])
        totals: dict[int, int] = {}
        counts: dict[int, int] = {}
        for uid, org_id in member_rows:
            totals[org_id] = totals.get(org_id, 0) + points.get(uid, 0)
            counts[org_id] = counts.get(org_id, 0) + 1
        orgs = {o.id: o for o in Organization.objects.filter(id__in=counts)}
        ranked = sorted(counts, key=lambda oid: (-totals.get(oid, 0), oid))
        rank_of = {oid: i for i, oid in enumerate(ranked, start=1)}
        mine = None
        team = []
        if profile.organization_id and profile.organization_id in orgs:
            oid = profile.organization_id
            mine = _org_payload(orgs[oid], counts[oid], totals.get(oid, 0), rank_of[oid])
            ids = [uid for uid, org_id in member_rows if org_id == oid]
            users = {u.id: u for u in User.objects.filter(id__in=ids).select_related("profile__persona")}
            top = sorted(ids, key=lambda uid: (-points.get(uid, 0), uid))[:20]
            team = [
                {"rank": i, **user_card(users[uid], lang), "points": points.get(uid, 0), "is_me": uid == request.user.id}
                for i, uid in enumerate(top, start=1)
            ]
        return Response(
            {
                "orgs": [_org_payload(orgs[oid], counts[oid], totals.get(oid, 0), rank_of[oid]) for oid in ranked[:20]],
                "mine": mine,
                "team": team,
            }
        )


# ---------------- Mission ----------------


class MissionView(APIView):
    def _payload(self, mission, today):
        if mission is None:
            return {"mission": None}
        return {"mission": {"title": mission.title, "target_date": mission.target_date, "days_left": (mission.target_date - today).days}}

    def get(self, request):
        today = user_today(get_profile(request.user))
        return Response(self._payload(Mission.objects.filter(user=request.user).first(), today))

    def put(self, request):
        lang = request_lang(request)
        today = user_today(get_profile(request.user))
        title = " ".join(str(request.data.get("title", "")).split())
        target = _parse_date(request.data.get("target_date"))
        if not 3 <= len(title) <= 60:
            return _error("mission_title", lang, status.HTTP_400_BAD_REQUEST)
        problem = check_text(title)
        if problem:
            return _error(problem, lang, status.HTTP_400_BAD_REQUEST)
        if target is None or not today < target <= today + timedelta(days=3 * 366):
            return _error("mission_date", lang, status.HTTP_400_BAD_REQUEST)
        mission, _ = Mission.objects.update_or_create(user=request.user, defaults={"title": title, "target_date": target})
        return Response(self._payload(mission, today))

    def delete(self, request):
        Mission.objects.filter(user=request.user).delete()
        return Response({"mission": None})


# ---------------- Referral ----------------


class ReferralView(APIView):
    def get(self, request):
        from django.conf import settings

        lang = request_lang(request)
        profile = get_profile(request.user)
        if not profile.referral_code:
            from accounts.signals import new_referral_code

            profile.referral_code = new_referral_code()
            profile.save(update_fields=["referral_code"])
        friends = Profile.objects.filter(referred_by=request.user)
        link = settings.APP_DOWNLOAD_URL or tr("invite_link_fallback", lang)
        return Response(
            {
                "code": profile.referral_code,
                "invited": friends.count(),
                "rewarded": friends.filter(referral_rewarded=True).count(),
                "share_text": tr("invite_text", lang, code=profile.referral_code, link=link),
            }
        )


# ---------------- Monthly Wrapped ----------------


class WrappedView(APIView):
    def get(self, request):
        lang = request_lang(request)
        me = request.user
        profile = get_profile(me)
        today = user_today(profile)
        requested = str(request.query_params.get("month", ""))
        try:
            year, month = (int(x) for x in requested.split("-"))
            anchor = date(year, month, 1)
        except ValueError:
            previous = today.replace(day=1) - timedelta(days=1)
            prev_start, prev_end = services.month_bounds(previous)
            has_previous = services.points_between(me, prev_start, prev_end) > 0
            anchor = previous if has_previous else today
        start, end = services.month_bounds(anchor)
        stats = services.wrapped_stats(me, start, min(end, today))
        persona = profile.persona
        return Response(
            {
                "month": services.season_key(anchor),
                "label": month_label(services.season_key(anchor), lang),
                "username": me.username,
                "persona_emoji": persona.emoji if persona else "🙂",
                "persona_color": persona.color if persona else "#1D2B64",
                "persona_name": persona_text(persona, lang)["name"] if persona else "",
                **stats,
            }
        )


# ---------------- AI coach ----------------


def _coach_payload(message) -> dict:
    return {"id": message.id, "role": message.role, "text": message.text, "created_at": message.created_at}


class CoachView(APIView):
    def get(self, request):
        lang = request_lang(request)
        profile = get_profile(request.user)
        messages = list(CoachMessage.objects.filter(user=request.user).order_by("-id")[:40])[::-1]
        coach = persona_text(profile.persona, lang)["coach_name"] if profile.persona else "Coach"
        return Response({"coach_name": coach, "greeting": tr("coach_greeting", lang, coach=coach), "messages": [_coach_payload(m) for m in messages]})

    def post(self, request):
        lang = request_lang(request)
        me = request.user
        text = str(request.data.get("text", "")).strip()
        if not 1 <= len(text) <= 500:
            return _error("message_length", lang, status.HTTP_400_BAD_REQUEST)
        since = timezone.now() - timedelta(days=1)
        if CoachMessage.objects.filter(user=me, role=CoachMessage.Role.USER, created_at__gte=since).count() >= COACH_DAILY_LIMIT:
            return _error("coach_limit", lang, status.HTTP_429_TOO_MANY_REQUESTS, n=COACH_DAILY_LIMIT)
        profile = get_profile(me)
        history = list(CoachMessage.objects.filter(user=me).order_by("-id")[:10])[::-1]
        question = CoachMessage.objects.create(user=me, role=CoachMessage.Role.USER, text=text)
        answer_text = coach_reply(me, profile, lang, history, text, user_today(profile))
        answer = CoachMessage.objects.create(user=me, role=CoachMessage.Role.COACH, text=answer_text)
        return Response({"question": _coach_payload(question), "answer": _coach_payload(answer)}, status=status.HTTP_201_CREATED)


class CoachReportView(APIView):
    """AI coach ka galat ya nuksaandeh jawab report karna; admin panel me dikhta hai."""

    def post(self, request, pk):
        lang = request_lang(request)
        updated = CoachMessage.objects.filter(pk=pk, user=request.user, role=CoachMessage.Role.COACH).update(reported=True)
        if not updated:
            return _error("report_missing", lang, status.HTTP_404_NOT_FOUND)
        return _ok("report_thanks", lang)
