from django.contrib import admin

from .models import Broadcast, Notification, PushDevice, PushTicket


@admin.register(PushDevice)
class PushDeviceAdmin(admin.ModelAdmin):
    list_display = ["user", "platform", "is_active", "last_error", "last_seen_at"]
    list_filter = ["platform", "is_active"]
    search_fields = ["user__username", "token"]


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["created_at", "user", "category", "title", "push_state", "push_error", "read_at"]
    list_filter = ["category", "push_state", "in_inbox"]
    search_fields = ["user__username", "title", "dedupe_key"]


@admin.register(PushTicket)
class PushTicketAdmin(admin.ModelAdmin):
    list_display = ["created_at", "notification", "status", "error", "receipt_status", "receipt_error"]
    list_filter = ["status", "receipt_status", "receipt_error"]


@admin.register(Broadcast)
class BroadcastAdmin(admin.ModelAdmin):
    list_display = ["created_at", "created_by", "recipients", "url"]
