import random

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from competition.services import add_points, ensure_membership
from personas.models import Persona

PREFIX = "demo_"
NAMES = [
    "aarav", "ananya", "vivaan", "diya", "aditya", "isha", "vihaan", "saanvi", "arjun", "pari",
    "kabir", "myra", "rohan", "navya", "ishaan", "kiara", "reyansh", "anika", "sai", "meera",
    "karan", "pooja", "aman", "simran", "dev", "tara", "yash", "riya", "neel", "zoya",
]


class Command(BaseCommand):
    help = (
        "Competition test karne ke liye demo users banata hai. Ye is hafte ki league me "
        "random points ke saath dikhte hain. Hatane ke liye: --delete"
    )

    def add_arguments(self, parser):
        parser.add_argument("--count", type=int, default=20, help="Kitne demo users banane hain (default 20)")
        parser.add_argument("--delete", action="store_true", help="Saare demo users hata do")

    def handle(self, *args, **options):
        demo_users = User.objects.filter(username__startswith=PREFIX)
        if options["delete"]:
            count = demo_users.count()
            demo_users.delete()
            self.stdout.write(self.style.SUCCESS(f"{count} demo users hata diye."))
            return

        personas = list(Persona.objects.filter(is_active=True))
        if not personas:
            self.stderr.write("Personas nahi mile. Pehle `python manage.py migrate` chalao.")
            return

        # Demo users usi league me aayein jisme sabse naya asli user hai (same goal track aur tier)
        reference = (
            User.objects.exclude(username__startswith=PREFIX)
            .filter(profile__onboarding_complete=True)
            .select_related("profile")
            .order_by("-date_joined")
            .first()
        )
        rng = random.Random()
        today = timezone.localdate()
        days_so_far = today.weekday() + 1
        created = 0
        for index in range(options["count"]):
            name = NAMES[index % len(NAMES)]
            username = f"{PREFIX}{name}" if index < len(NAMES) else f"{PREFIX}{name}{index}"
            if User.objects.filter(username=username).exists():
                continue
            user = User.objects.create_user(username=username, password=None, age_confirmed=True)
            profile = user.profile
            profile.persona = rng.choice(personas)
            profile.onboarding_complete = True
            if reference:
                profile.goal = reference.profile.goal
                profile.occupation = reference.profile.occupation
                profile.league_tier = reference.profile.league_tier
            profile.total_xp = rng.randint(0, 4000)
            profile.current_streak = rng.randint(0, 12)
            profile.longest_streak = max(profile.current_streak, rng.randint(0, 20))
            profile.last_active_date = today
            profile.save()
            ensure_membership(user, today)  # 0 points wala bhi league me dikhe
            add_points(user, today, rng.randint(0, 110 * days_so_far))
            created += 1
        self.stdout.write(self.style.SUCCESS(f"{created} demo users ban gaye. App me League tab kholo."))
