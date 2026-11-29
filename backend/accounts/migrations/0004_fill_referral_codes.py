import secrets

from django.db import migrations

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def fill_codes(apps, schema_editor):
    Profile = apps.get_model("accounts", "Profile")
    used = set(Profile.objects.exclude(referral_code=None).values_list("referral_code", flat=True))
    for profile in Profile.objects.filter(referral_code=None):
        code = "".join(secrets.choice(ALPHABET) for _ in range(6))
        while code in used:
            code = "".join(secrets.choice(ALPHABET) for _ in range(6))
        used.add(code)
        profile.referral_code = code
        profile.save(update_fields=["referral_code"])


class Migration(migrations.Migration):
    dependencies = [("accounts", "0003_profile_date_of_birth_profile_organization_and_more")]

    operations = [migrations.RunPython(fill_codes, migrations.RunPython.noop)]
