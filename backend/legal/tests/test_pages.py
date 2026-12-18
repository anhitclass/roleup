from django.core.cache import cache
from django.test import TestCase, override_settings

from accounts.models import User


@override_settings(LEGAL_OWNER_NAME="Rohit Kumar", LEGAL_CONTACT_EMAIL="support@roleup.in")
class LegalPageTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_privacy_and_terms_in_both_languages(self):
        for path, english, hindi in [
            ("/privacy/", "Privacy Policy", "प्राइवेसी पॉलिसी"),
            ("/terms/", "Terms of Use", "उपयोग की शर्तें"),
        ]:
            en = self.client.get(path)
            hi = self.client.get(path, {"lang": "hi"})
            self.assertEqual(en.status_code, 200)
            self.assertContains(en, english)
            self.assertContains(en, "support@roleup.in")
            self.assertContains(hi, hindi)
            self.assertNotContains(en, "[OWNER NAME]")
            self.assertNotContains(en, "Set LEGAL_OWNER_NAME")

    def test_privacy_mentions_what_play_reviews(self):
        page = self.client.get("/privacy/").content.decode()
        for phrase in ["Anthropic", "18 or older", "/delete-account/", "within 30 days", "do not show ads", "push token", "Firebase Cloud Messaging"]:
            self.assertIn(phrase, page)

    @override_settings(LEGAL_OWNER_NAME="", LEGAL_CONTACT_EMAIL="")
    def test_warning_when_details_missing(self):
        page = self.client.get("/privacy/")
        self.assertContains(page, "Set LEGAL_OWNER_NAME")
        self.assertContains(page, "[CONTACT EMAIL]")

    def test_web_account_deletion(self):
        User.objects.create_user(username="ravi", password="Champion@2026", age_confirmed=True)
        page = self.client.get("/delete-account/")
        self.assertContains(page, "Delete your account")

        wrong = self.client.post("/delete-account/", {"username": "ravi", "password": "nope", "confirm": "yes"})
        self.assertEqual(wrong.status_code, 400)
        self.assertContains(wrong, "Wrong username or password", status_code=400)

        unconfirmed = self.client.post("/delete-account/", {"username": "ravi", "password": "Champion@2026", "lang": "hi"})
        self.assertContains(unconfirmed, "पुष्टि", status_code=400)
        self.assertTrue(User.objects.filter(username="ravi").exists())

        done = self.client.post("/delete-account/", {"username": "ravi", "password": "Champion@2026", "confirm": "yes"})
        self.assertContains(done, "have been deleted")
        self.assertFalse(User.objects.filter(username="ravi").exists())

    def test_deletion_attempts_are_limited(self):
        User.objects.create_user(username="ravi", password="Champion@2026", age_confirmed=True)
        for _ in range(5):
            self.client.post("/delete-account/", {"username": "ravi", "password": "nope", "confirm": "yes"})
        blocked = self.client.post("/delete-account/", {"username": "ravi", "password": "Champion@2026", "confirm": "yes"})
        self.assertEqual(blocked.status_code, 429)
        self.assertTrue(User.objects.filter(username="ravi").exists())
