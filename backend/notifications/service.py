"""
`notify()`: kisi user ko notification bhejo. Ye inbox me save hota hai aur (agar allowed ho) phone par push jaata hai.

Text user ki bhasha me banta hai: core/i18n.py ke `n_<key>_t` (title) aur `n_<key>_b` (body).
Params me kisi value ki jagah {"hinglish": .., "hi": .., "en": ..} do toh har user ko uski bhasha wali value milti hai.
"""
import logging
from datetime import datetime

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from core.i18n import DEFAULT_LANG, LANGS, tr
from planner.services.timeutils import to_min

from .categories import CATEGORIES
from .models import Broadcast, Notification, NotificationPreference, PushDevice

logger = logging.getLogger(__name__)

TITLE_MAX = 120
BODY_MAX = 300


def _pick(value, lang: str):
    if isinstance(value, dict):
        return value.get(lang) or value.get(DEFAULT_LANG) or next((v for v in value.values() if v), "")
    return value


def render(key: str, lang: str, params: dict | None = None) -> tuple[str, str]:
    values = {name: _pick(value, lang) for name, value in (params or {}).items()}
    title = tr(f"n_{key}_t", lang, **values)
    body = tr(f"n_{key}_b", lang, **values)
    return title[:TITLE_MAX], body[:BODY_MAX]


def in_quiet_hours(profile, now: datetime | None = None) -> bool:
    """Kya abhi user ke sone ka time hai (sleep_time se wake_time ke beech)?"""
    now = timezone.localtime(now) if now else timezone.localtime()
    sleep, wake = to_min(profile.sleep_time), to_min(profile.wake_time)
    return (to_min(now.time()) - sleep) % 1440 < (wake - sleep) % 1440


def preference_for(user) -> NotificationPreference:
    pref, _ = NotificationPreference.objects.get_or_create(user=user)
    return pref


def _skip_reason(user, category: str, push: bool, now, force: bool = False) -> str:
    if not push:
        return "off"
    if not settings.PUSH_ENABLED:
        return "disabled"
    pref = NotificationPreference.objects.filter(user=user).first()
    if not force and pref and category in (pref.muted or []):
        return "muted"
    if not PushDevice.objects.filter(user=user, is_active=True).exists():
        return "no_device"
    quiet = pref.quiet_hours if pref else True
    if not force and quiet and in_quiet_hours(user.profile, now):
        return "quiet"
    return ""


def notify(
    user,
    category: str,
    key: str = "",
    params: dict | None = None,
    *,
    url: str = "",
    data: dict | None = None,
    push: bool = True,
    inbox: bool = True,
    dedupe_key: str | None = None,
    title: str | None = None,
    body: str | None = None,
    now=None,
    force: bool = False,
) -> Notification | None:
    """Notification banao. Push ki zaroorat ho toh transaction commit hote hi background me bhej diya jaata hai."""
    if user is None or not user.is_active:
        return None
    if category not in CATEGORIES:
        raise ValueError(f"unknown notification category: {category}")
    if dedupe_key and Notification.objects.filter(dedupe_key=dedupe_key).exists():
        return None

    lang = getattr(getattr(user, "profile", None), "language", None) or DEFAULT_LANG
    if title is None:
        title, rendered_body = render(key, lang, params)
        body = rendered_body if body is None else body
    reason = _skip_reason(user, category, push, now, force)
    state = Notification.Push.SKIPPED if reason else Notification.Push.PENDING
    if not inbox and reason:
        return None  # na inbox me dikhana hai, na push jaa sakta hai

    try:
        with transaction.atomic():
            notification = Notification.objects.create(
                user=user,
                category=category,
                kind=key,
                title=(title or "")[:TITLE_MAX],
                body=(body or "")[:BODY_MAX],
                url=url[:200],
                data=data or {},
                in_inbox=inbox,
                dedupe_key=dedupe_key,
                push_state=state,
                push_error=reason,
            )
    except IntegrityError:  # usi dedupe_key ka notification abhi kisi aur request ne bana diya
        return None
    if state == Notification.Push.PENDING:
        from .push import schedule_dispatch

        transaction.on_commit(schedule_dispatch)
    return notification


def notify_many(users, category: str, *, titles: dict, bodies: dict, url: str = "", data: dict | None = None,
                broadcast: Broadcast | None = None, now=None) -> int:
    """Bahut saare users ko ek saath (admin broadcast). titles/bodies: {"hinglish": .., "hi": .., "en": ..}."""
    users = list(users)
    if not users:
        return 0
    ids = [user.id for user in users]
    prefs = {pref.user_id: pref for pref in NotificationPreference.objects.filter(user_id__in=ids)}
    with_device = set(PushDevice.objects.filter(user_id__in=ids, is_active=True).values_list("user_id", flat=True))
    rows = []
    for user in users:
        profile = user.profile
        lang = profile.language or DEFAULT_LANG
        pref = prefs.get(user.id)
        reason = ""
        if not settings.PUSH_ENABLED:
            reason = "disabled"
        elif pref and category in (pref.muted or []):
            reason = "muted"
        elif user.id not in with_device:
            reason = "no_device"
        elif (pref.quiet_hours if pref else True) and in_quiet_hours(profile, now):
            reason = "quiet"
        rows.append(
            Notification(
                user=user,
                category=category,
                kind="broadcast" if broadcast else "",
                title=(_pick(titles, lang) or "")[:TITLE_MAX],
                body=(_pick(bodies, lang) or "")[:BODY_MAX],
                url=url[:200],
                data=data or {},
                broadcast=broadcast,
                push_state=Notification.Push.SKIPPED if reason else Notification.Push.PENDING,
                push_error=reason,
            )
        )
    Notification.objects.bulk_create(rows, batch_size=1000)
    if any(row.push_state == Notification.Push.PENDING for row in rows):
        from .push import schedule_dispatch

        transaction.on_commit(schedule_dispatch)
    return len(rows)


def all_langs(builder) -> dict:
    """{"hinglish": builder("hinglish"), "hi": .., "en": ..}: params me har bhasha ki value ke liye."""
    return {lang: builder(lang) for lang in LANGS}
