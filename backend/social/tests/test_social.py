from datetime import timedelta
from unittest import mock

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from competition.services import ensure_membership
from planner.services.scoring import complete_task
from planner.tests.factories import WEDNESDAY, ist, make_plan, make_user
from social.models import Block, Conversation, Post
from social.moderation import check_text


def client_for(user, lang="en"):
    client = APIClient()
    client.force_authenticate(user)
    client.credentials(HTTP_X_APP_LANGUAGE=lang)
    return client


@override_settings(ANTHROPIC_API_KEY="")
class FeedTests(TestCase):
    def setUp(self):
        clock = mock.patch("django.utils.timezone.now", return_value=ist(WEDNESDAY, 9, 0))
        clock.start()
        self.addCleanup(clock.stop)
        self.rahul = make_user("rahul")
        self.priya = make_user("priya", persona_slug="doctor")

    def test_moderation_filter(self):
        self.assertEqual(check_text("tu chutiya hai"), "ugc_offensive")
        self.assertEqual(check_text("call me 98765 43210"), "ugc_contact")
        self.assertEqual(check_text("mail me at a@b.com"), "ugc_contact")
        self.assertEqual(check_text("visit www.example.com"), "ugc_contact")
        self.assertIsNone(check_text("Aaj 10000 steps poore kiye aur NEET clear ho gaya!"))
        self.assertIsNone(check_text("Kaam chod do aur so jao"))

    def test_share_story_cheer_and_delete(self):
        rahul = client_for(self.rahul)
        created = rahul.post("/api/feed/", {"text": "NEET clear ho gaya! 🎉", "tag": "study"}, format="json")
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.data["emoji"], "📚")

        priya = client_for(self.priya, "hi")
        feed = priya.get("/api/feed/").data["posts"]
        self.assertEqual(feed[0]["text"], "NEET clear ho gaya! 🎉")
        self.assertEqual(feed[0]["persona_name"], "क्रिकेटर")
        cheer = priya.post(f"/api/feed/{feed[0]['id']}/cheer/").data
        self.assertEqual((cheer["cheers"], cheer["cheered"]), (1, True))
        self.assertEqual(priya.post(f"/api/feed/{feed[0]['id']}/cheer/").data["cheered"], False)

        self.assertEqual(priya.delete(f"/api/feed/{feed[0]['id']}/").status_code, 404)  # doosre ki post
        self.assertEqual(rahul.delete(f"/api/feed/{feed[0]['id']}/").status_code, 204)

    def test_rules_for_posts(self):
        rahul = client_for(self.rahul)
        self.assertEqual(rahul.post("/api/feed/", {"text": "hi"}, format="json").status_code, 400)
        bad = rahul.post("/api/feed/", {"text": "mera number 9876543210"}, format="json")
        self.assertEqual(bad.data["code"], "ugc_contact")
        for i in range(3):
            self.assertEqual(rahul.post("/api/feed/", {"text": f"Aaj ki jeet {i}"}, format="json").status_code, 201)
        self.assertEqual(rahul.post("/api/feed/", {"text": "Ek aur jeet"}, format="json").status_code, 429)

    def test_reports_hide_post_and_block_hides_user(self):
        post = Post.objects.create(user=self.rahul, kind="story", text="Spam wali post")
        reporters = [make_user(f"r{i}") for i in range(3)]
        self.assertEqual(client_for(self.rahul).post(f"/api/feed/{post.id}/report/", {"reason": "spam"}).status_code, 400)
        for reporter in reporters:
            self.assertEqual(client_for(reporter).post(f"/api/feed/{post.id}/report/", {"reason": "spam"}).status_code, 201)
        post.refresh_from_db()
        self.assertTrue(post.is_hidden)

        Post.objects.create(user=self.rahul, kind="story", text="Nayi post")
        priya = client_for(self.priya)
        self.assertEqual(len(priya.get("/api/feed/").data["posts"]), 1)
        self.assertEqual(priya.post("/api/users/rahul/block/").status_code, 201)
        self.assertEqual(priya.get("/api/feed/").data["posts"], [])
        self.assertEqual(client_for(self.rahul).get("/api/feed/").data["posts"][0]["username"], "rahul")
        priya.delete("/api/users/rahul/block/")
        self.assertEqual(len(priya.get("/api/feed/").data["posts"]), 1)

    def test_level_up_and_streak_create_achievement_posts(self):
        self.rahul.profile.total_xp = 995
        self.rahul.profile.current_streak = 6
        self.rahul.profile.last_active_date = WEDNESDAY - timedelta(days=1)
        self.rahul.profile.save()
        plan = make_plan(self.rahul, WEDNESDAY, [("08:00", 20)])
        complete_task(self.rahul, plan.tasks.first().id, now=ist(WEDNESDAY, 9, 0))
        texts = sorted(p["text"] for p in client_for(self.priya).get("/api/feed/").data["posts"])
        self.assertEqual(texts, ["rahul hit a 7-day streak! 🔥", "rahul is now Club Player! 🏏"])

    def test_no_auto_posts_when_sharing_off(self):
        self.rahul.profile.share_achievements = False
        self.rahul.profile.total_xp = 995
        self.rahul.profile.save()
        plan = make_plan(self.rahul, WEDNESDAY, [("08:00", 20)])
        complete_task(self.rahul, plan.tasks.first().id, now=ist(WEDNESDAY, 9, 0))
        self.assertFalse(Post.objects.exists())


