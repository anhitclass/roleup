from core.i18n import DEFAULT_LANG, badge_text

from .models import UserBadge

# Naam aur description core/i18n.py me teeno bhashaon me hain.
BADGES = {
    "first_task": {"emoji": "👣"},
    "first_perfect_day": {"emoji": "💯"},
    "streak_7": {"emoji": "🔥"},
    "streak_30": {"emoji": "⚡"},
    "streak_100": {"emoji": "👑"},
    "weekly_champion": {"emoji": "🏆", "repeatable": True},
    "duel_winner": {"emoji": "⚔️", "repeatable": True},
    "season_gold": {"emoji": "🥇", "repeatable": True},
    "season_silver": {"emoji": "🥈", "repeatable": True},
    "season_bronze": {"emoji": "🥉", "repeatable": True},
    "challenge_finisher": {"emoji": "🎯", "repeatable": True},
    "recruiter": {"emoji": "🤝", "repeatable": True},
    "comeback": {"emoji": "🌅", "repeatable": True},
}


def public_badge(code: str, lang: str = DEFAULT_LANG) -> dict:
    name, description = badge_text(code, lang)
    return {"code": code, "name": name, "emoji": BADGES[code]["emoji"], "description": description}


def award(user, code: str, meta: dict | None = None, lang: str = DEFAULT_LANG) -> dict | None:
    """Badge deta hai. Naya mila toh uski info lautata hai, warna None."""
    if not BADGES[code].get("repeatable") and UserBadge.objects.filter(user=user, code=code).exists():
        return None
    UserBadge.objects.create(user=user, code=code, meta=meta or {})
    return public_badge(code, lang)


def check_after_completion(user, profile, plan, lang: str = DEFAULT_LANG) -> list[dict]:
    earned = [award(user, "first_task", lang=lang)]
    if plan.perfect_bonus_awarded:
        earned.append(award(user, "first_perfect_day", lang=lang))
    for days in (7, 30, 100):
        if profile.current_streak >= days:
            earned.append(award(user, f"streak_{days}", lang=lang))
    return [badge for badge in earned if badge]
