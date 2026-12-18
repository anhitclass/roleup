"""
Admin panel (React, /panel/) ki API: /api/admin/...  Sirf staff users (is_staff) ke liye.
Delete karna, staff banana aur password badalna sirf superuser kar sakta hai.

Privacy: competitor chat ke messages yahan khule nahi dikhte. Sirf report hue message aur uske aas-paas ke
messages dikhte hain (Privacy Policy me yahi likha hai).
"""
from datetime import timedelta

import django
from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from accounts.models import Profile, User
from arena.models import Challenge, ChallengeEntry, CoachMessage, Duel, FocusSession, Mission, Organization, SeasonResult, Squad, SquadMember
from arena.services import close_previous_season
from competition.badges import BADGES, award
from competition.models import League, LeagueMembership, UserBadge
from competition.services import close_pending_weeks, ensure_membership, leave_current_league, week_start_for
from core.i18n import TIER_NAMES, TRACK_NAMES, badge_text, persona_text
from journeys.models import Journey, Program
from journeys.views import ProgramInput
from notifications.categories import CATEGORIES
from notifications.models import Broadcast, Notification, PushDevice, PushTicket
from notifications.push import check_receipts, dispatch_pending
from notifications.scheduled import run_scheduled
from notifications.service import notify, notify_many
from personas.models import Persona
from personas.seeding import seed_personas
from planner.models import ContentReport, DailyPlan, Task
from planner.services.generator import discard_untouched_plan
from planner.services.guardrails import PILLARS, PROOFS
from planner.services.timeutils import user_today
from social.models import Message, Post, Report

from . import serializers as s
from .base import AdminModelViewSet, AdminViewSet, IsStaff, IsSuperuser, audit
from .models import AdminAction


def _require_superuser(request):
    if not request.user.is_superuser:
        raise PermissionDenied("Only a superuser can do this.")


# ---------------- Me, meta, dashboard, system ----------------


@api_view(["GET"])
@permission_classes([IsStaff])
def me(request):
    user = request.user
    return Response({"id": user.id, "username": user.username, "email": user.email, "is_superuser": user.is_superuser})


@api_view(["GET"])
@permission_classes([IsStaff])
def meta(request):
    """Dropdowns ke liye: personas, badges, categories, tiers wagairah."""
    return Response(
        {
            "personas": [s.persona_mini(p) for p in Persona.objects.order_by("order", "id")],
            "badges": [{"code": code, "emoji": info["emoji"], "name": badge_text(code, "en")[0]} for code, info in BADGES.items()],
            "notification_categories": list(CATEGORIES),
            "languages": [{"value": v, "label": l} for v, l in Profile.Language.choices],
            "tiers": [{"value": i, "label": name} for i, name in enumerate(TIER_NAMES["en"])],
            "tracks": [{"value": k, "label": v["en"]} for k, v in TRACK_NAMES.items() if k],
            "pillars": list(PILLARS),
            "proofs": list(PROOFS),
            "slots": list(s.SLOTS),
            "occupations": [{"value": v, "label": l} for v, l in Profile.Occupation.choices],
            "goals": [{"value": v, "label": l} for v, l in Profile.Goal.choices],
            "intensities": [{"value": v, "label": l} for v, l in Profile.Intensity.choices],
            "fitness_levels": [{"value": v, "label": l} for v, l in Profile.Fitness.choices],
            "persona_categories": [{"value": v, "label": l} for v, l in Persona.Category.choices],
        }
    )


@api_view(["GET"])
@permission_classes([IsStaff])
def counts(request):
    """Sidebar aur moderation tabs ke liye halki ginti: kitna kaam baaki hai."""
    social = Report.objects.filter(status=Report.Status.OPEN).count()
    content = ContentReport.objects.filter(status=ContentReport.Status.OPEN).count()
    coach = CoachMessage.objects.filter(reported=True, role=CoachMessage.Role.COACH, report_reviewed=False).count()
    return Response(
        {
            "moderation": social + content + coach,
            "social_reports": social,
            "content_reports": content,
            "coach_reports": coach,
            "programs": Program.objects.filter(status=Program.Status.PENDING).count(),
            "push_failed_24h": Notification.objects.filter(
                push_state=Notification.Push.FAILED, created_at__gte=timezone.now() - timedelta(days=1)
            ).count(),
        }
    )


def _series(rows, start, days, key="day") -> list[dict]:
    counts = {row[key]: row["n"] for row in rows}
    return [{"date": (start + timedelta(days=i)).isoformat(), "value": counts.get(start + timedelta(days=i), 0)} for i in range(days)]


