import re

from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import serializers

from core.i18n import DEFAULT_LANG, persona_level_names, persona_text, tier_name, tr, track_name
from personas.models import Persona
from planner.services.levels import level_info

from .models import Profile, User

USERNAME_PATTERN = re.compile(r"^[\w.@+-]+$")
PASSWORD_CODES = {"password_too_short", "password_too_common", "password_entirely_numeric", "password_too_similar"}


class LangMixin:
    @property
    def lang(self) -> str:
        return self.context.get("lang", DEFAULT_LANG)


class RegisterSerializer(LangMixin, serializers.ModelSerializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True)
    age_confirmed = serializers.BooleanField(required=False, default=False)
    date_of_birth = serializers.DateField(required=False, allow_null=True)
    referral_code = serializers.CharField(required=False, allow_blank=True, write_only=True)

    class Meta:
        model = User
        fields = ["username", "email", "password", "age_confirmed", "date_of_birth", "referral_code"]
        extra_kwargs = {"email": {"required": False, "allow_blank": True}}

    def validate_username(self, value):
        value = value.strip()
        if not USERNAME_PATTERN.match(value):
            raise serializers.ValidationError(tr("username_invalid", self.lang))
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError(tr("username_taken", self.lang))
        return value

    def validate(self, attrs):
        dob = attrs.get("date_of_birth")
        if dob:
            today = timezone.localdate()
            age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
            if dob > today or age > 110:
                raise serializers.ValidationError({"date_of_birth": [tr("dob_invalid", self.lang)]})
            if age < 18:
                raise serializers.ValidationError({"date_of_birth": [tr("age_required", self.lang)]})
        elif not attrs.get("age_confirmed"):
            raise serializers.ValidationError({"age_confirmed": [tr("age_required", self.lang)]})
        code = (attrs.pop("referral_code", "") or "").strip().upper()
        if code:
            referrer = Profile.objects.filter(referral_code=code).select_related("user").first()
            if referrer is None:
                raise serializers.ValidationError({"referral_code": [tr("referral_invalid", self.lang)]})
            attrs["referrer"] = referrer.user
        candidate = User(username=attrs.get("username", ""), email=attrs.get("email", ""))
        try:
            password_validation.validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as exc:
            messages = [
                tr(error.code, self.lang) if error.code in PASSWORD_CODES else " ".join(error.messages)
                for error in exc.error_list
            ]
            raise serializers.ValidationError({"password": messages})
        return attrs

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data.get("email", ""),
            password=validated_data["password"],
            age_confirmed=True,
        )
        profile = user.profile
        profile.date_of_birth = validated_data.get("date_of_birth")
        profile.referred_by = validated_data.get("referrer")
        profile.save(update_fields=["date_of_birth", "referred_by"])
        if profile.referred_by:
            from notifications.service import notify

            notify(profile.referred_by, "rewards", "referral_joined", {"name": user.username}, url="/invite",
                   dedupe_key=f"ref-join:{user.id}")
        return user


class ProfileSerializer(LangMixin, serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    persona = serializers.SerializerMethodField()
    persona_slug = serializers.SlugRelatedField(
        source="persona",
        slug_field="slug",
        queryset=Persona.objects.filter(is_active=True),
        write_only=True,
        required=False,
    )
    streak = serializers.SerializerMethodField()
    level = serializers.SerializerMethodField()
    sleep_hours = serializers.SerializerMethodField()
    league_tier_name = serializers.SerializerMethodField()
    free_minutes = serializers.IntegerField(min_value=15, max_value=240, required=False)
    organization_name = serializers.SerializerMethodField()
    track = serializers.SerializerMethodField()
    track_name = serializers.SerializerMethodField()

    class Meta:
        model = Profile
        fields = [
            "username",
            "language",
            "persona",
            "persona_slug",
            "occupation",
            "busy_start",
            "busy_end",
            "wake_time",
            "sleep_time",
            "free_minutes",
            "fitness_level",
            "goal",
            "health_notes",
            "intensity",
            "onboarding_complete",
            "solo_mode",
            "share_achievements",
            "total_xp",
            "streak",
            "longest_streak",
            "streak_freezes",
            "league_tier",
            "league_tier_name",
            "level",
            "sleep_hours",
            "referral_code",
            "organization_name",
            "track",
            "track_name",
        ]
        read_only_fields = [
            "referral_code",
            "onboarding_complete",
            "total_xp",
            "longest_streak",
            "streak_freezes",
            "league_tier",
        ]

    def get_persona(self, obj):
        if not obj.persona:
            return None
        text = persona_text(obj.persona, self.lang)
        return {
            "slug": obj.persona.slug,
            "category": obj.persona.category,
            "name": text["name"],
            "emoji": obj.persona.emoji,
            "color": obj.persona.color,
            "coach_name": text["coach_name"],
            "level_names": text["level_names"],
        }

    def get_streak(self, obj):
        return obj.effective_streak(timezone.localdate())

    def get_level(self, obj):
        return level_info(obj.total_xp, persona_level_names(obj.persona, self.lang))

    def get_sleep_hours(self, obj):
        return round(obj.sleep_hours(), 1)

    def get_organization_name(self, obj):
        return obj.organization.name if obj.organization_id else None

    def get_track(self, obj):
        return obj.league_track()

    def get_track_name(self, obj):
        return track_name(obj.league_track(), self.lang)

    def get_league_tier_name(self, obj):
        return tier_name(obj.league_tier, self.lang)

    def validate(self, attrs):
        instance = self.instance
        busy_start = attrs.get("busy_start", getattr(instance, "busy_start", None))
        busy_end = attrs.get("busy_end", getattr(instance, "busy_end", None))
        if (busy_start is None) != (busy_end is None):
            raise serializers.ValidationError(tr("busy_both", self.lang))
        if busy_start is not None and busy_start == busy_end:
            raise serializers.ValidationError(tr("busy_same", self.lang))

        wake = attrs.get("wake_time", getattr(instance, "wake_time", None))
        sleep = attrs.get("sleep_time", getattr(instance, "sleep_time", None))
        if wake and sleep:
            sleep_minutes = ((wake.hour * 60 + wake.minute) - (sleep.hour * 60 + sleep.minute)) % 1440
            if not 240 <= sleep_minutes <= 720:
                raise serializers.ValidationError(tr("sleep_range", self.lang))
        return attrs


class OnboardingSerializer(ProfileSerializer):
    """Onboarding me ye sab fields zaroori hain."""

    persona_slug = serializers.SlugRelatedField(
        source="persona",
        slug_field="slug",
        queryset=Persona.objects.filter(is_active=True),
        write_only=True,
    )
    free_minutes = serializers.IntegerField(min_value=15, max_value=240)

    class Meta(ProfileSerializer.Meta):
        extra_kwargs = {
            "language": {"required": True},
            "occupation": {"required": True},
            "wake_time": {"required": True},
            "sleep_time": {"required": True},
            "fitness_level": {"required": True},
            "goal": {"required": True},
            "intensity": {"required": True},
        }
