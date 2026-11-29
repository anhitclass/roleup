from django.core.management.base import BaseCommand

from personas.models import Persona
from personas.seeding import seed_personas


class Command(BaseCommand):
    help = "personas/seed_data.py se personas create ya update karta hai."

    def handle(self, *args, **options):
        count = seed_personas(Persona)
        self.stdout.write(self.style.SUCCESS(f"{count} personas update ho gaye."))
