"""Model badalne par notification: creator program approve/reject (admin panel ya Django admin, dono se)."""
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from journeys.models import Program

from .service import notify


@receiver(pre_save, sender=Program)
def remember_program_status(sender, instance, raw=False, **kwargs):
    if raw:  # loaddata: purana data aa raha hai, koi notification nahi
        return
    instance._old_status = (
        Program.objects.filter(pk=instance.pk).values_list("status", flat=True).first() if instance.pk else None
    )


@receiver(post_save, sender=Program)
def program_reviewed(sender, instance, created, raw=False, **kwargs):
    old = getattr(instance, "_old_status", None)
    if raw or created or old == instance.status:
        return
    if instance.status == Program.Status.APPROVED:
        key = "program_approved"
    elif instance.status == Program.Status.REJECTED:
        key = "program_rejected"
    else:
        return
    notify(instance.creator, "announcements", key, {"title": instance.title}, url="/programs",
           dedupe_key=f"{key}:{instance.pk}")
