from django.contrib import admin

from .models import ContentReport, DailyPlan, Task


class TaskInline(admin.TabularInline):
    model = Task
    extra = 0
    fields = ["time", "title", "pillar", "points", "status", "awarded_points", "was_late"]


@admin.register(DailyPlan)
class DailyPlanAdmin(admin.ModelAdmin):
    list_display = ["user", "date", "source", "points_earned", "perfect_bonus_awarded"]
    list_filter = ["source", "date"]
    search_fields = ["user__username"]
    inlines = [TaskInline]


@admin.register(ContentReport)
class ContentReportAdmin(admin.ModelAdmin):
    list_display = ["created_at", "user", "kind", "reason", "source", "status", "short_content"]
    list_filter = ["status", "reason", "kind", "source"]
    search_fields = ["content", "user__username"]
    actions = ["mark_reviewed"]

    @admin.display(description="Content")
    def short_content(self, obj):
        return obj.content[:80]

    @admin.action(description="Reviewed mark karo")
    def mark_reviewed(self, request, queryset):
        queryset.update(status=ContentReport.Status.REVIEWED)