@api_view(["GET"])
@permission_classes([IsStaff])
def dashboard(request):
    today = timezone.localdate()
    days = 30
    start = today - timedelta(days=days - 1)
    done = Task.objects.filter(status=Task.Status.DONE)
    signups = User.objects.filter(date_joined__date__gte=start).annotate(day=TruncDate("date_joined")).values("day").annotate(n=Count("id"))
    active = done.filter(plan__date__gte=start).values("plan__date").annotate(n=Count("plan__user", distinct=True))
    tasks = done.filter(plan__date__gte=start).values("plan__date").annotate(n=Count("id"))
    day_ago = timezone.now() - timedelta(days=1)
    pushes = Notification.objects.filter(created_at__gte=day_ago)
    personas = (
        Profile.objects.filter(onboarding_complete=True)
        .values("persona__slug", "persona__name", "persona__emoji", "persona__category")
        .annotate(n=Count("id"))
        .order_by("-n")
    )
    return Response(
        {
            "cards": {
                "users": User.objects.count(),
                "new_today": User.objects.filter(date_joined__date=today).count(),
                "new_7d": User.objects.filter(date_joined__date__gte=today - timedelta(days=6)).count(),
                "onboarded": Profile.objects.filter(onboarding_complete=True).count(),
                "active_today": done.filter(plan__date=today).values("plan__user").distinct().count(),
                "active_7d": done.filter(plan__date__gte=today - timedelta(days=6)).values("plan__user").distinct().count(),
                "tasks_today": done.filter(plan__date=today).count(),
                "plans_today": DailyPlan.objects.filter(date=today).count(),
                "ai_plans_today": DailyPlan.objects.filter(date=today, source=DailyPlan.Source.AI).count(),
                "open_content_reports": ContentReport.objects.filter(status=ContentReport.Status.OPEN).count(),
                "open_social_reports": Report.objects.filter(status=Report.Status.OPEN).count(),
                "open_coach_reports": CoachMessage.objects.filter(reported=True, role=CoachMessage.Role.COACH, report_reviewed=False).count(),
                "pending_programs": Program.objects.filter(status=Program.Status.PENDING).count(),
                "hidden_posts": Post.objects.filter(is_hidden=True).count(),
                "push_devices": PushDevice.objects.filter(is_active=True).count(),
                "push_sent_24h": pushes.filter(push_state=Notification.Push.SENT).count(),
                "push_failed_24h": pushes.filter(push_state=Notification.Push.FAILED).count(),
                "focus_minutes_today": FocusSession.objects.filter(date=today, status=FocusSession.Status.COMPLETED).aggregate(t=Sum("focused_minutes"))["t"] or 0,
            },
            "series": {
                "signups": _series(signups, start, days),
                "active_users": _series(active, start, days, key="plan__date"),
                "tasks_done": _series(tasks, start, days, key="plan__date"),
            },
            "personas": [
                {"slug": r["persona__slug"], "name": r["persona__name"], "emoji": r["persona__emoji"], "category": r["persona__category"], "users": r["n"]}
                for r in personas
                if r["persona__slug"]
            ],
            "languages": list(Profile.objects.values("language").annotate(n=Count("id")).order_by("-n")),
            "tiers": list(Profile.objects.filter(onboarding_complete=True, solo_mode=False).values("league_tier").annotate(n=Count("id")).order_by("league_tier")),
            "recent_users": s.UserListSerializer(
                User.objects.select_related("profile__persona").order_by("-date_joined")[:6], many=True
            ).data,
        }
    )


@api_view(["GET"])
@permission_classes([IsStaff])
def system(request):
    db = settings.DATABASES["default"]
    last_receipt_errors = list(
        PushTicket.objects.exclude(receipt_error="").values("receipt_error").annotate(n=Count("id")).order_by("-n")[:5]
    )
    last_ticket_errors = list(PushTicket.objects.exclude(error="").values("error").annotate(n=Count("id")).order_by("-n")[:5])
    return Response(
        {
            "debug": settings.DEBUG,
            "database": db["ENGINE"].rsplit(".", 1)[-1],
            "database_name": str(db.get("NAME", ""))[-40:],
            "django": django.get_version(),
            "ai_enabled": bool(settings.ANTHROPIC_API_KEY),
            "ai_model": settings.AI_MODEL,
            "push_enabled": settings.PUSH_ENABLED,
            "push_dispatch": settings.PUSH_DISPATCH,
            "expo_access_token": bool(settings.EXPO_ACCESS_TOKEN),
            "pending_pushes": Notification.objects.filter(push_state=Notification.Push.PENDING).count(),
            "stuck_pushes": Notification.objects.filter(push_state=Notification.Push.SENDING).count(),
            "last_push_at": Notification.objects.filter(push_state=Notification.Push.SENT).order_by("-pushed_at").values_list("pushed_at", flat=True).first(),
            "ticket_errors": last_ticket_errors,
            "receipt_errors": last_receipt_errors,
            "open_leagues": League.objects.filter(is_closed=False).count(),
            # Pichhle hafton ki leagues jo abhi tak band nahi hui (close_week cron nahi chala)
            "stale_leagues": League.objects.filter(
                is_closed=False, week_start__lt=week_start_for(timezone.localdate()) - timedelta(days=7)
            ).count(),
            "allowed_hosts": settings.ALLOWED_HOSTS,
            "time_zone": settings.TIME_ZONE,
            "server_time": timezone.localtime(),
        }
    )


