from django.db import models


class Persona(models.Model):
    """Role model ka 'type' (archetype). Kisi real insaan ka naam ya photo nahi."""

    class Category(models.TextChoices):
        GENERAL = "general", "Role models"
        GOVT = "govt", "Government jobs"

    slug = models.SlugField(unique=True)
    # App me persona picker isi se sections banata hai (jaise "Sarkari Naukri")
    category = models.CharField(max_length=12, choices=Category.choices, default=Category.GENERAL, db_index=True)
    name = models.CharField(max_length=60)
    emoji = models.CharField(max_length=8)
    color = models.CharField(max_length=9, default="#1D2B64")
    tagline = models.CharField(max_length=140)
    description = models.TextField(blank=True)
    coach_name = models.CharField(max_length=60)
    coach_lines = models.JSONField(default=list, blank=True)
    # {"body": 0.4, "mind": 0.1, "skill": 0.35, "discipline": 0.15}
    pillar_focus = models.JSONField(default=dict)
    level_names = models.JSONField(default=list)
    # Bina AI key ke plans in templates se bante hain.
    task_library = models.JSONField(default=list, blank=True)
    # AI ke liye archetype ka short brief (English me, AI ke liye precise rehta hai).
    ai_brief = models.TextField(blank=True)
    # {"en": {...}, "hi": {...}}: name, tagline, coach_lines, level_names, tasks{key: [title, why]}
    translations = models.JSONField(default=dict, blank=True)
    # Creator ka official routine (admin se jodo, creator ki likhit permission ke saath)
    creator_name = models.CharField(max_length=80, blank=True)
    creator_bio = models.CharField(max_length=200, blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self) -> str:
        return self.name
