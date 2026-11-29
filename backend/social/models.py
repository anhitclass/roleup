from django.conf import settings
from django.db import models


class Post(models.Model):
    """Home feed ki post: user ki success story, ya app ki banayi achievement post."""

    class Kind(models.TextChoices):
        STORY = "story", "Story"
        ACHIEVEMENT = "achievement", "Achievement"

    class Tag(models.TextChoices):
        WIN = "win", "Big win"
        STUDY = "study", "Studies"
        FITNESS = "fitness", "Fitness"
        CAREER = "career", "Career"
        OTHER = "other", "Other"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="posts")
    kind = models.CharField(max_length=12, choices=Kind.choices)
    tag = models.CharField(max_length=10, choices=Tag.choices, default=Tag.WIN)
    text = models.CharField(max_length=500, blank=True)
    meta = models.JSONField(default=dict, blank=True)  # achievement: {"type": "badge", "code": ...} ya {"type": "level", ...}
    is_hidden = models.BooleanField(default=False)  # kai reports par apne aap chhup jaati hai
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self) -> str:
        return f"{self.user} {self.kind} #{self.pk}"


class Cheer(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="cheers")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cheers")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["post", "user"], name="one_cheer_per_user_per_post")]


class Block(models.Model):
    blocker = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="blocking")
    blocked = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="blocked_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["blocker", "blocked"], name="unique_block")]


class Conversation(models.Model):
    """Do competitors ki chat. user_a ki id hamesha user_b se chhoti."""

    user_a = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    user_b = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    a_last_read = models.PositiveBigIntegerField(default=0)
    b_last_read = models.PositiveBigIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user_a", "user_b"], name="one_conversation_per_pair")]

    def other(self, user):
        return self.user_b if user.id == self.user_a_id else self.user_a

    def includes(self, user) -> bool:
        return user.id in (self.user_a_id, self.user_b_id)


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    text = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]


class Report(models.Model):
    """Feed post ya chat message ki report. Admin panel me review hoti hai."""

    class Reason(models.TextChoices):
        HARMFUL = "harmful", "Unsafe or offensive"
        SPAM = "spam", "Spam or fake"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        REVIEWED = "reviewed", "Reviewed"

    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="social_reports")
    reported_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reports_against")
    post = models.ForeignKey(Post, null=True, blank=True, on_delete=models.CASCADE, related_name="reports")
    message = models.ForeignKey(Message, null=True, blank=True, on_delete=models.CASCADE, related_name="reports")
    reason = models.CharField(max_length=10, choices=Reason.choices)
    content = models.CharField(max_length=500, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