# ---------------- Users ----------------


class UserViewSet(AdminViewSet, mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.DestroyModelMixin):
    queryset = User.objects.select_related("profile__persona", "profile__organization")
    search_fields = ("username", "email")
    filter_fields = {
        "persona": "profile__persona__slug",
        "category": "profile__persona__category",
        "language": "profile__language",
        "is_active": "is_active",
        "is_staff": "is_staff",
        "onboarding_complete": "profile__onboarding_complete",
        "solo_mode": "profile__solo_mode",
        "league_tier": "profile__league_tier",
    }
    ordering_fields = ("date_joined", "last_login", "username", "profile__total_xp", "profile__current_streak")
    default_ordering = ("-date_joined",)

    def get_queryset(self):
        return super().get_queryset().annotate(devices=Count("push_devices", filter=Q(push_devices__is_active=True)))

    def get_serializer_class(self):
        return s.UserDetailSerializer if self.action == "retrieve" else s.UserListSerializer

    def partial_update(self, request, pk=None):
        user = get_object_or_404(User.objects.select_related("profile"), pk=pk)
        if user.is_superuser and not request.user.is_superuser:
            raise PermissionDenied("Only a superuser can change a superuser.")
        data = s.UserUpdateSerializer(data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        values = dict(data.validated_data)
        if "is_staff" in values and not request.user.is_superuser:
            raise PermissionDenied("Only a superuser can grant or remove staff access.")
        if user.id == request.user.id and (values.get("is_active") is False or values.get("is_staff") is False):
            raise ValidationError({"detail": "You can't disable your own account or remove your own staff access."})

        profile = user.profile
        busy_start = values.get("busy_start", profile.busy_start)
        busy_end = values.get("busy_end", profile.busy_end)
        if (busy_start is None) != (busy_end is None) or (busy_start is not None and busy_start == busy_end):
            raise ValidationError({"busy_start": "Busy start aur end dono do (alag-alag), ya dono khaali."})

        before = {"language": profile.language, "persona": profile.persona_id, "solo": profile.solo_mode}
        with transaction.atomic():
            user_fields = [field for field in s.UserUpdateSerializer.USER_FIELDS if field in values]
            for field in user_fields:
                setattr(user, field, values.pop(field))
            if user_fields:
                user.save(update_fields=user_fields)
            if "persona_slug" in values:
                profile.persona = values.pop("persona_slug")
            for field, value in values.items():
                setattr(profile, field, value)
            profile.save()
            if profile.solo_mode and not before["solo"]:
                leave_current_league(user)
            elif before["solo"] and not profile.solo_mode and profile.onboarding_complete:
                ensure_membership(user)
            if profile.language != before["language"] or profile.persona_id != before["persona"]:
                discard_untouched_plan(user, user_today(profile))
        audit(request, "update", user, user.username, {"fields": sorted(request.data.keys())})
        user.refresh_from_db()
        return Response(s.UserDetailSerializer(user).data)

    def destroy(self, request, *args, **kwargs):
        _require_superuser(request)
        user = self.get_object()
        if user.id == request.user.id:
            raise ValidationError({"detail": "You can't delete your own account here."})
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["get"])
    def activity(self, request, pk=None):
        user = get_object_or_404(User, pk=pk)
        since = timezone.localdate() - timedelta(days=13)
        plans = (
            DailyPlan.objects.filter(user=user, date__gte=since)
            .select_related("persona", "user__profile__persona")
            .annotate(task_count=Count("tasks"), done_count=Count("tasks", filter=Q(tasks__status=Task.Status.DONE)))
            .order_by("-date")
        )
        return Response(
            {
                "plans": s.PlanSerializer(plans, many=True).data,
                "badges": s.BadgeSerializer(UserBadge.objects.filter(user=user).select_related("user__profile__persona")[:50], many=True).data,
                "devices": s.DeviceSerializer(PushDevice.objects.filter(user=user).select_related("user__profile__persona"), many=True).data,
                "notifications": s.NotificationSerializer(
                    Notification.objects.filter(user=user).select_related("user__profile__persona")[:20], many=True
                ).data,
                "reports_against": Report.objects.filter(reported_user=user).count(),
                "reports_open": Report.objects.filter(reported_user=user, status=Report.Status.OPEN).count(),
                "leagues": s.MembershipSerializer(
                    LeagueMembership.objects.filter(user=user).select_related("user__profile__persona").order_by("-week_start")[:8], many=True
                ).data,
                "journey": Journey.objects.filter(user=user, ended_at__isnull=True).values("id", "title", "started_on").first(),
                "mission": Mission.objects.filter(user=user).values("title", "target_date").first(),
            }
        )

    @action(detail=True, methods=["post"], url_path="set-password")
    def set_password(self, request, pk=None):
        _require_superuser(request)
        user = get_object_or_404(User, pk=pk)
        password = str(request.data.get("password", ""))
        try:
            validate_password(password, user=user)
        except DjangoValidationError as exc:
            raise ValidationError({"password": list(exc.messages)})
        user.set_password(password)
        user.save(update_fields=["password"])
        audit(request, "set_password", user, user.username)
        return Response({"detail": "Password changed."})

    @action(detail=True, methods=["post"])
    def notify(self, request, pk=None):
        user = get_object_or_404(User.objects.select_related("profile"), pk=pk)
        title = str(request.data.get("title", "")).strip()
        body = str(request.data.get("body", "")).strip()
        url = str(request.data.get("url", "")).strip()
        if not title:
            raise ValidationError({"title": "A title is required."})
        if url and not url.startswith("/"):
            raise ValidationError({"url": "The app screen must start with '/'."})
        notification = notify(user, "announcements", "admin_message", url=url, title=title[:120], body=body[:300])
        audit(request, "notify_user", user, title)
        return Response(s.NotificationSerializer(notification).data if notification else {"detail": "This user is disabled."})

    @action(detail=True, methods=["post"], url_path="reset-today")
    def reset_today(self, request, pk=None):
        """Aaj ka plan (agar koi task tick nahi hua) hatao; app kholte hi naya banega."""
        user = get_object_or_404(User.objects.select_related("profile"), pk=pk)
        discard_untouched_plan(user, user_today(user.profile))
        audit(request, "reset_plan", user, user.username)
        return Response({"detail": "Today's plan was removed (plans with ticked tasks are kept)."})


