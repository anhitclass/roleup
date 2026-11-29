from django.urls import path

from .views import BadgesView, CurrentLeagueView, PersonaLeaderboardView

urlpatterns = [
    path("league/current/", CurrentLeagueView.as_view(), name="league-current"),
    path("leaderboard/persona/<slug:slug>/", PersonaLeaderboardView.as_view(), name="leaderboard-persona"),
    path("badges/", BadgesView.as_view(), name="badges"),
]
