from django.contrib import admin

from .models import League, LeagueMembership, UserBadge


class MembershipInline(admin.TabularInline):
    model = LeagueMembership
    extra = 0
    fields = ["user", "weekly_points", "final_rank", "result"]
    readonly_fields = ["user"]


@admin.register(League)
class LeagueAdmin(admin.ModelAdmin):
    list_display = ["id", "tier", "week_start", "is_closed", "created_at"]
    list_filter = ["tier", "is_closed", "week_start"]
    inlines = [MembershipInline]


@admin.register(UserBadge)
class UserBadgeAdmin(admin.ModelAdmin):
    list_display = ["user", "code", "awarded_at"]
    list_filter = ["code"]
