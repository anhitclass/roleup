from .seed_data import PERSONAS


def seed_personas(persona_model) -> int:
    """Personas ko create/update karta hai. Migration aur management command dono yahi use karte hain."""
    field_names = {field.name for field in persona_model._meta.get_fields()}
    count = 0
    for order, data in enumerate(PERSONAS):
        defaults = {key: value for key, value in data.items() if key != "slug" and key in field_names}
        defaults["order"] = order
        persona_model.objects.update_or_create(slug=data["slug"], defaults=defaults)
        count += 1
    return count
