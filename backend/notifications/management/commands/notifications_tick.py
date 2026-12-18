from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from notifications.models import Notification, PushTicket
from notifications.push import check_receipts, dispatch_pending
from notifications.scheduled import run_scheduled

KEEP_DAYS = 90


class Command(BaseCommand):
    help = (
        "Har 5 minute cron se chalao: reminders banata hai, atke pushes bhejta hai, receipts check karta hai. "
        "Purane notifications ki safai alag se roz ek baar: --only cleanup"
    )

    def add_arguments(self, parser):
        parser.add_argument("--only", choices=["scheduled", "dispatch", "receipts", "cleanup"], help="Sirf ek kaam chalao")

    def handle(self, *args, **options):
        only = options.get("only")
        if only in (None, "scheduled"):
            self.stdout.write(f"reminders: {run_scheduled()}")
        if only in (None, "dispatch"):
            self.stdout.write(f"pushed: {dispatch_pending()}")
        if only in (None, "receipts"):
            self.stdout.write(f"receipts: {check_receipts()}")
        if only == "cleanup":  # bhari query, isliye har 5 minute nahi: cron roz ek baar chalata hai
            cutoff = timezone.now() - timedelta(days=KEEP_DAYS)
            old_ids = list(Notification.objects.filter(created_at__lt=cutoff).values_list("id", flat=True)[:5000])
            deleted, _ = Notification.objects.filter(id__in=old_ids).delete()
            PushTicket.objects.filter(created_at__lt=cutoff).delete()
            self.stdout.write(f"cleaned: {deleted}")
