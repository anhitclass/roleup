from core.i18n import persona_level_names, persona_text
from planner.services.levels import level_info

from .models import Post
from .services import achievement_text

TAG_EMOJI = {"win": "🏆", "study": "📚", "fitness": "💪", "career": "💼", "other": "✨"}


def user_card(user, lang: str) -> dict:
    profile = user.profile
    persona = profile.persona
    return {
        "username": user.username,
        "persona_emoji": persona.emoji if persona else "🙂",
        "persona_color": persona.color if persona else "#1D2B64",
        "persona_name": persona_text(persona, lang)["name"] if persona else "",
        "level_name": level_info(profile.total_xp, persona_level_names(persona, lang))["name"],
    }


def post_payload(post, viewer, lang: str, cheers: int, cheered: bool) -> dict:
    if post.kind == Post.Kind.ACHIEVEMENT:
        text, emoji, style = achievement_text(post, lang)
    else:
        text, emoji, style = post.text, TAG_EMOJI.get(post.tag, "✨"), "story"
    return {
        "id": post.id,
        "kind": post.kind,
        "tag": post.tag,
        "text": text,
        "emoji": emoji,
        "style": style,
        **user_card(post.user, lang),
        "cheers": cheers,
        "cheered": cheered,
        "is_mine": post.user_id == viewer.id,
        "created_at": post.created_at,
    }


def message_payload(message, me) -> dict:
    return {"id": message.id, "text": message.text, "from_me": message.sender_id == me.id, "created_at": message.created_at}
