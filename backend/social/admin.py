from django.contrib import admin

from .models import Block, Conversation, Message, Post, Report


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "kind", "tag", "short_text", "is_hidden", "created_at"]
    list_filter = ["kind", "is_hidden", "tag"]
    search_fields = ["text", "user__username"]
    actions = ["hide", "unhide"]

    @admin.display(description="Text")
    def short_text(self, obj):
        return (obj.text or str(obj.meta))[:80]

    @admin.action(description="Feed se chhupao")
    def hide(self, request, queryset):
        queryset.update(is_hidden=True)

    @admin.action(description="Feed par wapas dikhao")
    def unhide(self, request, queryset):
        queryset.update(is_hidden=False)


@admin.register(Report)
class SocialReportAdmin(admin.ModelAdmin):
    list_display = ["created_at", "reporter", "reported_user", "reason", "status", "short_content"]
    list_filter = ["status", "reason"]
    search_fields = ["content", "reported_user__username"]
    actions = ["mark_reviewed"]

    @admin.display(description="Content")
    def short_content(self, obj):
        return obj.content[:80]

    @admin.action(description="Reviewed mark karo")
    def mark_reviewed(self, request, queryset):
        queryset.update(status=Report.Status.REVIEWED)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ["id", "conversation", "sender", "text", "created_at"]
    search_fields = ["text", "sender__username"]


admin.site.register(Conversation)
admin.site.register(Block)
