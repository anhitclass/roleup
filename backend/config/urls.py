from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def health(_request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health),
    path("", include("legal.urls")),
    path("api/", include("accounts.urls")),
    path("api/", include("personas.urls")),
    path("api/", include("planner.urls")),
    path("api/", include("competition.urls")),
    path("api/", include("social.urls")),
    path("api/", include("arena.urls")),
    path("api/", include("journeys.urls")),
    path("api/", include("notifications.urls")),
    path("api/admin/", include("adminpanel.urls")),
]