# ---------------- Personas ----------------


class PersonaViewSet(AdminModelViewSet):
    queryset = Persona.objects.all()
    serializer_class = s.PersonaSerializer
    search_fields = ("name", "slug", "tagline")
    filter_fields = {"category": "category", "is_active": "is_active"}
    ordering_fields = ("order", "name", "users")
    default_ordering = ("order", "id")

    def get_queryset(self):
        return super().get_queryset().annotate(users=Count("profiles"))

    def destroy(self, request, *args, **kwargs):
        _require_superuser(request)
        return super().destroy(request, *args, **kwargs)

    @action(detail=False, methods=["post"])
    def reseed(self, request):
        """seed_data.py ke default texts wapas (admin ke badlav us persona ke fields par overwrite)."""
        _require_superuser(request)
        count = seed_personas(Persona)
        audit(request, "reseed_personas", "persona", f"{count} personas")
        return Response({"detail": f"Restored default texts on {count} role models."})

    @action(detail=True, methods=["get"])
    def preview(self, request, pk=None):
        persona = self.get_object()
        lang = request.query_params.get("lang", "hinglish")
        return Response(persona_text(persona, lang))


# ---------------- Plans ----------------


class PlanViewSet(AdminViewSet, mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.DestroyModelMixin):
    queryset = DailyPlan.objects.select_related("user__profile__persona", "persona")
    search_fields = ("user__username",)
    filter_fields = {"date": "date", "source": "source", "user": "user_id", "persona": "persona__slug"}
    ordering_fields = ("date", "points_earned", "created_at")
    default_ordering = ("-date", "-id")

    def get_queryset(self):
        return super().get_queryset().annotate(
            task_count=Count("tasks"), done_count=Count("tasks", filter=Q(tasks__status=Task.Status.DONE))
        )

    def get_serializer_class(self):
        return s.PlanDetailSerializer if self.action == "retrieve" else s.PlanSerializer


# ---------------- Moderation ----------------


class ContentReportViewSet(AdminViewSet, mixins.ListModelMixin, mixins.RetrieveModelMixin):
    queryset = ContentReport.objects.select_related("user__profile__persona")
    serializer_class = s.ContentReportSerializer
    search_fields = ("content", "user__username")
    filter_fields = {"status": "status", "kind": "kind", "reason": "reason", "source": "source"}
    default_ordering = ("-created_at",)

    @action(detail=False, methods=["post"])
    def review(self, request):
        ids = request.data.get("ids") or []
        updated = ContentReport.objects.filter(id__in=ids).update(status=ContentReport.Status.REVIEWED)
        audit(request, "review_content_reports", "contentreport", f"{updated} reports", {"ids": ids})
        return Response({"updated": updated})


