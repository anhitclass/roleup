from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Profile, User


@admin.register(User)
class RoleUpUserAdmin(UserAdmin):
    list_display = ["username", "email", "age_confirmed", "is_staff", "date_joined"]


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "persona", "total_xp", "current_streak", "league_tier", "onboarding_complete", "solo_mode"]
    list_filter = ["persona", "league_tier", "onboarding_complete", "solo_mode"]
    search_fields = ["user__username"]
