from django.core.management.base import BaseCommand

from competition.services import close_pending_weeks


class Command(BaseCommand):
    help = "Pichhle hafton ki leagues close karta hai (har Monday subah cron se chalao)."

    def handle(self, *args, **options):
        closed = close_pending_weeks()
        self.stdout.write(self.style.SUCCESS(f"{closed} leagues close huin."))