class SocialReportViewSet(AdminViewSet, mixins.ListModelMixin, mixins.RetrieveModelMixin):
    queryset = Report.objects.select_related(
        "reporter__profile__persona", "reported_user__profile__persona", "post", "message"
    )
    serializer_class = s.SocialReportSerializer
    search_fields = ("content", "reported_user__username", "reporter__username")
    filter_fields = {"status": "status", "reason": "reason"}
    default_ordering = ("-created_at",)

    def filter_queryset(self, queryset):
        params = self.request.query_params
        target = params.get("target")
        if target == "post":
            queryset = queryset.filter(post__isnull=False)
        elif target == "message":
            queryset = queryset.filter(message__isnull=False)
        return super().filter_queryset(queryset)

    def get_queryset(self):
        return super().get_queryset().annotate(
            reports_on_target=Count("post__reports", distinct=True) + Count("message__reports", distinct=True)
        )

    @action(detail=False, methods=["post"])
    def review(self, request):
        ids = request.data.get("ids") or []
        updated = Report.objects.filter(id__in=ids).update(status=Report.Status.REVIEWED)
        audit(request, "review_social_reports", "report", f"{updated} reports", {"ids": ids})
        return Response({"updated": updated})

    @action(detail=True, methods=["get"])
    def context(self, request, pk=None):
        """Report hue message ke aas-paas ke 10-10 messages (sirf isi ke liye chat dikhti hai)."""
        report = self.get_object()
        if not report.message_id:
            return Response({"messages": []})
        message = report.message
        around = list(Message.objects.filter(conversation_id=message.conversation_id, id__lt=message.id).order_by("-id")[:10])[::-1]
        after = list(Message.objects.filter(conversation_id=message.conversation_id, id__gt=message.id).order_by("id")[:10])
        rows = [*around, message, *after]
        audit(request, "view_chat_context", report, f"report #{report.id}")
        return Response(
            {
                "messages": [
                    {"id": m.id, "sender": m.sender.username, "text": m.text, "created_at": m.created_at, "reported": m.id == message.id}
                    for m in rows
                ]
            }
        )

    @staticmethod
    def _close_same_target(report) -> None:
        """Ek hi post/message ki baaki khuli reports bhi band: admin ka faisla poore content par hai."""
        same = Report.objects.filter(status=Report.Status.OPEN)
        if report.post_id:
            same.filter(post_id=report.post_id).update(status=Report.Status.REVIEWED)
        elif report.message_id:
            same.filter(message_id=report.message_id).update(status=Report.Status.REVIEWED)

    @action(detail=True, methods=["post"])
    def resolve(self, request, pk=None):
        """action: hide_post | unhide_post | delete_post | delete_message | deactivate_user | dismiss"""
        report = self.get_object()
        what = request.data.get("action")
        if what == "hide_post" and report.post_id:
            Post.objects.filter(pk=report.post_id).update(is_hidden=True)
            notify(report.post.user, "social", "post_hidden", url="/", dedupe_key=f"post-hidden:{report.post_id}")
        elif what == "unhide_post" and report.post_id:
            Post.objects.filter(pk=report.post_id).update(is_hidden=False)
            notify(report.post.user, "social", "post_restored", url="/", dedupe_key=f"post-restored:{report.post_id}:{timezone.now():%Y%m%d%H%M}")
        elif what == "delete_post" and report.post_id:
            owner = report.post.user
            Post.objects.filter(pk=report.post_id).delete()  # report bhi saath me (cascade)
            notify(owner, "social", "post_removed", url="/")
            audit(request, "delete_post", "post", f"report #{pk}")
            return Response({"detail": "Post deleted."})
        elif what == "delete_message" and report.message_id:
            Message.objects.filter(pk=report.message_id).delete()
            audit(request, "delete_message", "message", f"report #{pk}")
            return Response({"detail": "Message deleted."})
        elif what == "deactivate_user":
            target = report.reported_user
            if target.is_superuser or target.id == request.user.id:
                raise ValidationError({"detail": "This user can't be disabled."})
            target.is_active = False
            target.save(update_fields=["is_active"])
            PushDevice.objects.filter(user=target).update(is_active=False)
        elif what != "dismiss":
            raise ValidationError({"action": "Galat action."})
        report.status = Report.Status.REVIEWED
        report.save(update_fields=["status"])
        self._close_same_target(report)
        audit(request, f"report_{what}", report, f"report #{report.id}")
        return Response(s.SocialReportSerializer(Report.objects.select_related("reporter__profile__persona", "reported_user__profile__persona", "post", "message").get(pk=report.pk)).data)


class CoachReportViewSet(AdminViewSet, mixins.ListModelMixin):
    queryset = CoachMessage.objects.filter(reported=True, role=CoachMessage.Role.COACH).select_related("user__profile__persona")
    serializer_class = s.CoachReportSerializer
    search_fields = ("text", "user__username")
    filter_fields = {"reviewed": "report_reviewed"}
    default_ordering = ("-id",)

    @action(detail=False, methods=["post"])
    def review(self, request):
        ids = request.data.get("ids") or []
        updated = CoachMessage.objects.filter(id__in=ids, reported=True).update(report_reviewed=True)
        audit(request, "review_coach_reports", "coachmessage", f"{updated} replies", {"ids": ids})
        return Response({"updated": updated})


