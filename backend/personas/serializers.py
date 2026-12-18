from core.i18n import persona_text


def persona_payload(persona, lang: str) -> dict:
    text = persona_text(persona, lang)
    return {
        "slug": persona.slug,
        "category": persona.category,
        "emoji": persona.emoji,
        "color": persona.color,
        "pillar_focus": persona.pillar_focus,
        "name": text["name"],
        "tagline": text["tagline"],
        "description": text["description"],
        "coach_name": text["coach_name"],
        "level_names": text["level_names"],
        "creator_name": persona.creator_name,
        "creator_bio": persona.creator_bio,
    }
