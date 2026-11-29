from core.i18n import DEFAULT_LANG, persona_level_names, persona_text
from planner.services.levels import level_info


def member_row(rank: int, membership, me_id: int, lang: str = DEFAULT_LANG, can_chat: bool = False) -> dict:
    profile = membership.user.profile
    persona = profile.persona
    return {
        "rank": rank,
        "username": membership.user.username,
        "persona_emoji": persona.emoji if persona else "🙂",
        "persona_color": persona.color if persona else "#1D2B64",
        "persona_name": persona_text(persona, lang)["name"] if persona else "",
        "level_name": level_info(profile.total_xp, persona_level_names(persona, lang))["name"],
        "weekly_points": membership.weekly_points,
        "is_me": membership.user_id == me_id,
        "can_chat": can_chat,
    }
