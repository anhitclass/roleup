from django.urls import path

from . import views

urlpatterns = [
    path("focus/", views.FocusView.as_view(), name="focus"),
    path("focus/start/", views.FocusStartView.as_view(), name="focus-start"),
    path("focus/<int:pk>/finish/", views.FocusFinishView.as_view(), name="focus-finish"),
    path("duels/", views.DuelsView.as_view(), name="duels"),
    path("duels/<int:pk>/<str:action>/", views.DuelActionView.as_view(), name="duel-action"),
    path("squad/", views.SquadView.as_view(), name="squad"),
    path("squad/join/", views.SquadJoinView.as_view(), name="squad-join"),
    path("squad/leave/", views.SquadLeaveView.as_view(), name="squad-leave"),
    path("squad/leaderboard/", views.SquadLeaderboardView.as_view(), name="squad-leaderboard"),
    path("season/", views.SeasonView.as_view(), name="season"),
    path("challenges/", views.ChallengesView.as_view(), name="challenges"),
    path("challenges/<slug:slug>/", views.ChallengeDetailView.as_view(), name="challenge"),
    path("challenges/<slug:slug>/join/", views.ChallengeJoinView.as_view(), name="challenge-join"),
    path("challenges/<slug:slug>/checkin/", views.ChallengeCheckInView.as_view(), name="challenge-checkin"),
    path("orgs/", views.OrgSearchView.as_view(), name="orgs"),
    path("orgs/join/", views.OrgJoinView.as_view(), name="org-join"),
    path("orgs/leave/", views.OrgLeaveView.as_view(), name="org-leave"),
    path("orgs/leaderboard/", views.OrgLeaderboardView.as_view(), name="org-leaderboard"),
    path("mission/", views.MissionView.as_view(), name="mission"),
    path("referral/", views.ReferralView.as_view(), name="referral"),
    path("wrapped/", views.WrappedView.as_view(), name="wrapped"),
    path("coach/", views.CoachView.as_view(), name="coach"),
    path("coach/<int:pk>/report/", views.CoachReportView.as_view(), name="coach-report"),
]
