"""
Push notifications (Expo) aur app ke andar ka Notifications inbox.

Har notification ek `Notification` row hai: wahi inbox me dikhta hai aur wahi push ki queue bhi hai.
Push `notifications/service.py` ka `notify()` banata hai; bhejna `notifications/push.py` karta hai.
"""
from django.conf import settings
from django.db import models

USER = settings.AUTH_USER_MODEL


class PushDevice(models.Model):
    """Ek phone ka Expo push token. Ek user ke kai phone ho sakte hain."""

    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="push_devices")
    token = models.CharField(max_length=255, unique=True)
    platform = models.CharField(max_length=10, blank=True)
    device_name = models.CharField(max_length=100, blank=True)
    app_version = models.CharField(max_length=40, blank=True)
    is_active = models.BooleanField(default=True)
    last_error = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-last_seen_at"]

    def __str__(self) -> str:
        return f"{self.user} {self.platform} {self.token[:24]}"


class NotificationPreference(models.Model):
    user = models.OneToOneField(USER, on_delete=models.CASCADE, related_name="notification_pref")
    # Jin categories ke push band hain (jaise ["chat", "tasks"])
    muted = models.JSONField(default=list, blank=True)
    # Sone ke time (sleep_time se wake_time) push nahi; notification inbox me rehta hai
    quiet_hours = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)


class Broadcast(models.Model):
    """Admin panel se sabko (ya chune hue users ko) bheji gayi announcement."""

    created_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    # {"hinglish": "...", "hi": "...", "en": "..."}; jo bhasha khaali ho wahan doosri bhasha ka text jaata hai
    title = models.JSONField(default=dict)
    body = models.JSONField(default=dict)
    url = models.CharField(max_length=200, blank=True)
    audience = models.JSONField(default=dict, blank=True)
    recipients = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]


class Notification(models.Model):
    class Push(models.TextChoices):
        PENDING = "pending", "Pending"
        SENDING = "sending", "Sending"
        SENT = "sent", "Sent"
        FAILED = "failed", "Failed"
        SKIPPED = "skipped", "Skipped"

    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="notifications")
    category = models.CharField(max_length=20, db_index=True)
    kind = models.CharField(max_length=40, blank=True)
    title = models.CharField(max_length=120)
    body = models.CharField(max_length=300, blank=True)
    # Tap karne par app ka kaunsa screen khule, jaise "/duels"
    url = models.CharField(max_length=200, blank=True)
    data = models.JSONField(default=dict, blank=True)
    in_inbox = models.BooleanField(default=True)
    read_at = models.DateTimeField(null=True, blank=True)
    # Ek hi cheez ka notification do baar na jaye (jaise "task:123")
    dedupe_key = models.CharField(max_length=120, null=True, blank=True, unique=True)
    push_state = models.CharField(max_length=10, choices=Push.choices, default=Push.PENDING)
    push_attempts = models.PositiveSmallIntegerField(default=0)
    push_error = models.CharField(max_length=200, blank=True)
    push_started_at = models.DateTimeField(null=True, blank=True)
    pushed_at = models.DateTimeField(null=True, blank=True)
    broadcast = models.ForeignKey(Broadcast, null=True, blank=True, on_delete=models.SET_NULL, related_name="notifications")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-id"]
        indexes = [
            models.Index(fields=["user", "in_inbox", "-id"], name="notif_inbox_idx"),
            models.Index(fields=["push_state", "id"], name="notif_push_queue_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.user} {self.category}: {self.title}"


class PushTicket(models.Model):
    """Expo ka jawab: har (notification, phone) ke liye ek ticket. Baad me receipt check hoti hai."""

    notification = models.ForeignKey(Notification, on_delete=models.CASCADE, related_name="tickets")
    device = models.ForeignKey(PushDevice, null=True, blank=True, on_delete=models.SET_NULL, related_name="tickets")
    ticket_id = models.CharField(max_length=80, blank=True, db_index=True)
    status = models.CharField(max_length=10)
    error = models.CharField(max_length=60, blank=True)
    message = models.CharField(max_length=200, blank=True)
    receipt_status = models.CharField(max_length=10, blank=True)
    receipt_error = models.CharField(max_length=60, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    checked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-id"]
