from django.db import migrations, models


def seed(apps, schema_editor):
    # Naye "Sarkari Naukri" role models jodta hai aur purano ki category set karta hai.
    from personas.seeding import seed_personas

    seed_personas(apps.get_model("personas", "Persona"))


class Migration(migrations.Migration):
    dependencies = [("personas", "0005_persona_creator_bio_persona_creator_name")]

    operations = [
        migrations.AddField(
            model_name="persona",
            name="category",
            field=models.CharField(
                choices=[("general", "Role models"), ("govt", "Sarkari Naukri")],
                db_index=True,
                default="general",
                max_length=12,
            ),
        ),
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]
