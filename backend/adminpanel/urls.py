from django.urls import include, path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter(trailing_slash=True)
router.register("users", views.UserViewSet, basename="admin-users")
router.register("personas", views.PersonaViewSet, basename="admin-personas")
router.register("plans", views.PlanViewSet, basename="admin-plans")
router.register("content-reports", views.ContentReportViewSet, basename="admin-content-reports")
router.register("social-reports", views.SocialReportViewSet, basename="admin-social-reports")
router.register("coach-reports", views.CoachReportViewSet, basename="admin-coach-reports")
router.register("posts", views.PostViewSet, basename="admin-posts")
router.register("leagues", views.LeagueViewSet, basename="admin-leagues")
router.register("badges", views.BadgeViewSet, basename="admin-badges")
router.register("challenges", views.ChallengeViewSet, basename="admin-challenges")
router.register("organizations", views.OrganizationViewSet, basename="admin-organizations")
router.register("duels", views.DuelViewSet, basename="admin-duels")
router.register("squads", views.SquadViewSet, basename="admin-squads")
router.register("seasons", views.SeasonViewSet, basename="admin-seasons")
router.register("programs", views.ProgramViewSet, basename="admin-programs")
router.register("journeys", views.JourneyViewSet, basename="admin-journeys")
router.register("focus-sessions", views.FocusSessionViewSet, basename="admin-focus")
router.register("missions", views.MissionViewSet, basename="admin-missions")
router.register("notifications/log", views.NotificationLogViewSet, basename="admin-notification-log")
router.register("notifications/devices", views.DeviceViewSet, basename="admin-devices")
router.register("notifications/broadcasts", views.BroadcastViewSet, basename="admin-broadcasts")
router.register("audit", views.AuditViewSet, basename="admin-audit")

urlpatterns = [
    path("me/", views.me),
    path("meta/", views.meta),
    path("dashboard/", views.dashboard),
    path("counts/", views.counts),
    path("system/", views.system),
    path("notifications/stats/", views.notification_stats),
    path("notifications/run-tick/", views.run_tick),
    path("", include(router.urls)),
]
