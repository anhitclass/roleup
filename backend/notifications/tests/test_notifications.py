from datetime import date, time, timedelta
from unittest import mock

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.models import Profile
from arena.models import Challenge, ChallengeEntry, Duel, Squad, SquadMember
from arena.tests.test_arena import Clock
from competition.models import LeagueMembership
from competition.services import add_points, close_pending_weeks, ensure_membership
from journeys.models import Program
from notifications.models import Notification, NotificationPreference, PushDevice, PushTicket
from notifications.push import check_receipts, dispatch_pending
from notifications.scheduled import run_scheduled
from notifications.service import notify, notify_many
from personas.models import Persona
from planner.services.scoring import complete_task
from planner.tests.factories import SUNDAY, WEDNESDAY, ist, make_plan, make_user

TOKEN = "ExponentPushToken[abc123]"


def client_for(user, lang="en"):
    client = APIClient()
    client.force_authenticate(user)
    client.credentials(HTTP_X_APP_LANGUAGE=lang)
    return client


def add_device(user, token=None):
    return PushDevice.objects.create(user=user, token=token or f"ExponentPushToken[{user.username}]", platform="android")


def ok_tickets(messages):
    return {"data": [{"status": "ok", "id": f"ticket-{i}"} for i, _ in enumerate(messages)]}


