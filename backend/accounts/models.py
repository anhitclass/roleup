from datetime import date, time

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model, taaki baad me fields add karna aasaan rahe."""

    age_confirmed = models.BooleanField(default=False)


class Profile(models.Model):
    class Language(models.TextChoices):
        HINGLISH = "hinglish", "Hinglish"
        HINDI = "hi", "Hindi"
        ENGLISH = "en", "English"

    class Occupation(models.TextChoices):
        STUDENT = "student", "Student"
        JOB = "job", "Job"
        BUSINESS = "business", "Business"
        OTHER = "other", "Other"

    class Fitness(models.TextChoices):
        BEGINNER = "beginner", "Beginner"
        ACTIVE = "active", "Somewhat active"
        REGULAR = "regular", "Regular"

    class Goal(models.TextChoices):
        FITNESS = "fitness", "Fitness"
        EXAM = "exam", "Exam"
        DISCIPLINE = "discipline", "Discipline"
        CAREER = "career", "Career skill"

    class Intensity(models.TextChoices):
        EASY = "easy", "Easy"
        NORMAL = "normal", "Normal"
        PRO = "pro", "Pro"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    language = models.CharField(max_length=10, choices=Language.choices, default=Language.HINGLISH)
    persona = models.ForeignKey(
        "personas.Persona", null=True, blank=True, on_delete=models.SET_NULL, related_name="profiles"
    )

    # Onboarding ke jawab
    occupation = models.CharField(max_length=10, choices=Occupation.choices, default=Occupation.STUDENT)
    busy_start = models.TimeField(null=True, blank=True)
    busy_end = models.TimeField(null=True, blank=True)
    wake_time = models.TimeField(default=time(6, 30))
    sleep_time = models.TimeField(default=time(22, 30))
    free_minutes = models.PositiveIntegerField(default=60)
    fitness_level = models.CharField(max_length=10, choices=Fitness.choices, default=Fitness.BEGINNER)
    goal = models.CharField(max_length=12, choices=Goal.choices, default=Goal.DISCIPLINE)
    health_notes = models.CharField(max_length=300, blank=True)
    intensity = models.CharField(max_length=10, choices=Intensity.choices, default=Intensity.NORMAL)

    onboarding_complete = models.BooleanField(default=False)
    solo_mode = models.BooleanField(default=False)
    # Streak, level-up aur weekly jeet apne aap Home feed par share hon
    share_achievements = models.BooleanField(default=True)
    date_of_birth = models.DateField(null=True, blank=True)

    # Referral: dost isi code se signup kare toh dono ko reward
    referral_code = models.CharField(max_length=12, unique=True, null=True, blank=True)
    referred_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="referrals")
    referral_rewarded = models.BooleanField(default=False)

    # College ya company league
    organization = models.ForeignKey(
        "arena.Organization", null=True, blank=True, on_delete=models.SET_NULL, related_name="members"
    )

    # Progress
    total_xp = models.PositiveIntegerField(default=0)
    current_streak = models.PositiveIntegerField(default=0)
    longest_streak = models.PositiveIntegerField(default=0)
    last_active_date = models.DateField(null=True, blank=True)
    streak_freezes = models.PositiveSmallIntegerField(default=1)
    league_tier = models.PositiveSmallIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Profile({self.user.username})"

    def sleep_hours(self) -> float:
        wake = self.wake_time.hour * 60 + self.wake_time.minute
        sleep = self.sleep_time.hour * 60 + self.sleep_time.minute
        return ((wake - sleep) % 1440) / 60

    def league_track(self) -> str:
        """Goal wali league: same tarah ke log aapas me mukabla karein."""
        if self.goal == self.Goal.EXAM:
            return "aspirant"
        if self.goal == self.Goal.FITNESS:
            return "fitness"
        if self.occupation == self.Occupation.STUDENT:
            return "student"
        return "professional"

    def effective_streak(self, today: date) -> int:
        """Aaj ke hisaab se streak (agar toot chuka hai toh 0)."""
        if not self.last_active_date:
            return 0
        gap = (today - self.last_active_date).days
        if gap <= 1:
            return self.current_streak
        if gap == 2 and self.streak_freezes > 0:
            return self.current_streak
        return 0
