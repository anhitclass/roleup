"""
Competition aur growth features: Focus timer, 1v1 Duel, Squad, Season, 21 din ke Challenges,
College/Company leagues, Mission countdown aur AI coach chat.
"""
from django.conf import settings
from django.db import models

USER = settings.AUTH_USER_MODEL


class Organization(models.Model):
    class Kind(models.TextChoices):
        COLLEGE = "college", "College"
        COMPANY = "company", "Company"

    name = models.CharField(max_length=80)
    kind = models.CharField(max_length=8, choices=Kind.choices)
    city = models.CharField(max_length=60, blank=True)
    verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class FocusSession(models.Model):
    class Status(models.TextChoices):
        RUNNING = "running", "Running"
        COMPLETED = "completed", "Completed"
        ABANDONED = "abandoned", "Abandoned"

    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="focus_sessions")
    date = models.DateField()
    planned_minutes = models.PositiveSmallIntegerField()
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField(null=True, blank=True)
    focused_minutes = models.PositiveSmallIntegerField(default=0)
    points = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.RUNNING)

    class Meta:
        ordering = ["-started_at"]


class Duel(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACTIVE = "active", "Active"
        DECLINED = "declined", "Declined"
        CANCELLED = "cancelled", "Cancelled"
        FINISHED = "finished", "Finished"

    challenger = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="duels_sent")
    opponent = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="duels_received")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    winner = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    challenger_score = models.PositiveIntegerField(default=0)
    opponent_score = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class Squad(models.Model):
    name = models.CharField(max_length=30)
    code = models.CharField(max_length=8, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return self.name


class SquadMember(models.Model):
    squad = models.ForeignKey(Squad, on_delete=models.CASCADE, related_name="members")
    user = models.OneToOneField(USER, on_delete=models.CASCADE, related_name="squad_membership")
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["joined_at"]


class SeasonResult(models.Model):
    season = models.CharField(max_length=7)  # "2026-11"
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="season_results")
    rank = models.PositiveSmallIntegerField()
    points = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-season", "rank"]
        constraints = [models.UniqueConstraint(fields=["season", "user"], name="one_result_per_season")]


class Challenge(models.Model):
    slug = models.SlugField(unique=True)
    emoji = models.CharField(max_length=8)
    days = models.PositiveSmallIntegerField(default=21)
    texts = models.JSONField(default=dict)  # {lang: {"title", "description", "task"}}
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self) -> str:
        return self.slug


class ChallengeEntry(models.Model):
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name="entries")
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="challenge_entries")
    joined_on = models.DateField()
    check_in_count = models.PositiveSmallIntegerField(default=0)
    last_check_in = models.DateField(null=True, blank=True)
    completed_on = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["challenge", "user"], name="one_entry_per_challenge")]


class Mission(models.Model):
    user = models.OneToOneField(USER, on_delete=models.CASCADE, related_name="mission")
    title = models.CharField(max_length=60)
    target_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)


class CoachMessage(models.Model):
    class Role(models.TextChoices):
        USER = "user", "User"
        COACH = "coach", "Coach"

    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="coach_messages")
    role = models.CharField(max_length=5, choices=Role.choices)
    text = models.CharField(max_length=1000)
    reported = models.BooleanField(default=False)
    # Admin ne report dekh li (admin panel ke Moderation me)
    report_reviewed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
