from django.db import migrations


def seed(apps, schema_editor):
    from personas.seeding import seed_personas

    seed_personas(apps.get_model("personas", "Persona"))


class Migration(migrations.Migration):
    dependencies = [("personas", "0003_persona_translations")]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
