from django.contrib import admin

from .models import Challenge, ChallengeEntry, CoachMessage, Duel, FocusSession, Mission, Organization, SeasonResult, Squad, SquadMember


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ["name", "kind", "city", "verified", "created_at"]
    list_filter = ["kind", "verified"]
    list_editable = ["verified"]
    search_fields = ["name", "city"]


class SquadMemberInline(admin.TabularInline):
    model = SquadMember
    extra = 0


@admin.register(Squad)
class SquadAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "created_at"]
    search_fields = ["name", "code"]
    inlines = [SquadMemberInline]


@admin.register(Duel)
class DuelAdmin(admin.ModelAdmin):
    list_display = ["id", "challenger", "opponent", "status", "start_date", "end_date", "winner"]
    list_filter = ["status"]


@admin.register(Challenge)
class ChallengeAdmin(admin.ModelAdmin):
    list_display = ["slug", "emoji", "days", "order", "is_active"]
    list_editable = ["order", "is_active"]


@admin.register(CoachMessage)
class CoachMessageAdmin(admin.ModelAdmin):
    list_display = ["user", "role", "text", "reported", "created_at"]
    list_filter = ["reported", "role"]
    search_fields = ["text", "user__username"]


admin.site.register(FocusSession)
admin.site.register(ChallengeEntry)
admin.site.register(Mission)
admin.site.register(SeasonResult)
