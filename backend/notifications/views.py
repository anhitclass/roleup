from django.conf import settings
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from core.i18n import request_lang, tr

from .categories import CATEGORIES
from .expo import is_expo_token
from .models import Notification, PushDevice
from .service import notify, preference_for

PAGE_SIZE = 30


def _as_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def notification_payload(notification: Notification) -> dict:
    return {
        "id": notification.id,
        "category": notification.category,
        "title": notification.title,
        "body": notification.body,
        "url": notification.url,
        "data": notification.data,
        "read": notification.read_at is not None,
        "created_at": notification.created_at,
    }


def unread_count(user) -> int:
    return Notification.objects.filter(user=user, in_inbox=True, read_at__isnull=True).count()


class InboxView(APIView):
    """App ka Notifications screen: naye pehle, 30-30 karke."""

    def get(self, request):
        items = Notification.objects.filter(user=request.user, in_inbox=True)
        before = _as_int(request.query_params.get("before"))
        if before:
            items = items.filter(id__lt=before)
        page = list(items.order_by("-id")[:PAGE_SIZE])
        return Response(
            {
                "items": [notification_payload(n) for n in page],
                "unread": unread_count(request.user),
                "next_before": page[-1].id if len(page) == PAGE_SIZE else None,
            }
        )


class UnreadView(APIView):
    def get(self, request):
        return Response({"unread": unread_count(request.user)})


class MarkReadView(APIView):
    """{"ids": [1, 2]} wale read; ids na do toh sab read."""

    def post(self, request):
        items = Notification.objects.filter(user=request.user, read_at__isnull=True)
        ids = request.data.get("ids")
        if isinstance(ids, list):
            items = items.filter(id__in=[i for i in (_as_int(x) for x in ids) if i])
        items.update(read_at=timezone.now())
        return Response({"unread": unread_count(request.user)})


def _preferences_payload(user, lang: str) -> dict:
    pref = preference_for(user)
    muted = set(pref.muted or [])
    return {
        "categories": [
            {"key": key, "name": tr(f"ncat_{key}", lang), "description": tr(f"ncat_{key}_d", lang), "enabled": key not in muted}
            for key in CATEGORIES
        ],
        "quiet_hours": pref.quiet_hours,
        "push_ready": PushDevice.objects.filter(user=user, is_active=True).exists(),
    }


class PreferencesView(APIView):
    def get(self, request):
        return Response(_preferences_payload(request.user, request_lang(request)))

    def put(self, request):
        pref = preference_for(request.user)
        muted = set(pref.muted or [])
        categories = request.data.get("categories")
        if isinstance(categories, dict):
            for key, enabled in categories.items():
                if key not in CATEGORIES:
                    continue
                if enabled:
                    muted.discard(key)
                else:
                    muted.add(key)
        pref.muted = sorted(muted)
        if "quiet_hours" in request.data:
            pref.quiet_hours = bool(request.data.get("quiet_hours"))
        pref.save()
        return Response(_preferences_payload(request.user, request_lang(request)))

    patch = put


class DevicesView(APIView):
    """App khulte hi apna Expo push token yahan bhejta hai; logout par hatata hai."""

    def post(self, request):
        token = str(request.data.get("token", "")).strip()
        if not is_expo_token(token) or len(token) > 255:
            return Response({"detail": tr("push_token_invalid", request_lang(request))}, status=status.HTTP_400_BAD_REQUEST)
        device, created = PushDevice.objects.update_or_create(
            token=token,
            defaults={
                "user": request.user,
                "platform": str(request.data.get("platform", ""))[:10],
                "device_name": str(request.data.get("device_name", ""))[:100],
                "app_version": str(request.data.get("app_version", ""))[:40],
                "is_active": True,
                "last_error": "",
            },
        )
        return Response({"id": device.id, "created": created}, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    def delete(self, request):
        token = str(request.data.get("token", "") or request.query_params.get("token", "")).strip()
        PushDevice.objects.filter(user=request.user, token=token).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class TestPushView(APIView):
    """Settings me "Test notification": dekhne ke liye ki is phone par push aa raha hai ya nahi."""

    def post(self, request):
        lang = request_lang(request)
        if not settings.PUSH_ENABLED:
            return Response({"sent": False, "detail": tr("push_skip_disabled", lang)}, status=status.HTTP_400_BAD_REQUEST)
        if not PushDevice.objects.filter(user=request.user, is_active=True).exists():
            return Response({"sent": False, "detail": tr("push_test_no_device", lang)}, status=status.HTTP_400_BAD_REQUEST)
        minute = timezone.now().strftime("%Y%m%d%H%M")
        notification = notify(
            request.user, "announcements", "test_push", url="/notifications", inbox=False,
            dedupe_key=f"test:{request.user.id}:{minute}", force=True,
        )
        if notification is None:
            return Response({"sent": False, "detail": tr("push_test_wait", lang)}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        return Response({"sent": True, "detail": tr("push_test_sent", lang)})
