from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Profile, User


@receiver(post_save, sender=User)
def create_profile(sender, instance, created, raw=False, **kwargs):
    # raw: loaddata (jaise SQLite se Postgres me data laana). Tab profile fixture se hi aata hai.
    if created and not raw:
        profile, _ = Profile.objects.get_or_create(user=instance)
        if not profile.referral_code:
            profile.referral_code = new_referral_code()
            profile.save(update_fields=["referral_code"])


def new_referral_code() -> str:
    import secrets

    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    while True:
        code = "".join(secrets.choice(alphabet) for _ in range(6))
        if not Profile.objects.filter(referral_code=code).exists():
            return code
