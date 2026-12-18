"""Admin API ke serializers: list ke liye halke, detail/edit ke liye poore."""
import re

from django.utils import timezone
from rest_framework import serializers

from accounts.models import Profile, User
from arena.models import Challenge, ChallengeEntry, CoachMessage, Duel, FocusSession, Mission, Organization, SeasonResult, Squad
from competition.models import League, LeagueMembership, UserBadge
from journeys.models import Journey, Program
from notifications.models import Broadcast, Notification, PushDevice
from personas.models import Persona
from planner.models import ContentReport, DailyPlan, Task
from planner.services.guardrails import PILLARS, PROOFS, is_unsafe
from planner.services.levels import level_info
from social.models import Post, Report

from .models import AdminAction

SLOTS = ("morning", "evening", "night", "any")
LANGS = ("hinglish", "hi", "en")


def persona_mini(persona):
    if not persona:
        return None
    return {"id": persona.id, "slug": persona.slug, "name": persona.name, "emoji": persona.emoji, "color": persona.color, "category": persona.category}


def user_mini(user):
    if not user:
        return None
    profile = getattr(user, "profile", None)
    persona = profile.persona if profile else None
    return {"id": user.id, "username": user.username, "persona_emoji": persona.emoji if persona else "🙂"}


# ---------------- Users ----------------


class UserListSerializer(serializers.ModelSerializer):
    persona = serializers.SerializerMethodField()
    language = serializers.CharField(source="profile.language", read_only=True)
    total_xp = serializers.IntegerField(source="profile.total_xp", read_only=True)
    streak = serializers.SerializerMethodField()
    league_tier = serializers.IntegerField(source="profile.league_tier", read_only=True)
    solo_mode = serializers.BooleanField(source="profile.solo_mode", read_only=True)
    onboarding_complete = serializers.BooleanField(source="profile.onboarding_complete", read_only=True)
    devices = serializers.IntegerField(read_only=True, default=0)
    level = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id", "username", "email", "date_joined", "last_login", "is_active", "is_staff", "is_superuser",
            "persona", "language", "total_xp", "streak", "league_tier", "solo_mode", "onboarding_complete", "devices", "level",
        ]

    def get_persona(self, obj):
        return persona_mini(obj.profile.persona)

    def get_streak(self, obj):
        return obj.profile.effective_streak(timezone.localdate())

    def get_level(self, obj):
        return level_info(obj.profile.total_xp)["number"]


class ProfileDetailSerializer(serializers.ModelSerializer):
    persona = serializers.SerializerMethodField()
    organization = serializers.SerializerMethodField()
    referred_by = serializers.SerializerMethodField()

    class Meta:
        model = Profile
        exclude = ["id", "user"]

    def get_persona(self, obj):
        return persona_mini(obj.persona)

    def get_organization(self, obj):
        return {"id": obj.organization_id, "name": obj.organization.name} if obj.organization_id else None

    def get_referred_by(self, obj):
        return {"id": obj.referred_by_id, "username": obj.referred_by.username} if obj.referred_by_id else None


class UserDetailSerializer(serializers.ModelSerializer):
    profile = ProfileDetailSerializer(read_only=True)
    streak = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "email", "date_joined", "last_login", "is_active", "is_staff", "is_superuser", "age_confirmed", "profile", "streak"]

    def get_streak(self, obj):
        return obj.profile.effective_streak(timezone.localdate())


