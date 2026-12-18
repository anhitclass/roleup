import os
import tempfile
from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from accounts.models import Profile, User
from planner.tests.factories import make_user


class DataMoveTests(TestCase):
    """deploy/sqlite_to_postgres.sh dumpdata -> loaddata karta hai; signals ko beech me profile nahi banana chahiye."""

    def test_dumpdata_loaddata_round_trip_keeps_profiles(self):
        user = make_user("rahul", total_xp=1234)
        code = user.profile.referral_code
        out = StringIO()
        call_command("dumpdata", "accounts", "--natural-foreign", stdout=out)
        Profile.objects.all().delete()
        User.objects.all().delete()

        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fixture:
            fixture.write(out.getvalue())
        self.addCleanup(os.remove, fixture.name)
        call_command("loaddata", fixture.name, verbosity=0)

        user = User.objects.get(username="rahul")
        self.assertEqual(Profile.objects.count(), 1)
        self.assertEqual((user.profile.referral_code, user.profile.total_xp), (code, 1234))
        self.assertTrue(user.check_password("test-pass-12345"))