class PostViewSet(AdminViewSet, mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.DestroyModelMixin):
    queryset = Post.objects.select_related("user__profile__persona")
    serializer_class = s.PostSerializer
    search_fields = ("text", "user__username")
    filter_fields = {"kind": "kind", "is_hidden": "is_hidden", "tag": "tag"}
    ordering_fields = ("created_at", "cheer_count", "report_count")
    default_ordering = ("-id",)

    def get_queryset(self):
        return super().get_queryset().annotate(cheer_count=Count("cheers", distinct=True), report_count=Count("reports", distinct=True))

    @action(detail=True, methods=["post"])
    def hide(self, request, pk=None):
        post = self.get_object()
        Post.objects.filter(pk=post.pk).update(is_hidden=True)
        notify(post.user, "social", "post_hidden", url="/", dedupe_key=f"post-hidden:{post.pk}")
        audit(request, "hide_post", post, post.text[:80])
        return Response({"detail": "Post hidden."})

    @action(detail=True, methods=["post"])
    def unhide(self, request, pk=None):
        post = self.get_object()
        Post.objects.filter(pk=post.pk).update(is_hidden=False)
        audit(request, "unhide_post", post, post.text[:80])
        return Response({"detail": "Post is visible again."})

    def perform_destroy(self, instance):
        owner = instance.user
        super().perform_destroy(instance)
        if instance.kind == Post.Kind.STORY:
            notify(owner, "social", "post_removed", url="/")


# ---------------- Competition ----------------


class LeagueViewSet(AdminViewSet, mixins.ListModelMixin, mixins.RetrieveModelMixin):
    queryset = League.objects.all()
    serializer_class = s.LeagueSerializer
    filter_fields = {"tier": "tier", "track": "track", "week_start": "week_start", "is_closed": "is_closed"}
    ordering_fields = ("week_start", "tier", "size", "total_points")
    default_ordering = ("-week_start", "tier", "id")

    def get_queryset(self):
        return super().get_queryset().annotate(size=Count("memberships"), total_points=Sum("memberships__weekly_points"))

    def retrieve(self, request, pk=None):
        league = self.get_queryset().get(pk=pk)
        members = league.memberships.select_related("user__profile__persona").order_by("-weekly_points", "joined_at")
        return Response({**s.LeagueSerializer(league).data, "members": s.MembershipSerializer(members, many=True).data})

    @action(detail=False, methods=["post"], url_path="close-pending")
    def close_pending(self, request):
        closed = close_pending_weeks()
        audit(request, "close_weeks", "league", f"{closed} leagues")
        return Response({"closed": closed})


class BadgeViewSet(AdminViewSet, mixins.ListModelMixin, mixins.CreateModelMixin, mixins.DestroyModelMixin):
    queryset = UserBadge.objects.select_related("user__profile__persona")
    serializer_class = s.BadgeSerializer
    search_fields = ("user__username", "code")
    filter_fields = {"code": "code"}
    default_ordering = ("-awarded_at",)

    def create(self, request, *args, **kwargs):
        code = request.data.get("code")
        user = User.objects.filter(username__iexact=str(request.data.get("username", "")).strip()).first()
        if code not in BADGES:
            raise ValidationError({"code": "Galat badge."})
        if user is None:
            raise ValidationError({"username": "User not found."})
        badge = award(user, code, meta={"by_admin": request.user.username})
        if badge is None:
            raise ValidationError({"code": "The user already has this badge."})
        from notifications.service import all_langs

        notify(user, "rewards", "badge_earned", {"emoji": BADGES[code]["emoji"], "badge": all_langs(lambda lang: badge_text(code, lang)[0])}, url="/profile")
        audit(request, "award_badge", user, f"{user.username}: {code}")
        return Response({"detail": "Badge given."}, status=status.HTTP_201_CREATED)


class ChallengeViewSet(AdminModelViewSet):
    queryset = Challenge.objects.all()
    serializer_class = s.ChallengeSerializer
    search_fields = ("slug",)
    filter_fields = {"is_active": "is_active"}
    default_ordering = ("order", "id")

    def get_queryset(self):
        return super().get_queryset().annotate(
            participants=Count("entries"), completed=Count("entries", filter=Q(entries__completed_on__isnull=False))
        )

    def destroy(self, request, *args, **kwargs):
        _require_superuser(request)
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["get"])
    def entries(self, request, pk=None):
        rows = ChallengeEntry.objects.filter(challenge_id=pk).select_related("user__profile__persona", "challenge").order_by("-check_in_count")[:200]
        return Response(s.ChallengeEntrySerializer(rows, many=True).data)


class OrganizationViewSet(AdminModelViewSet):
    queryset = Organization.objects.all()
    serializer_class = s.OrganizationSerializer
    search_fields = ("name", "city")
    filter_fields = {"kind": "kind", "verified": "verified"}
    ordering_fields = ("name", "member_count", "created_at")
    default_ordering = ("-verified", "name")

    def get_queryset(self):
        return super().get_queryset().annotate(member_count=Count("members"))

    @action(detail=True, methods=["post"])
    def merge(self, request, pk=None):
        """Duplicate naam (jaise "IIT Delhi" aur "iit delhi"): is org ke members doosre me, phir ye delete."""
        source = self.get_object()
        target = get_object_or_404(Organization, pk=request.data.get("into"))
        if target.pk == source.pk:
            raise ValidationError({"into": "Pick a different organization."})
        moved = Profile.objects.filter(organization=source).update(organization=target)
        audit(request, "merge_org", target, f"{source.name} -> {target.name} ({moved})")
        source.delete()
        return Response({"moved": moved})