class UserUpdateSerializer(serializers.Serializer):
    """User + profile ke wo fields jo admin badal sakta hai."""

    email = serializers.EmailField(required=False, allow_blank=True)
    is_active = serializers.BooleanField(required=False)
    is_staff = serializers.BooleanField(required=False)
    language = serializers.ChoiceField(choices=Profile.Language.choices, required=False)
    persona_slug = serializers.SlugRelatedField(slug_field="slug", queryset=Persona.objects.all(), required=False, allow_null=True)
    occupation = serializers.ChoiceField(choices=Profile.Occupation.choices, required=False)
    goal = serializers.ChoiceField(choices=Profile.Goal.choices, required=False)
    intensity = serializers.ChoiceField(choices=Profile.Intensity.choices, required=False)
    fitness_level = serializers.ChoiceField(choices=Profile.Fitness.choices, required=False)
    free_minutes = serializers.IntegerField(min_value=15, max_value=240, required=False)
    wake_time = serializers.TimeField(required=False)
    sleep_time = serializers.TimeField(required=False)
    busy_start = serializers.TimeField(required=False, allow_null=True)
    busy_end = serializers.TimeField(required=False, allow_null=True)
    health_notes = serializers.CharField(max_length=300, required=False, allow_blank=True)
    total_xp = serializers.IntegerField(min_value=0, max_value=10_000_000, required=False)
    current_streak = serializers.IntegerField(min_value=0, max_value=100_000, required=False)
    longest_streak = serializers.IntegerField(min_value=0, max_value=100_000, required=False)
    streak_freezes = serializers.IntegerField(min_value=0, max_value=10, required=False)
    league_tier = serializers.IntegerField(min_value=0, max_value=5, required=False)
    solo_mode = serializers.BooleanField(required=False)
    share_achievements = serializers.BooleanField(required=False)

    USER_FIELDS = ("email", "is_active", "is_staff")


# ---------------- Personas ----------------