@override_settings(ANTHROPIC_API_KEY="", PUSH_ENABLED=True, PUSH_DISPATCH="off")
class NotifyTests(TestCase):
    def setUp(self):
        self.clock = Clock(self, ist(WEDNESDAY, 10, 0))
        self.rahul = make_user("rahul")
        self.priya = make_user("priya", persona_slug="doctor", language="hi")

    def test_device_registration_and_preferences_api(self):
        client = client_for(self.rahul)
        self.assertEqual(client.post("/api/notifications/devices/", {"token": "bad"}, format="json").status_code, 400)
        first = client.post("/api/notifications/devices/", {"token": TOKEN, "platform": "android"}, format="json")
        self.assertEqual(first.status_code, 201)
        # Wahi phone doosre account se login: token naye user ka ho jata hai
        again = client_for(self.priya).post("/api/notifications/devices/", {"token": TOKEN}, format="json")
        self.assertEqual(again.status_code, 200)
        self.assertEqual(PushDevice.objects.get(token=TOKEN).user, self.priya)

        prefs = client.get("/api/notifications/preferences/").data
        self.assertEqual(len(prefs["categories"]), 12)
        self.assertTrue(all(c["enabled"] for c in prefs["categories"]))
        self.assertEqual(prefs["categories"][0]["name"], "Daily reminders")
        updated = client.put("/api/notifications/preferences/", {"categories": {"chat": False, "nope": False}, "quiet_hours": False}, format="json").data
        self.assertFalse(next(c for c in updated["categories"] if c["key"] == "chat")["enabled"])
        self.assertEqual(NotificationPreference.objects.get(user=self.rahul).muted, ["chat"])
        self.assertFalse(updated["quiet_hours"])

        client_for(self.priya).delete("/api/notifications/devices/", {"token": TOKEN}, format="json")
        self.assertFalse(PushDevice.objects.filter(token=TOKEN).exists())

    def test_push_state_follows_device_mute_and_sleep(self):
        skipped = notify(self.rahul, "duels", "duel_invite", {"name": "priya"})
        self.assertEqual((skipped.push_state, skipped.push_error), ("skipped", "no_device"))
        add_device(self.rahul)
        pending = notify(self.rahul, "duels", "duel_invite", {"name": "priya"})
        self.assertEqual(pending.push_state, "pending")
        self.assertEqual(pending.title, "⚔️ Duel challenge!")
        self.assertIn("priya", pending.body)

        NotificationPreference.objects.create(user=self.rahul, muted=["duels"])
        self.assertEqual(notify(self.rahul, "duels", "duel_invite", {"name": "x"}).push_error, "muted")
        # Chat jaisa inbox=False notification mute par bilkul nahi banta
        self.assertIsNone(notify(self.rahul, "duels", "duel_invite", {"name": "x"}, inbox=False))

        # Raat 11:30 baje (sleep 22:30 - 6:30): push nahi, inbox me hai
        self.clock.set(ist(WEDNESDAY, 23, 30))
        NotificationPreference.objects.filter(user=self.rahul).update(muted=[])
        self.assertEqual(notify(self.rahul, "league", "overtaken", {"name": "x", "rank": 2}).push_error, "quiet")

    def test_text_is_in_each_users_language_and_dedupe_works(self):
        hindi = notify(self.priya, "duels", "duel_invite", {"name": "rahul"}, dedupe_key="once")
        self.assertIn("मुक़ाबले", hindi.title)
        self.assertIsNone(notify(self.priya, "duels", "duel_invite", {"name": "rahul"}, dedupe_key="once"))
        per_lang = notify(self.priya, "rewards", "level_up", {"level": {"hi": "रेज़िडेंट", "en": "Resident"}})
        self.assertIn("रेज़िडेंट", per_lang.body)

    def test_dispatch_sends_tickets_and_drops_dead_phones(self):
        add_device(self.rahul)
        dead = add_device(self.priya)
        n1 = notify(self.rahul, "duels", "duel_invite", {"name": "priya"})
        n2 = notify(self.priya, "duels", "duel_invite", {"name": "rahul"})

        def fake_send(messages):
            self.assertEqual(messages[0]["channelId"], "competition")
            self.assertEqual(messages[0]["data"]["url"], "")
            return {"data": [
                {"status": "ok", "id": "t1"},
                {"status": "error", "message": "not registered", "details": {"error": "DeviceNotRegistered"}},
            ]}

        with mock.patch("notifications.push.send_messages", side_effect=fake_send):
            self.assertEqual(dispatch_pending(), 1)
        n1.refresh_from_db()
        n2.refresh_from_db()
        self.assertEqual((n1.push_state, n2.push_state), ("sent", "failed"))
        dead.refresh_from_db()
        self.assertFalse(dead.is_active)
        self.assertEqual(PushTicket.objects.filter(status="ok").count(), 1)

    def test_network_errors_retry_then_fail(self):
        from notifications.expo import ExpoTransportError

        add_device(self.rahul)
        n = notify(self.rahul, "duels", "duel_invite", {"name": "priya"})
        with mock.patch("notifications.push.send_messages", side_effect=ExpoTransportError("down")):
            dispatch_pending()
            n.refresh_from_db()
            self.assertEqual((n.push_state, n.push_attempts), ("pending", 1))
            dispatch_pending()  # turant dobara nahi: 2 minute ruko
            n.refresh_from_db()
            self.assertEqual(n.push_attempts, 1)
            self.clock.set(ist(WEDNESDAY, 10, 3))
            dispatch_pending()
            self.clock.set(ist(WEDNESDAY, 10, 6))
            dispatch_pending()
        n.refresh_from_db()
        self.assertEqual((n.push_state, n.push_attempts), ("failed", 3))

    def test_receipts_deactivate_unregistered_phones(self):
        device = add_device(self.rahul)
        notify(self.rahul, "duels", "duel_invite", {"name": "priya"})
        with mock.patch("notifications.push.send_messages", side_effect=ok_tickets):
            dispatch_pending()
        self.clock.set(ist(WEDNESDAY, 10, 30))
        receipt = {"data": {"ticket-0": {"status": "error", "details": {"error": "DeviceNotRegistered"}}}}
        with mock.patch("notifications.push.get_receipts", return_value=receipt):
            self.assertEqual(check_receipts(), 1)
        device.refresh_from_db()
        self.assertFalse(device.is_active)
        self.assertEqual(PushTicket.objects.get().receipt_error, "DeviceNotRegistered")

    def test_inbox_api(self):
        for i in range(3):
            notify(self.rahul, "rewards", "badge_earned", {"emoji": "👣", "badge": f"B{i}"}, push=False)
        notify(self.rahul, "chat", "chat_message", {"name": "x", "text": "hi"}, inbox=False)  # inbox me nahi
        client = client_for(self.rahul)
        inbox = client.get("/api/notifications/").data
        self.assertEqual((len(inbox["items"]), inbox["unread"]), (3, 3))
        first = inbox["items"][0]["id"]
        self.assertEqual(client.post("/api/notifications/read/", {"ids": [first]}, format="json").data["unread"], 2)
        self.assertEqual(client.post("/api/notifications/read/", {}, format="json").data["unread"], 0)

    def test_test_push_endpoint(self):
        client = client_for(self.rahul)
        self.assertEqual(client.post("/api/notifications/test/").status_code, 400)
        add_device(self.rahul)
        NotificationPreference.objects.create(user=self.rahul, muted=["announcements"])
        self.assertTrue(client.post("/api/notifications/test/").data["sent"])  # mute ke bawajood test jaata hai
        self.assertEqual(client.post("/api/notifications/test/").status_code, 429)

    def test_broadcast_to_many(self):
        add_device(self.rahul)
        count = notify_many(Profile.objects.none() or [self.rahul, self.priya], "announcements",
                            titles={"hinglish": "Naya feature!", "hi": "नया फ़ीचर!"}, bodies={"hinglish": "Dekho", "hi": "देखें"})
        self.assertEqual(count, 2)
        rows = {n.user.username: n for n in Notification.objects.filter(category="announcements")}
        self.assertEqual((rows["rahul"].title, rows["rahul"].push_state), ("Naya feature!", "pending"))
        self.assertEqual((rows["priya"].title, rows["priya"].push_error), ("नया फ़ीचर!", "no_device"))