class DuelViewSet(AdminViewSet, mixins.ListModelMixin):
    queryset = Duel.objects.select_related("challenger__profile__persona", "opponent__profile__persona", "winner__profile__persona")
    serializer_class = s.DuelSerializer
    search_fields = ("challenger__username", "opponent__username")
    filter_fields = {"status": "status"}
    default_ordering = ("-created_at",)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        duel = self.get_object()
        if duel.status not in (Duel.Status.PENDING, Duel.Status.ACTIVE):
            raise ValidationError({"detail": "Only pending or active duels can be cancelled."})
        duel.status = Duel.Status.CANCELLED
        duel.save(update_fields=["status"])
        audit(request, "cancel_duel", duel, f"#{duel.id}")
        return Response(s.DuelSerializer(duel).data)


class SquadViewSet(AdminViewSet, mixins.ListModelMixin, mixins.DestroyModelMixin):
    queryset = Squad.objects.prefetch_related("members__user__profile__persona")
    serializer_class = s.SquadSerializer
    search_fields = ("name", "code")
    default_ordering = ("-created_at",)

    @action(detail=True, methods=["post"], url_path="remove-member")
    def remove_member(self, request, pk=None):
        squad = self.get_object()
        deleted, _ = SquadMember.objects.filter(squad=squad, user_id=request.data.get("user_id")).delete()
        if not squad.members.exists():
            squad.delete()
        audit(request, "remove_squad_member", squad, f"user {request.data.get('user_id')}")
        return Response({"removed": deleted})


class SeasonViewSet(AdminViewSet, mixins.ListModelMixin):
    queryset = SeasonResult.objects.select_related("user__profile__persona")
    serializer_class = s.SeasonResultSerializer
    filter_fields = {"season": "season"}
    default_ordering = ("-season", "rank")

    @action(detail=False, methods=["post"], url_path="close-previous")
    def close_previous(self, request):
        close_previous_season(timezone.localdate())
        audit(request, "close_season", "season", "previous month")
        return Response({"detail": "Last month's season is closed (if it wasn't already)."})


class ProgramViewSet(AdminViewSet, mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.DestroyModelMixin):
    queryset = Program.objects.select_related("creator__profile__persona", "persona")
    serializer_class = s.ProgramSerializer
    search_fields = ("title", "creator__username")
    filter_fields = {"status": "status", "persona": "persona__slug"}
    default_ordering = ("-id",)

    def get_queryset(self):
        return super().get_queryset().annotate(enrolled=Count("journey"))

    def _set_status(self, request, value):
        program = self.get_object()
        if value == Program.Status.APPROVED:
            check = ProgramInput(data={"title": program.title, "description": program.description, "objectives": program.objectives})
            if not check.is_valid():
                raise ValidationError(check.errors)
        program.status = value
        program.save(update_fields=["status"])  # signal creator ko notification bhejta hai
        audit(request, f"program_{value}", program, program.title)
        return Response(s.ProgramSerializer(self.get_queryset().get(pk=program.pk)).data)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return self._set_status(request, Program.Status.APPROVED)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        return self._set_status(request, Program.Status.REJECTED)


class JourneyViewSet(AdminViewSet, mixins.ListModelMixin):
    queryset = Journey.objects.select_related("user__profile__persona", "persona")
    serializer_class = s.JourneySerializer
    search_fields = ("user__username", "title")
    filter_fields = {"active": "ended_at__isnull", "persona": "persona__slug"}
    default_ordering = ("-id",)

    def get_queryset(self):
        return super().get_queryset().annotate(milestones=Count("outcomes"))


class FocusSessionViewSet(AdminViewSet, mixins.ListModelMixin):
    queryset = FocusSession.objects.select_related("user__profile__persona")
    serializer_class = s.FocusSessionSerializer
    search_fields = ("user__username",)
    filter_fields = {"status": "status", "date": "date"}
    default_ordering = ("-started_at",)


class MissionViewSet(AdminViewSet, mixins.ListModelMixin):
    queryset = Mission.objects.select_related("user__profile__persona")
    serializer_class = s.MissionSerializer
    search_fields = ("user__username", "title")
    default_ordering = ("target_date",)


# ---------------- Notifications ----------------


class NotificationLogViewSet(AdminViewSet, mixins.ListModelMixin):
    queryset = Notification.objects.select_related("user__profile__persona")
    serializer_class = s.NotificationSerializer
    search_fields = ("user__username", "title", "kind")
    filter_fields = {"category": "category", "push_state": "push_state", "kind": "kind", "user": "user_id"}
    default_ordering = ("-id",)


class DeviceViewSet(AdminViewSet, mixins.ListModelMixin, mixins.DestroyModelMixin):
    queryset = PushDevice.objects.select_related("user__profile__persona")
    serializer_class = s.DeviceSerializer
    search_fields = ("user__username",)
    filter_fields = {"platform": "platform", "is_active": "is_active"}
    default_ordering = ("-last_seen_at",)