class PersonaSerializer(serializers.ModelSerializer):
    users = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Persona
        fields = [
            "id", "slug", "category", "name", "emoji", "color", "tagline", "description", "coach_name", "coach_lines",
            "pillar_focus", "level_names", "task_library", "ai_brief", "translations", "creator_name", "creator_bio",
            "order", "is_active", "users",
        ]

    def validate_color(self, value):
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", value or ""):
            raise serializers.ValidationError("Color #RRGGBB format me do, jaise #1E7A4C.")
        return value

    def validate_pillar_focus(self, value):
        if not isinstance(value, dict) or not value:
            raise serializers.ValidationError("Give at least one pillar a weight.")
        for key, weight in value.items():
            if key not in PILLARS:
                raise serializers.ValidationError(f"Galat pillar: {key}")
            if not isinstance(weight, (int, float)) or weight < 0:
                raise serializers.ValidationError(f"The weight for {key} must be a number of 0 or more.")
        return value

    def validate_level_names(self, value):
        if not isinstance(value, list) or len(value) != 5 or not all(isinstance(v, str) and v.strip() for v in value):
            raise serializers.ValidationError("Exactly 5 level names are required.")
        return value

    def validate_coach_lines(self, value):
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            raise serializers.ValidationError("Coach lines must be a list of text.")
        lines = [line.strip() for line in value if line.strip()]
        if any(is_unsafe(line) for line in lines):
            raise serializers.ValidationError("Coach lines can't contain unsafe words (like diet, fasting or supplements).")
        return lines

    def validate_task_library(self, value):
        if not isinstance(value, list) or len(value) < 3:
            raise serializers.ValidationError("At least 3 tasks are required.")
        keys = set()
        for index, task in enumerate(value, start=1):
            where = f"Task {index}"
            if not isinstance(task, dict):
                raise serializers.ValidationError(f"{where}: galat format.")
            key = str(task.get("key", "")).strip()
            if not re.fullmatch(r"[a-z0-9_]{2,40}", key) or key in keys:
                raise serializers.ValidationError(f"{where}: the key must use lowercase letters, numbers or _ and be unique.")
            keys.add(key)
            if not str(task.get("title", "")).strip():
                raise serializers.ValidationError(f"{where}: the title is empty.")
            if task.get("pillar") not in PILLARS:
                raise serializers.ValidationError(f"{where}: pillar must be one of {', '.join(PILLARS)}.")
            if task.get("slot", "any") not in SLOTS:
                raise serializers.ValidationError(f"{where}: slot must be one of {', '.join(SLOTS)}.")
            if task.get("proof", "none") not in PROOFS:
                raise serializers.ValidationError(f"{where}: proof must be one of {', '.join(PROOFS)}.")
            if not isinstance(task.get("duration"), int) or not 5 <= task["duration"] <= 120:
                raise serializers.ValidationError(f"{where}: duration must be 5 to 120 minutes.")
            if not isinstance(task.get("points"), int) or not 5 <= task["points"] <= 30:
                raise serializers.ValidationError(f"{where}: points must be 5 to 30.")
            if is_unsafe(f"{task.get('title', '')} {task.get('why', '')}"):
                raise serializers.ValidationError(f"{where}: unsafe words (like diet, fasting or supplements) aren't allowed.")
        return value

    def validate_translations(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("Translations must be an object.")
        for lang, data in value.items():
            if lang not in ("en", "hi") or not isinstance(data, dict):
                raise serializers.ValidationError("Only 'en' and 'hi' translations are allowed.")
            tasks = data.get("tasks", {})
            if not isinstance(tasks, dict):
                raise serializers.ValidationError(f"{lang}: tasks must be an object.")
            for key, pair in tasks.items():
                if not isinstance(pair, list) or len(pair) != 2:
                    raise serializers.ValidationError(f"{lang}.{key}: [title, why] do.")
                if is_unsafe(" ".join(map(str, pair))):
                    raise serializers.ValidationError(f"{lang}.{key}: unsafe words aren't allowed.")
        return value

    def validate(self, attrs):
        library = attrs.get("task_library", getattr(self.instance, "task_library", []))
        translations = attrs.get("translations", getattr(self.instance, "translations", {}))
        keys = {task.get("key") for task in library}
        for lang, data in (translations or {}).items():
            extra = set((data or {}).get("tasks", {})) - keys
            if extra:
                raise serializers.ValidationError({"translations": f"{lang}: these task keys are not in the library: {', '.join(sorted(extra))}"})
        return attrs


# ---------------- Plans ----------------


class TaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ["id", "order", "time", "title", "why", "pillar", "duration_min", "points", "proof", "status", "completed_at", "awarded_points", "was_late"]


class PlanSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()
    persona = serializers.SerializerMethodField()
    task_count = serializers.IntegerField(read_only=True, default=0)
    done_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = DailyPlan
        fields = ["id", "user", "date", "persona", "source", "coach_message", "points_earned", "bonus_points", "regenerations", "created_at", "task_count", "done_count"]

    def get_user(self, obj):
        return user_mini(obj.user)

    def get_persona(self, obj):
        return persona_mini(obj.persona)


class PlanDetailSerializer(PlanSerializer):
    tasks = TaskSerializer(many=True, read_only=True)

    class Meta(PlanSerializer.Meta):
        fields = [*PlanSerializer.Meta.fields, "tasks"]


# ---------------- Moderation ----------------


class ContentReportSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()

    class Meta:
        model = ContentReport
        fields = ["id", "user", "kind", "reason", "content", "source", "status", "created_at", "plan_id", "task_id"]

    def get_user(self, obj):
        return user_mini(obj.user)


class SocialReportSerializer(serializers.ModelSerializer):
    reporter = serializers.SerializerMethodField()
    reported_user = serializers.SerializerMethodField()
    post = serializers.SerializerMethodField()
    message = serializers.SerializerMethodField()
    reports_on_target = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Report
        fields = ["id", "reporter", "reported_user", "reason", "content", "status", "created_at", "post", "message", "reports_on_target"]

    def get_reporter(self, obj):
        return user_mini(obj.reporter)

    def get_reported_user(self, obj):
        user = obj.reported_user
        return {**user_mini(user), "is_active": user.is_active}

    def get_post(self, obj):
        post = obj.post
        return {"id": post.id, "text": post.text, "is_hidden": post.is_hidden, "kind": post.kind} if post else None

    def get_message(self, obj):
        message = obj.message
        return {"id": message.id, "text": message.text, "conversation_id": message.conversation_id} if message else None


class CoachReportSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()
    question = serializers.SerializerMethodField()

    class Meta:
        model = CoachMessage
        fields = ["id", "user", "text", "question", "report_reviewed", "created_at"]

    def get_user(self, obj):
        return user_mini(obj.user)

    def get_question(self, obj):
        before = CoachMessage.objects.filter(user_id=obj.user_id, id__lt=obj.id, role=CoachMessage.Role.USER).order_by("-id").first()
        return before.text if before else ""


class PostSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()
    cheers = serializers.IntegerField(source="cheer_count", read_only=True, default=0)
    reports = serializers.IntegerField(source="report_count", read_only=True, default=0)

    class Meta:
        model = Post
        fields = ["id", "user", "kind", "tag", "text", "meta", "is_hidden", "created_at", "cheers", "reports"]

    def get_user(self, obj):
        return user_mini(obj.user)


# ---------------- Competition ----------------


class LeagueSerializer(serializers.ModelSerializer):
    size = serializers.IntegerField(read_only=True, default=0)
    total_points = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = League
        fields = ["id", "tier", "track", "week_start", "is_closed", "created_at", "size", "total_points"]


class MembershipSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()

    class Meta:
        model = LeagueMembership
        fields = ["id", "user", "weekly_points", "final_rank", "result", "joined_at"]

    def get_user(self, obj):
        return user_mini(obj.user)


class BadgeSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()

    class Meta:
        model = UserBadge
        fields = ["id", "user", "code", "awarded_at", "meta"]

    def get_user(self, obj):
        return user_mini(obj.user)


class ChallengeSerializer(serializers.ModelSerializer):
    participants = serializers.IntegerField(read_only=True, default=0)
    completed = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Challenge
        fields = ["id", "slug", "emoji", "days", "texts", "order", "is_active", "participants", "completed"]

    def validate_days(self, value):
        if not 3 <= value <= 90:
            raise serializers.ValidationError("Days must be between 3 and 90.")
        return value

    def validate_texts(self, value):
        if not isinstance(value, dict) or not any((value.get(lang) or {}).get("title") for lang in LANGS):
            raise serializers.ValidationError("Give a title in at least one language (hinglish, hi or en).")
        for lang, data in value.items():
            if lang not in LANGS or not isinstance(data, dict):
                raise serializers.ValidationError("Languages must be hinglish, hi or en, each with a title, description and task.")
        return value


class ChallengeEntrySerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()
    challenge = serializers.SlugRelatedField(slug_field="slug", read_only=True)

    class Meta:
        model = ChallengeEntry
        fields = ["id", "user", "challenge", "joined_on", "check_in_count", "last_check_in", "completed_on"]

    def get_user(self, obj):
        return user_mini(obj.user)


class OrganizationSerializer(serializers.ModelSerializer):
    members = serializers.IntegerField(source="member_count", read_only=True, default=0)

    class Meta:
        model = Organization
        fields = ["id", "name", "kind", "city", "verified", "created_at", "members"]


class DuelSerializer(serializers.ModelSerializer):
    challenger = serializers.SerializerMethodField()
    opponent = serializers.SerializerMethodField()
    winner = serializers.SerializerMethodField()

    class Meta:
        model = Duel
        fields = ["id", "challenger", "opponent", "status", "start_date", "end_date", "winner", "challenger_score", "opponent_score", "created_at"]

    def get_challenger(self, obj):
        return user_mini(obj.challenger)

    def get_opponent(self, obj):
        return user_mini(obj.opponent)

    def get_winner(self, obj):
        return user_mini(obj.winner) if obj.winner_id else None


class SquadSerializer(serializers.ModelSerializer):
    members = serializers.SerializerMethodField()

    class Meta:
        model = Squad
        fields = ["id", "name", "code", "created_at", "members"]

    def get_members(self, obj):
        return [{**user_mini(m.user), "joined_at": m.joined_at} for m in obj.members.all()]


class SeasonResultSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()

    class Meta:
        model = SeasonResult
        fields = ["id", "season", "user", "rank", "points", "created_at"]

    def get_user(self, obj):
        return user_mini(obj.user)


class ProgramSerializer(serializers.ModelSerializer):
    creator = serializers.SerializerMethodField()
    persona = serializers.SerializerMethodField()
    enrolled = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Program
        fields = ["id", "creator", "persona", "title", "description", "objectives", "status", "created_at", "enrolled"]

    def get_creator(self, obj):
        return user_mini(obj.creator)

    def get_persona(self, obj):
        return persona_mini(obj.persona)


class JourneySerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()
    persona = serializers.SerializerMethodField()
    milestones = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Journey
        fields = ["id", "user", "persona", "title", "started_on", "ended_at", "is_creator_program", "program_id", "milestones"]

    def get_user(self, obj):
        return user_mini(obj.user)

    def get_persona(self, obj):
        return persona_mini(obj.persona)


class FocusSessionSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()

    class Meta:
        model = FocusSession
        fields = ["id", "user", "date", "planned_minutes", "focused_minutes", "points", "status", "started_at", "ended_at"]

    def get_user(self, obj):
        return user_mini(obj.user)


class MissionSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()

    class Meta:
        model = Mission
        fields = ["id", "user", "title", "target_date", "created_at"]

    def get_user(self, obj):
        return user_mini(obj.user)


# ---------------- Notifications ----------------


class NotificationSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = ["id", "user", "category", "kind", "title", "body", "url", "in_inbox", "read_at", "push_state", "push_error", "push_attempts", "pushed_at", "created_at"]

    def get_user(self, obj):
        return user_mini(obj.user)


class DeviceSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()
    token_preview = serializers.SerializerMethodField()

    class Meta:
        model = PushDevice
        fields = ["id", "user", "platform", "app_version", "is_active", "last_error", "created_at", "last_seen_at", "token_preview"]

    def get_user(self, obj):
        return user_mini(obj.user)

    def get_token_preview(self, obj):
        return f"{obj.token[:22]}…" if len(obj.token) > 22 else obj.token


class BroadcastSerializer(serializers.ModelSerializer):
    created_by = serializers.SerializerMethodField()
    sent = serializers.IntegerField(read_only=True, default=0)
    failed = serializers.IntegerField(read_only=True, default=0)
    skipped = serializers.IntegerField(read_only=True, default=0)
    read = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Broadcast
        fields = ["id", "created_by", "title", "body", "url", "audience", "recipients", "created_at", "sent", "failed", "skipped", "read"]

    def get_created_by(self, obj):
        return obj.created_by.username if obj.created_by_id else None


class BroadcastInput(serializers.Serializer):
    title = serializers.DictField(child=serializers.CharField(max_length=120, allow_blank=True))
    body = serializers.DictField(child=serializers.CharField(max_length=300, allow_blank=True))
    url = serializers.CharField(max_length=200, required=False, allow_blank=True)
    audience = serializers.DictField(required=False)

    def validate(self, attrs):
        if not any(v.strip() for v in attrs["title"].values()):
            raise serializers.ValidationError({"title": "Give a title in at least one language."})
        url = attrs.get("url", "")
        if url and (not url.startswith("/") or url.startswith("//")):
            raise serializers.ValidationError({"url": "The app screen must start with '/', like /today."})
        return attrs


class AdminActionSerializer(serializers.ModelSerializer):
    admin = serializers.SerializerMethodField()

    class Meta:
        model = AdminAction
        fields = ["id", "admin", "action", "target_type", "target_id", "summary", "data", "created_at"]

    def get_admin(self, obj):
        return obj.admin.username if obj.admin_id else None
