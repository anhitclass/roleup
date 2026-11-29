from django.conf import settings
from django.db import models

TIER_NAMES = ["Bronze", "Silver", "Gold", "Platinum", "Diamond", "Legend League"]
MAX_TIER = len(TIER_NAMES) - 1
LEAGUE_SIZE = 30
MOVE_COUNT_MAX = 5  # top 5 promote, bottom 5 demote (bade group me)


class League(models.Model):
    """Ek hafte ka ~30 logon ka group, same tier ke log."""

    tier = models.PositiveSmallIntegerField(default=0)
    # Goal wali league: student / aspirant / professional / fitness
    track = models.CharField(max_length=12, blank=True, default="")
    week_start = models.DateField(db_index=True)  # Monday
    is_closed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-week_start", "tier", "id"]

    def __str__(self) -> str:
        return f"{TIER_NAMES[self.tier]} #{self.pk} ({self.week_start})"

    @property
    def tier_name(self) -> str:
        return TIER_NAMES[min(self.tier, MAX_TIER)]


class LeagueMembership(models.Model):
    class Result(models.TextChoices):
        PROMOTED = "promoted", "Promoted"
        DEMOTED = "demoted", "Demoted"
        STAYED = "stayed", "Stayed"

    league = models.ForeignKey(League, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="league_memberships")
    week_start = models.DateField()
    weekly_points = models.PositiveIntegerField(default=0)
    final_rank = models.PositiveSmallIntegerField(null=True, blank=True)
    result = models.CharField(max_length=10, choices=Result.choices, blank=True)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "week_start"], name="one_league_per_user_per_week"),
        ]
        ordering = ["-weekly_points", "joined_at"]


class UserBadge(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="badges")
    code = models.CharField(max_length=40)
    awarded_at = models.DateTimeField(auto_now_add=True)
    meta = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-awarded_at"]
