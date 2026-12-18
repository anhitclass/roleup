from datetime import timedelta
from unittest import mock

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.models import Profile, User
from adminpanel.models import AdminAction
from arena.models import CoachMessage, Duel, Organization
from arena.tests.test_arena import Clock
from competition.models import UserBadge
from competition.services import ensure_membership
from journeys.models import Program
from notifications.models import Broadcast, Notification, PushDevice
from personas.models import Persona
from planner.models import ContentReport, DailyPlan
from planner.tests.factories import WEDNESDAY, ist, make_plan, make_user
from social.models import Conversation, Message, Post, Report


def client_for(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


@override_settings(ANTHROPIC_API_KEY="", PUSH_DISPATCH="off")
class AdminApiTests(TestCase):
    def setUp(self):
        self.clock = Clock(self, ist(WEDNESDAY, 10, 0))
        self.boss = make_user("boss")
        User.objects.filter(pk=self.boss.pk).update(is_staff=True, is_superuser=True)
        self.boss.refresh_from_db()
        self.staff = make_user("staff")
        User.objects.filter(pk=self.staff.pk).update(is_staff=True)
        self.staff.refresh_from_db()
        self.rahul = make_user("rahul")
        self.priya = make_user("priya", persona_slug="ias-officer")
        self.admin = client_for(self.boss)
        self.mod = client_for(self.staff)

    def test_only_staff_can_use_admin_api(self):
        self.assertEqual(APIClient().get("/api/admin/me/").status_code, 401)
        self.assertEqual(client_for(self.rahul).get("/api/admin/dashboard/").status_code, 403)
        self.assertTrue(self.admin.get("/api/admin/me/").data["is_superuser"])
        self.assertFalse(self.mod.get("/api/admin/me/").data["is_superuser"])

    def test_dashboard_meta_and_system(self):
        plan = make_plan(self.rahul, WEDNESDAY, [("08:00", 20)])
        plan.tasks.update(status="done")
        data = self.admin.get("/api/admin/dashboard/").data
        self.assertEqual(data["cards"]["users"], 4)
        self.assertEqual(data["cards"]["active_today"], 1)
        self.assertEqual(len(data["series"]["signups"]), 30)
        self.assertEqual(data["series"]["tasks_done"][-1]["value"], 1)
        self.assertIn("ias-officer", {p["slug"] for p in data["personas"]})
        meta = self.admin.get("/api/admin/meta/").data
        self.assertEqual(len(meta["personas"]), 12)
        self.assertIn("weekly_champion", {b["code"] for b in meta["badges"]})
        system = self.admin.get("/api/admin/system/").data
        self.assertIn(system["database"], {"sqlite3", "postgresql"})
        self.assertEqual(system["stale_leagues"], 0)

    def test_counts_split_by_report_type(self):
        Report.objects.create(reporter=self.rahul, reported_user=self.priya, reason="spam", content="x")
        CoachMessage.objects.create(user=self.rahul, role="coach", text="jawab", reported=True)
        CoachMessage.objects.create(user=self.rahul, role="user", text="sawaal", reported=True)  # user ka message gina nahi jaata
        counts = self.mod.get("/api/admin/counts/").data
        self.assertEqual((counts["social_reports"], counts["content_reports"], counts["coach_reports"]), (1, 0, 1))
        self.assertEqual(counts["moderation"], 2)

    def test_sorting_puts_empty_values_last(self):
        User.objects.filter(pk=self.rahul.pk).update(last_login=ist(WEDNESDAY, 9, 0))
        rows = self.admin.get("/api/admin/users/?ordering=-last_login").data["results"]
        self.assertEqual(rows[0]["username"], "rahul")
        self.assertIsNone(rows[-1]["last_login"])

    def test_users_list_filter_edit_and_permissions(self):
        rows = self.admin.get("/api/admin/users/?category=govt").data
        self.assertEqual([u["username"] for u in rows["results"]], ["priya"])
        self.assertEqual(self.admin.get("/api/admin/users/?search=rah").data["count"], 1)
        detail = self.admin.get(f"/api/admin/users/{self.rahul.id}/").data
        self.assertEqual(detail["profile"]["persona"]["slug"], "cricketer")

        # Staff badal sakta hai, par staff nahi bana sakta
        ok = self.mod.patch(f"/api/admin/users/{self.rahul.id}/", {"total_xp": 1200, "persona_slug": "bank-po", "streak_freezes": 2}, format="json")
        self.assertEqual(ok.status_code, 200, ok.data)
        profile = Profile.objects.get(user=self.rahul)
        self.assertEqual((profile.total_xp, profile.persona.slug, profile.streak_freezes), (1200, "bank-po", 2))
        self.assertEqual(self.mod.patch(f"/api/admin/users/{self.rahul.id}/", {"is_staff": True}, format="json").status_code, 403)
        self.assertEqual(self.mod.patch(f"/api/admin/users/{self.boss.id}/", {"email": "x@y.z"}, format="json").status_code, 403)
        bad = self.admin.patch(f"/api/admin/users/{self.rahul.id}/", {"busy_start": "10:00", "busy_end": None}, format="json")
        self.assertEqual(bad.status_code, 400)
        self.assertEqual(self.admin.patch(f"/api/admin/users/{self.boss.id}/", {"is_active": False}, format="json").status_code, 400)

        # Solo mode admin se on: league se bahar
        ensure_membership(self.rahul, WEDNESDAY)
        self.admin.patch(f"/api/admin/users/{self.rahul.id}/", {"solo_mode": True}, format="json")
        self.assertFalse(self.rahul.league_memberships.exists())

        self.assertEqual(self.mod.post(f"/api/admin/users/{self.rahul.id}/set-password/", {"password": "new-pass-4567"}, format="json").status_code, 403)
        self.assertEqual(self.admin.post(f"/api/admin/users/{self.rahul.id}/set-password/", {"password": "123"}, format="json").status_code, 400)
        self.assertEqual(self.admin.post(f"/api/admin/users/{self.rahul.id}/set-password/", {"password": "new-pass-4567"}, format="json").status_code, 200)
        self.rahul.refresh_from_db()
        self.assertTrue(self.rahul.check_password("new-pass-4567"))

        activity = self.admin.get(f"/api/admin/users/{self.rahul.id}/activity/").data
        self.assertIn("plans", activity)
        self.assertEqual(self.mod.delete(f"/api/admin/users/{self.priya.id}/").status_code, 403)
        self.assertEqual(self.admin.delete(f"/api/admin/users/{self.priya.id}/").status_code, 204)
        self.assertTrue(AdminAction.objects.filter(action="delete", target_type="user").exists())

    def test_persona_editing_is_validated(self):
        persona = Persona.objects.get(slug="ias-officer")
        url = f"/api/admin/personas/{persona.id}/"
        self.assertEqual(self.admin.get("/api/admin/personas/?category=govt").data["count"], 6)
        bad_task = dict(persona.task_library[0], title="Crash diet shuru karo")
        response = self.admin.patch(url, {"task_library": [bad_task, *persona.task_library[1:]]}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("unsafe", str(response.data))
        self.assertEqual(self.admin.patch(url, {"color": "red"}, format="json").status_code, 400)
        self.assertEqual(self.admin.patch(url, {"coach_lines": ["Aaj fasting karo"]}, format="json").status_code, 400)
        lines = self.admin.patch(url, {"coach_lines": ["  Chalo padhai karein ", ""]}, format="json")
        self.assertEqual(lines.data["coach_lines"], ["Chalo padhai karein"])
        self.assertEqual(self.admin.patch(url, {"level_names": ["a"]}, format="json").status_code, 400)
        ok = self.admin.patch(url, {"tagline": "Naya tagline", "is_active": False}, format="json")
        self.assertEqual(ok.status_code, 200, ok.data)
        self.assertFalse(Persona.objects.get(pk=persona.pk).is_active)

        new = {
            "slug": "state-psc", "category": "govt", "name": "PCS Officer", "emoji": "🏢", "color": "#123456",
            "tagline": "State PSC", "coach_name": "Mentor", "pillar_focus": {"mind": 1}, "level_names": ["a", "b", "c", "d", "e"],
            "task_library": [
                {"key": f"psc_{i}", "title": f"Task {i}", "why": "kyunki", "pillar": "mind", "duration": 20, "points": 15, "slot": "any", "proof": "none"}
                for i in range(3)
            ],
            "translations": {"en": {"tasks": {"psc_0": ["Task", "Why"]}}},
        }
        created = self.mod.post("/api/admin/personas/", new, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        self.assertEqual(self.mod.delete(f"/api/admin/personas/{created.data['id']}/").status_code, 403)
        self.assertEqual(self.admin.delete(f"/api/admin/personas/{created.data['id']}/").status_code, 204)
        self.assertEqual(self.admin.post("/api/admin/personas/reseed/").status_code, 200)
        self.assertTrue(Persona.objects.get(pk=persona.pk).is_active is False)  # reseed is_active nahi chhedta

    def test_plans_and_reports(self):
        plan = make_plan(self.rahul, WEDNESDAY, [("08:00", 20), ("09:00", 10)])
        rows = self.admin.get(f"/api/admin/plans/?search=rahul&date={WEDNESDAY}").data["results"]
        self.assertEqual((rows[0]["task_count"], rows[0]["done_count"]), (2, 0))
        self.assertEqual(len(self.admin.get(f"/api/admin/plans/{plan.id}/").data["tasks"]), 2)

        report = ContentReport.objects.create(user=self.rahul, plan=plan, kind="coach", reason="wrong", content="x")
        self.assertEqual(self.mod.get("/api/admin/content-reports/?status=open").data["count"], 1)
        self.mod.post("/api/admin/content-reports/review/", {"ids": [report.id]}, format="json")
        self.assertEqual(ContentReport.objects.get().status, "reviewed")

        reply = CoachMessage.objects.create(user=self.rahul, role="coach", text="Jawab", reported=True)
        CoachMessage.objects.create(user=self.rahul, role="coach", text="Theek jawab")
        rows = self.mod.get("/api/admin/coach-reports/?reviewed=false").data["results"]
        self.assertEqual([r["id"] for r in rows], [reply.id])
        self.mod.post("/api/admin/coach-reports/review/", {"ids": [reply.id]}, format="json")
        self.assertTrue(CoachMessage.objects.get(pk=reply.pk).report_reviewed)

    def test_social_moderation_and_chat_privacy(self):
        post = Post.objects.create(user=self.rahul, kind="story", text="Meri jeet")
        report = Report.objects.create(reporter=self.priya, reported_user=self.rahul, post=post, reason="spam", content=post.text)
        second = Report.objects.create(reporter=self.staff, reported_user=self.rahul, post=post, reason="harmful", content=post.text)
        resolved = self.mod.post(f"/api/admin/social-reports/{report.id}/resolve/", {"action": "hide_post"}, format="json")
        self.assertEqual(resolved.status_code, 200)
        self.assertTrue(Post.objects.get(pk=post.pk).is_hidden)
        self.assertEqual(Report.objects.get(pk=report.pk).status, "reviewed")
        self.assertEqual(Report.objects.get(pk=second.pk).status, "reviewed")  # usi post ki doosri report bhi band
        self.assertTrue(Notification.objects.filter(user=self.rahul, kind="post_hidden").exists())

        conversation = Conversation.objects.create(user_a=self.rahul, user_b=self.priya)
        for i in range(15):
            Message.objects.create(conversation=conversation, sender=self.rahul, text=f"m{i}")
        bad = Message.objects.create(conversation=conversation, sender=self.rahul, text="bura message")
        msg_report = Report.objects.create(reporter=self.priya, reported_user=self.rahul, message=bad, reason="harmful", content=bad.text)
        context = self.mod.get(f"/api/admin/social-reports/{msg_report.id}/context/").data["messages"]
        self.assertEqual(len(context), 11)  # 10 pehle ke + reported wala
        self.assertTrue(context[-1]["reported"])
        self.assertEqual(self.mod.post(f"/api/admin/social-reports/{msg_report.id}/resolve/", {"action": "deactivate_user"}, format="json").status_code, 200)
        self.rahul.refresh_from_db()
        self.assertFalse(self.rahul.is_active)

        story = Post.objects.create(user=self.priya, kind="story", text="Doosri post")
        self.mod.post(f"/api/admin/posts/{story.id}/hide/")
        self.assertTrue(Post.objects.get(pk=story.pk).is_hidden)
        self.mod.post(f"/api/admin/posts/{story.id}/unhide/")
        self.assertEqual(self.mod.delete(f"/api/admin/posts/{story.id}/").status_code, 204)
        self.assertTrue(Notification.objects.filter(user=self.priya, kind="post_removed").exists())

    def test_competition_tools(self):
        ensure_membership(self.rahul, WEDNESDAY)
        league = self.admin.get("/api/admin/leagues/").data["results"][0]
        detail = self.admin.get(f"/api/admin/leagues/{league['id']}/").data
        self.assertEqual(detail["members"][0]["user"]["username"], "rahul")
        self.assertEqual(self.admin.post("/api/admin/leagues/close-pending/").data["closed"], 0)

        self.assertEqual(self.mod.post("/api/admin/badges/", {"username": "rahul", "code": "streak_7"}, format="json").status_code, 201)
        self.assertEqual(self.mod.post("/api/admin/badges/", {"username": "rahul", "code": "streak_7"}, format="json").status_code, 400)
        badge = UserBadge.objects.get(user=self.rahul, code="streak_7")
        self.assertEqual(self.mod.delete(f"/api/admin/badges/{badge.id}/").status_code, 204)

        duel = Duel.objects.create(challenger=self.rahul, opponent=self.priya)
        self.assertEqual(self.mod.post(f"/api/admin/duels/{duel.id}/cancel/").data["status"], "cancelled")

        challenge = self.mod.post("/api/admin/challenges/", {"slug": "no-sugar", "emoji": "🍬", "days": 21, "texts": {"en": {"title": "No sugar", "description": "d", "task": "t"}}}, format="json")
        self.assertEqual(challenge.status_code, 201, challenge.data)
        self.assertEqual(self.mod.post("/api/admin/challenges/", {"slug": "x", "emoji": "x", "days": 2, "texts": {}}, format="json").status_code, 400)

        one = Organization.objects.create(name="IIT Delhi", kind="college")
        two = Organization.objects.create(name="iit delhi", kind="college")
        Profile.objects.filter(user=self.rahul).update(organization=two)
        self.assertEqual(self.mod.post(f"/api/admin/organizations/{two.id}/merge/", {"into": one.id}, format="json").data["moved"], 1)
        self.assertEqual(Profile.objects.get(user=self.rahul).organization, one)
        self.assertEqual(self.mod.patch(f"/api/admin/organizations/{one.id}/", {"verified": True}, format="json").data["verified"], True)

    def test_program_review_notifies_creator(self):
        program = Program.objects.create(creator=self.priya, persona=Persona.objects.get(slug="ias-officer"), title="UPSC 90",
                                         description="90 din ka GS plan sabke liye", objectives=["Baseline test do aur notes banao"] * 4)
        self.assertEqual(self.mod.get("/api/admin/programs/?status=pending").data["count"], 1)
        self.assertEqual(self.mod.post(f"/api/admin/programs/{program.id}/approve/").data["status"], "approved")
        self.assertTrue(Notification.objects.filter(user=self.priya, kind="program_approved").exists())

    def test_broadcast_and_notification_tools(self):
        PushDevice.objects.create(user=self.priya, token="ExponentPushToken[p]")
        preview = self.mod.post("/api/admin/notifications/broadcasts/preview/", {"audience": {"category": "govt"}}, format="json").data
        self.assertEqual(preview, {"recipients": 1, "with_device": 1})
        self.assertEqual(self.mod.post("/api/admin/notifications/broadcasts/", {"title": {"en": ""}, "body": {}}, format="json").status_code, 400)
        sent = self.mod.post(
            "/api/admin/notifications/broadcasts/",
            {"title": {"hinglish": "Naya exam calendar", "en": "New exam calendar"}, "body": {"hinglish": "Abhi dekho"}, "url": "/today", "audience": {}},
            format="json",
        )
        self.assertEqual(sent.status_code, 201, sent.data)
        self.assertEqual(sent.data["recipients"], 4)
        self.assertEqual(Notification.objects.filter(broadcast_id=sent.data["id"]).count(), 4)
        self.assertEqual(Notification.objects.get(user=self.priya, broadcast_id=sent.data["id"]).push_state, "pending")
        self.assertEqual(self.mod.get("/api/admin/notifications/log/?category=announcements").data["count"], 4)
        self.assertEqual(self.mod.get("/api/admin/notifications/devices/").data["count"], 1)
        self.assertIn("by_state", self.mod.get("/api/admin/notifications/stats/").data)

        # Naam se chuna user (jaise admin ka test account) onboarding adhoori ho tab bhi milta hai
        Profile.objects.filter(user=self.staff).update(onboarding_complete=False)
        everyone = self.mod.post("/api/admin/notifications/broadcasts/preview/", {"audience": {}}, format="json").data
        named = self.mod.post("/api/admin/notifications/broadcasts/preview/", {"audience": {"usernames": "staff, priya"}}, format="json").data
        self.assertEqual((everyone["recipients"], named["recipients"]), (3, 2))

        direct = self.mod.post(f"/api/admin/users/{self.rahul.id}/notify/", {"title": "Hello", "body": "Team se"}, format="json")
        self.assertEqual(direct.data["title"], "Hello")
        self.assertEqual(self.mod.post("/api/admin/notifications/run-tick/").status_code, 403)
        with mock.patch("notifications.push.send_messages", return_value={"data": []}):
            self.assertEqual(self.admin.post("/api/admin/notifications/run-tick/").status_code, 200)
        self.assertGreater(self.admin.get("/api/admin/audit/").data["count"], 0)