@override_settings(ANTHROPIC_API_KEY="")
class ChatTests(TestCase):
    def setUp(self):
        clock = mock.patch("django.utils.timezone.now", return_value=ist(WEDNESDAY, 9, 0))
        clock.start()
        self.addCleanup(clock.stop)
        self.rahul = make_user("rahul", total_xp=1200)
        self.priya = make_user("priya", total_xp=1500)
        for user in (self.rahul, self.priya):
            ensure_membership(user, WEDNESDAY)

    def test_locked_until_streak_or_xp(self):
        newbie = make_user("newbie")
        ensure_membership(newbie, WEDNESDAY)
        status = client_for(newbie).get("/api/chat/status/").data
        self.assertEqual((status["unlocked"], status["need_streak"], status["need_xp"]), (False, 7, 1000))
        blocked = client_for(newbie).post("/api/chat/conversations/", {"username": "priya"}, format="json")
        self.assertEqual(blocked.data["code"], "chat_locked")
        other_locked = client_for(self.rahul).post("/api/chat/conversations/", {"username": "newbie"}, format="json")
        self.assertEqual(other_locked.data["code"], "chat_other_locked")

        league = client_for(self.rahul).get("/api/league/current/").data
        can_chat = {row["username"]: row["can_chat"] for row in league["members"]}
        self.assertEqual(can_chat, {"rahul": False, "priya": True, "newbie": False})

    def test_chat_between_competitors(self):
        rahul, priya = client_for(self.rahul), client_for(self.priya)
        started = rahul.post("/api/chat/conversations/", {"username": "priya"}, format="json")
        self.assertEqual(started.status_code, 201)
        chat_id = started.data["id"]
        self.assertEqual(rahul.post("/api/chat/conversations/", {"username": "Priya"}, format="json").data["id"], chat_id)

        sent = rahul.post(f"/api/chat/conversations/{chat_id}/messages/", {"text": "Kal ki running ready?"}, format="json")
        self.assertEqual(sent.status_code, 201)
        inbox = priya.get("/api/chat/conversations/").data
        self.assertEqual((inbox[0]["other"]["username"], inbox[0]["unread"]), ("rahul", 1))
        messages = priya.get(f"/api/chat/conversations/{chat_id}/messages/").data
        self.assertEqual((messages[0]["text"], messages[0]["from_me"]), ("Kal ki running ready?", False))
        self.assertEqual(priya.get("/api/chat/conversations/").data[0]["unread"], 0)

        bad = priya.post(f"/api/chat/conversations/{chat_id}/messages/", {"text": "WhatsApp 9876543210"}, format="json")
        self.assertEqual(bad.data["code"], "ugc_contact")
        report = priya.post(f"/api/chat/messages/{messages[0]['id']}/report/", {"reason": "harmful"}, format="json")
        self.assertEqual(report.status_code, 201)

        outsider = make_user("outsider", total_xp=2000)
        self.assertEqual(client_for(outsider).get(f"/api/chat/conversations/{chat_id}/messages/").status_code, 404)

    def test_only_league_competitors_and_blocking(self):
        other_league = make_user("rival", total_xp=3000, league_tier=3)
        ensure_membership(other_league, WEDNESDAY)
        rahul = client_for(self.rahul)
        not_competitor = rahul.post("/api/chat/conversations/", {"username": "rival"}, format="json")
        self.assertEqual(not_competitor.data["code"], "chat_not_competitor")

        chat_id = rahul.post("/api/chat/conversations/", {"username": "priya"}, format="json").data["id"]
        client_for(self.priya).post("/api/users/rahul/block/")
        self.assertTrue(Block.objects.exists())
        self.assertEqual(rahul.post(f"/api/chat/conversations/{chat_id}/messages/", {"text": "hello"}, format="json").status_code, 403)
        self.assertEqual(rahul.get("/api/chat/conversations/").data, [])

    def test_message_rate_limit_and_account_deletion(self):
        rahul = client_for(self.rahul)
        chat_id = rahul.post("/api/chat/conversations/", {"username": "priya"}, format="json").data["id"]
        for i in range(15):
            rahul.post(f"/api/chat/conversations/{chat_id}/messages/", {"text": f"msg {i}"}, format="json")
        too_fast = rahul.post(f"/api/chat/conversations/{chat_id}/messages/", {"text": "ek aur"}, format="json")
        self.assertEqual(too_fast.status_code, 429)
        self.priya.delete()
        self.assertFalse(Conversation.objects.exists())