@override_settings(ANTHROPIC_API_KEY="", PUSH_ENABLED=True, PUSH_DISPATCH="off")
class TriggerTests(TestCase):
    def setUp(self):
        self.clock = Clock(self, ist(WEDNESDAY, 9, 0))
        self.rahul = make_user("rahul")
        self.priya = make_user("priya", persona_slug="doctor")
        for user in (self.rahul, self.priya):
            add_device(user)
            ensure_membership(user, WEDNESDAY)

    def kinds(self, user):
        return list(Notification.objects.filter(user=user).order_by("id").values_list("kind", flat=True))

    def test_duel_flow_notifies_both_sides(self):
        rahul, priya = client_for(self.rahul), client_for(self.priya)
        duel_id = rahul.post("/api/duels/", {"username": "priya"}, format="json").data["duel"]["id"]
        self.assertEqual(self.kinds(self.priya), ["duel_invite"])
        priya.post(f"/api/duels/{duel_id}/accept/")
        self.assertEqual(self.kinds(self.rahul), ["duel_accepted"])
        Duel.objects.filter(pk=duel_id).update(end_date=WEDNESDAY - timedelta(days=1))
        priya.get("/api/duels/")  # lazy settle
        self.assertIn("duel_draw", self.kinds(self.rahul))
        self.assertIn("duel_draw", self.kinds(self.priya))

    def test_chat_push_has_deep_link_and_cooldown(self):
        Profile.objects.filter(user__in=[self.rahul, self.priya]).update(total_xp=1000)
        rahul = client_for(self.rahul)
        chat = rahul.post("/api/chat/conversations/", {"username": "priya"}, format="json").data
        rahul.post(f"/api/chat/conversations/{chat['id']}/messages/", {"text": "Hello!"}, format="json")
        rahul.post(f"/api/chat/conversations/{chat['id']}/messages/", {"text": "Kaise ho?"}, format="json")
        pushes = Notification.objects.filter(user=self.priya, kind="chat_message")
        self.assertEqual(pushes.count(), 1)  # 1 minute me ek hi push
        push = pushes.get()
        self.assertFalse(push.in_inbox)
        self.assertTrue(push.url.startswith(f"/chat/{chat['id']}?name=rahul"))
        self.assertEqual(push.body, "Hello!")

    def test_overtake_and_weekly_result(self):
        add_points(self.priya, WEDNESDAY, 50)
        add_points(self.rahul, WEDNESDAY, 60)
        overtaken = Notification.objects.get(user=self.priya, kind="overtaken")
        self.assertIn("rahul", overtaken.title)
        self.assertIn("#2", overtaken.body)
        add_points(self.rahul, WEDNESDAY, 10)  # dobara aage badhne par naya alert nahi
        self.assertEqual(Notification.objects.filter(user=self.priya, kind="overtaken").count(), 1)

        self.clock.set(ist(date(2026, 12, 7), 7, 0))
        close_pending_weeks()
        self.assertEqual(Notification.objects.get(user=self.rahul, kind__startswith="week_").kind, "week_champion")
        self.assertEqual(Notification.objects.get(user=self.priya, kind__startswith="week_").kind, "week_stayed")

    def test_cheer_squad_referral_and_program(self):
        post = client_for(self.priya).post("/api/feed/", {"text": "Exam clear ho gaya!", "tag": "win"}, format="json").data
        client_for(self.rahul).post(f"/api/feed/{post['id']}/cheer/")
        client_for(self.rahul).post(f"/api/feed/{post['id']}/cheer/")  # hata diya
        client_for(self.rahul).post(f"/api/feed/{post['id']}/cheer/")  # phir diya: dobara notification nahi
        self.assertEqual(self.kinds(self.priya), ["post_cheer"])

        squad = client_for(self.rahul).post("/api/squad/", {"name": "Toppers"}, format="json").data["squad"]
        client_for(self.priya).post("/api/squad/join/", {"code": squad["code"]}, format="json")
        self.assertEqual(Notification.objects.get(user=self.rahul, kind="squad_joined").body, "priya Toppers me aa gaye!")

        code = self.rahul.profile.referral_code
        APIClient().post("/api/auth/register/", {"username": "dost", "password": "strong-pass-987", "date_of_birth": "2000-01-01", "referral_code": code}, format="json")
        self.assertTrue(Notification.objects.filter(user=self.rahul, kind="referral_joined").exists())

        program = Program.objects.create(creator=self.priya, persona=Persona.objects.get(slug="doctor"), title="Bio 90",
                                         description="Biology ka 90 din ka plan", objectives=["aaaaaaaaaa"] * 4)
        program.status = Program.Status.APPROVED
        program.save()
        self.assertTrue(Notification.objects.filter(user=self.priya, kind="program_approved").exists())

    def test_badges_and_level_go_to_inbox_without_push(self):
        Profile.objects.filter(user=self.rahul).update(total_xp=990)
        plan = make_plan(self.rahul, WEDNESDAY, [("08:00", 20)])
        complete_task(self.rahul, plan.tasks.first().id, now=ist(WEDNESDAY, 8, 30))
        rows = {n.kind: n for n in Notification.objects.filter(user=self.rahul)}
        self.assertEqual(rows["badge_earned"].push_error, "off")
        self.assertIn("Club Player", rows["level_up"].body)


