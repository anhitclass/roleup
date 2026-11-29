from django.conf import settings
from django.db import models


class DailyPlan(models.Model):
    class Source(models.TextChoices):
        AI = "ai", "AI"
        TEMPLATE = "template", "Template"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="plans")
    date = models.DateField()
    persona = models.ForeignKey("personas.Persona", null=True, blank=True, on_delete=models.SET_NULL)
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.TEMPLATE)
    coach_message = models.CharField(max_length=400, blank=True)
    points_earned = models.PositiveIntegerField(default=0)
    perfect_bonus_awarded = models.BooleanField(default=False)
    bonus_points = models.PositiveIntegerField(default=0)
    regenerations = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date"]
        constraints = [
            models.UniqueConstraint(fields=["user", "date"], name="one_plan_per_user_per_day"),
        ]

    def __str__(self) -> str:
        return f"{self.user} {self.date}"


class Task(models.Model):
    class Pillar(models.TextChoices):
        BODY = "body", "Body"
        MIND = "mind", "Mind"
        SKILL = "skill", "Skill"
        DISCIPLINE = "discipline", "Discipline"

    class Proof(models.TextChoices):
        NONE = "none", "None"
        NOTE = "note", "Note"
        PHOTO = "photo", "Photo"
        STEPS = "steps", "Steps"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        DONE = "done", "Done"

    plan = models.ForeignKey(DailyPlan, on_delete=models.CASCADE, related_name="tasks")
    order = models.PositiveSmallIntegerField(default=0)
    time = models.TimeField()
    title = models.CharField(max_length=140)
    why = models.CharField(max_length=240, blank=True)
    pillar = models.CharField(max_length=12, choices=Pillar.choices)
    duration_min = models.PositiveSmallIntegerField(default=15)
    points = models.PositiveSmallIntegerField(default=10)
    # Phase 2 me proof verification aayega; abhi sirf store hota hai.
    proof = models.CharField(max_length=8, choices=Proof.choices, default=Proof.NONE)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.PENDING)
    completed_at = models.DateTimeField(null=True, blank=True)
    awarded_points = models.PositiveSmallIntegerField(default=0)
    was_late = models.BooleanField(default=False)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self) -> str:
        return self.title


class ContentReport(models.Model):
    """User ne AI (ya template) se bana koi task ya coach message report kiya. Google Play ki AI policy ke liye."""

    class Kind(models.TextChoices):
        COACH = "coach", "Coach message"
        TASK = "task", "Task"

    class Reason(models.TextChoices):
        HARMFUL = "harmful", "Unsafe or offensive"
        WRONG = "wrong", "Wrong or not useful"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        REVIEWED = "reviewed", "Reviewed"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="content_reports")
    plan = models.ForeignKey(DailyPlan, null=True, blank=True, on_delete=models.SET_NULL, related_name="reports")
    task = models.ForeignKey(Task, null=True, blank=True, on_delete=models.SET_NULL, related_name="reports")
    kind = models.CharField(max_length=8, choices=Kind.choices)
    reason = models.CharField(max_length=10, choices=Reason.choices)
    content = models.CharField(max_length=500)
    source = models.CharField(max_length=10, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