def audience_queryset(audience: dict):
    audience = audience or {}
    users = User.objects.filter(is_active=True).select_related("profile")
    if not audience.get("usernames"):
        # Sabko bhejte waqt adhoore onboarding wale nahi; naam se chune users (jaise apna test account) ko hamesha
        users = users.filter(profile__onboarding_complete=True)
    if audience.get("languages"):
        users = users.filter(profile__language__in=audience["languages"])
    if audience.get("personas"):
        users = users.filter(profile__persona__slug__in=audience["personas"])
    if audience.get("category"):
        users = users.filter(profile__persona__category=audience["category"])
    if audience.get("tiers"):
        users = users.filter(profile__league_tier__in=audience["tiers"])
    if audience.get("active_days"):
        since = timezone.localdate() - timedelta(days=int(audience["active_days"]))
        users = users.filter(profile__last_active_date__gte=since)
    if audience.get("inactive_days"):
        before = timezone.localdate() - timedelta(days=int(audience["inactive_days"]))
        users = users.filter(Q(profile__last_active_date__lt=before) | Q(profile__last_active_date__isnull=True))
    if audience.get("with_device"):
        users = users.filter(push_devices__is_active=True)
    if audience.get("usernames"):
        names = [n.strip() for n in str(audience["usernames"]).replace("\n", ",").split(",") if n.strip()]
        users = users.filter(username__in=names)
    return users.distinct()


class BroadcastViewSet(AdminViewSet, mixins.ListModelMixin, mixins.RetrieveModelMixin):
    queryset = Broadcast.objects.select_related("created_by")
    serializer_class = s.BroadcastSerializer
    default_ordering = ("-id",)

    def get_queryset(self):
        return super().get_queryset().annotate(
            sent=Count("notifications", filter=Q(notifications__push_state=Notification.Push.SENT)),
            failed=Count("notifications", filter=Q(notifications__push_state=Notification.Push.FAILED)),
            skipped=Count("notifications", filter=Q(notifications__push_state=Notification.Push.SKIPPED)),
            read=Count("notifications", filter=Q(notifications__read_at__isnull=False)),
        )

    @action(detail=False, methods=["post"])
    def preview(self, request):
        users = audience_queryset(request.data.get("audience") or {})
        return Response(
            {"recipients": users.count(), "with_device": users.filter(push_devices__is_active=True).distinct().count()}
        )

    def create(self, request, *args, **kwargs):
        data = s.BroadcastInput(data=request.data)
        data.is_valid(raise_exception=True)
        values = data.validated_data
        users = list(audience_queryset(values.get("audience") or {})[:50000])
        if not users:
            raise ValidationError({"audience": "No users match this audience."})
        titles = {k: v.strip() for k, v in values["title"].items() if v.strip()}
        bodies = {k: v.strip() for k, v in values["body"].items() if v.strip()}
        with transaction.atomic():
            broadcast = Broadcast.objects.create(
                created_by=request.user, title=titles, body=bodies, url=values.get("url", ""), audience=values.get("audience") or {}, recipients=len(users)
            )
            notify_many(users, "announcements", titles=titles, bodies=bodies, url=values.get("url", ""), broadcast=broadcast)
        audit(request, "broadcast", broadcast, next(iter(titles.values())), {"recipients": len(users)})
        return Response(s.BroadcastSerializer(self.get_queryset().get(pk=broadcast.pk)).data, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsStaff])
def notification_stats(request):
    since = timezone.now() - timedelta(days=7)
    rows = Notification.objects.filter(created_at__gte=since)
    return Response(
        {
            "by_state": list(rows.values("push_state").annotate(n=Count("id")).order_by("push_state")),
            "by_category": list(rows.values("category").annotate(n=Count("id")).order_by("-n")),
            "skip_reasons": list(rows.filter(push_state=Notification.Push.SKIPPED).values("push_error").annotate(n=Count("id")).order_by("-n")),
            "devices": list(PushDevice.objects.values("platform", "is_active").annotate(n=Count("id")).order_by("platform")),
            "ticket_errors": list(PushTicket.objects.filter(created_at__gte=since).exclude(error="").values("error").annotate(n=Count("id")).order_by("-n")),
            "receipt_errors": list(PushTicket.objects.filter(created_at__gte=since).exclude(receipt_error="").values("receipt_error").annotate(n=Count("id")).order_by("-n")),
        }
    )


@api_view(["POST"])
@permission_classes([IsSuperuser])
def run_tick(request):
    """Cron ka intezaar kiye bina: reminders, pending pushes aur receipts abhi chalao."""
    result = {"reminders": run_scheduled(), "pushed": dispatch_pending(), "receipts": check_receipts()}
    audit(request, "run_tick", "notifications", str(result))
    return Response(result)


# ---------------- Audit ----------------


class AuditViewSet(AdminViewSet, mixins.ListModelMixin):
    queryset = AdminAction.objects.select_related("admin")
    serializer_class = s.AdminActionSerializer
    search_fields = ("summary", "admin__username", "action", "target_type")
    filter_fields = {"action": "action", "target_type": "target_type"}
    default_ordering = ("-id",)