@override_settings(ANTHROPIC_API_KEY="", PUSH_ENABLED=True, PUSH_DISPATCH="off")
class ScheduledTests(TestCase):
    def setUp(self):
        self.clock = Clock(self, ist(WEDNESDAY, 6, 0))
        self.rahul = make_user("rahul")  # uthna 6:30, sona 22:30
        add_device(self.rahul)

    def run_at(self, moment):
        self.clock.set(moment)
        return run_scheduled(moment)

    def test_morning_task_and_evening_reminders(self):
        plan = make_plan(self.rahul, WEDNESDAY, [("07:00", 20), ("18:00", 20)])
        self.run_at(ist(WEDNESDAY, 6, 50))
        morning = Notification.objects.get(kind="morning_plan")
        self.assertIn("7:00 AM", morning.body)
        self.assertFalse(morning.in_inbox)
        self.run_at(ist(WEDNESDAY, 7, 0))
        self.assertEqual(Notification.objects.get(kind="task_due").dedupe_key, f"task:{plan.tasks.first().id}")
        self.run_at(ist(WEDNESDAY, 7, 5))  # cron dobara chala: koi duplicate nahi
        self.assertEqual(Notification.objects.filter(kind__in=["morning_plan", "task_due"]).count(), 2)

        Profile.objects.filter(user=self.rahul).update(current_streak=4, last_active_date=WEDNESDAY - timedelta(days=1))
        self.run_at(ist(WEDNESDAY, 21, 0))  # sone se 90 minute pehle
        risk = Notification.objects.get(kind="streak_risk")
        self.assertIn("4 din ka streak", risk.title)  # rahul ki bhasha Hinglish hai

    def test_challenge_and_sunday_league_reminders(self):
        challenge = Challenge.objects.get(slug="early-riser")
        ChallengeEntry.objects.create(challenge=challenge, user=self.rahul, joined_on=SUNDAY - timedelta(days=2), check_in_count=2)
        ensure_membership(self.rahul, SUNDAY)
        self.run_at(ist(SUNDAY, 21, 0))
        kinds = set(Notification.objects.values_list("kind", flat=True))
        self.assertTrue({"challenge_reminder", "league_last_day", "evening_start"} <= kinds)

    def test_users_without_phones_get_nothing(self):
        PushDevice.objects.all().delete()
        make_plan(self.rahul, WEDNESDAY, [("07:00", 20)])
        self.assertEqual(self.run_at(ist(WEDNESDAY, 6, 50)), 0)
        self.assertFalse(Notification.objects.exists())

    def test_tick_command_cleans_only_when_asked(self):
        from io import StringIO

        from django.core.management import call_command

        old = notify(self.rahul, "announcements", "admin_message", title="Purana", body="x")
        Notification.objects.filter(pk=old.pk).update(created_at=ist(WEDNESDAY, 9, 0) - timedelta(days=120))
        out = StringIO()
        with mock.patch("notifications.management.commands.notifications_tick.dispatch_pending", return_value=0), \
                mock.patch("notifications.management.commands.notifications_tick.check_receipts", return_value=0):
            call_command("notifications_tick", stdout=out)
        self.assertTrue(Notification.objects.filter(pk=old.pk).exists())  # har 5 minute wala run safai nahi karta
        call_command("notifications_tick", "--only", "cleanup", stdout=out)
        self.assertFalse(Notification.objects.filter(pk=old.pk).exists())
        self.assertIn("cleaned: 1", out.getvalue())
