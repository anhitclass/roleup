"""
Pending notifications ko Expo ke through phones par bhejna, aur baad me receipts check karna.

- Request ke andar `notify()` sirf DB me row banata hai; commit ke baad `schedule_dispatch()` ek background
  thread me bhejta hai, taaki API ka jawab push ki wajah se slow na ho.
- `python manage.py notifications_tick` (cron, har 5 minute) atke hue pushes dobara bhejta hai, receipts
  check karta hai aur scheduled reminders banata hai.
"""
import logging
import threading
from collections import defaultdict
from datetime import timedelta

from django.conf import settings
from django.db import connections, transaction
from django.db.models import F, Q
from django.utils import timezone

from .categories import channel_for, priority_for
from .expo import MAX_MESSAGES_PER_REQUEST, MAX_RECEIPTS_PER_REQUEST, ExpoTransportError, get_receipts, send_messages
from .models import Notification, PushDevice, PushTicket

logger = logging.getLogger(__name__)

BATCH_SIZE = 100
MAX_ATTEMPTS = 3
STALE_AFTER = timedelta(minutes=10)
RETRY_DELAY = timedelta(minutes=2)  # network fail hone par dobara koshish se pehle
RECEIPT_DELAY = timedelta(minutes=15)
GIVE_UP_RECEIPT_AFTER = timedelta(days=1)

_lock = threading.Lock()
_running = False
_again = False


def schedule_dispatch() -> None:
    """Commit ke baad chalta hai. PUSH_DISPATCH: "thread" (default), "sync" (turant isi request me) ya "off" (sirf cron)."""
    global _running, _again
    mode = settings.PUSH_DISPATCH
    if mode == "off" or not settings.PUSH_ENABLED:
        return
    if mode == "sync":
        dispatch_pending()
        return
    with _lock:
        if _running:
            _again = True
            return
        _running = True
    threading.Thread(target=_worker, name="push-dispatch", daemon=True).start()


def _worker() -> None:
    global _running, _again
    try:
        while True:
            try:
                dispatch_pending()
            except Exception:  # thread kabhi crash na ho; cron baad me dobara bhejega
                logger.exception("Push dispatch fail hua")
            with _lock:
                if not _again:
                    _running = False
                    return
                _again = False
    finally:
        connections.close_all()


def reset_stale(now=None) -> int:
    """Jo push 10 minute se "sending" me atke hain (jaise server restart), unhe dobara queue me daalo."""
    now = now or timezone.now()
    stale = Notification.objects.filter(push_state=Notification.Push.SENDING, push_started_at__lt=now - STALE_AFTER)
    failed = stale.filter(push_attempts__gte=MAX_ATTEMPTS).update(push_state=Notification.Push.FAILED, push_error="stuck")
    retried = stale.update(push_state=Notification.Push.PENDING)
    return failed + retried


def dispatch_pending(max_batches: int = 50) -> int:
    """Queue ke pending notifications bhejo. Lautata hai: kitne notification kam se kam ek phone tak gaye."""
    if not settings.PUSH_ENABLED:
        return 0
    reset_stale()
    delivered = 0
    for _ in range(max_batches):
        retry_before = timezone.now() - RETRY_DELAY
        with transaction.atomic():
            batch = list(
                Notification.objects.select_for_update(skip_locked=True)
                .filter(push_state=Notification.Push.PENDING)
                .filter(Q(push_started_at__isnull=True) | Q(push_started_at__lt=retry_before))
                .order_by("id")[:BATCH_SIZE]
            )
            if not batch:
                break
            Notification.objects.filter(id__in=[n.id for n in batch]).update(
                push_state=Notification.Push.SENDING,
                push_attempts=F("push_attempts") + 1,
                push_started_at=timezone.now(),
            )
        delivered += _send(batch)
    return delivered


def build_message(notification: Notification, device: PushDevice) -> dict:
    data = {
        **(notification.data or {}),
        "notification_id": notification.id,
        "category": notification.category,
        "url": notification.url,
    }
    message = {
        "to": device.token,
        "title": notification.title,
        "body": notification.body,
        "data": data,
        "sound": "default",
        "channelId": channel_for(notification.category),
        "priority": priority_for(notification.category),
    }
    if notification.category == "chat" and data.get("conversation_id"):
        message["threadId"] = f"chat-{data['conversation_id']}"
    return message


def _send(batch: list[Notification]) -> int:
    devices: dict[int, list[PushDevice]] = defaultdict(list)
    for device in PushDevice.objects.filter(user_id__in={n.user_id for n in batch}, is_active=True):
        devices[device.user_id].append(device)

    pairs: list[tuple[Notification, PushDevice]] = []
    no_device: list[int] = []
    for notification in batch:
        user_devices = devices.get(notification.user_id) or []
        if not user_devices:
            no_device.append(notification.id)
        pairs.extend((notification, device) for device in user_devices)
    if no_device:
        Notification.objects.filter(id__in=no_device).update(push_state=Notification.Push.SKIPPED, push_error="no_device")

    outcome: dict[int, dict] = defaultdict(lambda: {"ok": 0, "errors": [], "retry": False})
    tickets: list[PushTicket] = []
    dead_devices: dict[int, str] = {}
    for start in range(0, len(pairs), MAX_MESSAGES_PER_REQUEST):
        chunk = pairs[start:start + MAX_MESSAGES_PER_REQUEST]
        try:
            response = send_messages([build_message(n, d) for n, d in chunk])
        except ExpoTransportError as exc:
            logger.warning("Expo tak nahi pahunch paye: %s", exc)
            for notification, _device in chunk:
                outcome[notification.id]["retry"] = True
                outcome[notification.id]["errors"].append(f"network: {exc}"[:120])
            continue
        results = response.get("data")
        if not isinstance(results, list) or len(results) != len(chunk):
            errors = response.get("errors") or [{"message": "unexpected response"}]
            message = str(errors[0].get("code") or errors[0].get("message") or "error")[:120]
            logger.error("Expo ne request mana ki: %s", errors)
            for notification, _device in chunk:
                outcome[notification.id]["errors"].append(message)
            continue
        for (notification, device), ticket in zip(chunk, results):
            status = ticket.get("status", "error")
            error = str((ticket.get("details") or {}).get("error") or "")[:60]
            tickets.append(
                PushTicket(
                    notification=notification,
                    device=device,
                    ticket_id=str(ticket.get("id") or "")[:80],
                    status=status,
                    error=error,
                    message=str(ticket.get("message") or "")[:200],
                )
            )
            if status == "ok":
                outcome[notification.id]["ok"] += 1
            else:
                outcome[notification.id]["errors"].append(error or str(ticket.get("message") or "error")[:60])
                if error == "DeviceNotRegistered":
                    dead_devices[device.id] = error

    if tickets:
        PushTicket.objects.bulk_create(tickets)
    for device_id, error in dead_devices.items():
        PushDevice.objects.filter(id=device_id).update(is_active=False, last_error=error)

    delivered = 0
    now = timezone.now()
    by_id = {n.id: n for n in batch}
    for notification_id, result in outcome.items():
        notification = by_id[notification_id]
        if result["ok"]:
            delivered += 1
            Notification.objects.filter(id=notification_id).update(
                push_state=Notification.Push.SENT, pushed_at=now, push_error="; ".join(result["errors"])[:200]
            )
        elif result["retry"] and notification.push_attempts + 1 < MAX_ATTEMPTS:
            Notification.objects.filter(id=notification_id).update(
                push_state=Notification.Push.PENDING, push_error="; ".join(result["errors"])[:200]
            )
        else:
            Notification.objects.filter(id=notification_id).update(
                push_state=Notification.Push.FAILED, push_error="; ".join(result["errors"])[:200] or "failed"
            )
    return delivered


def check_receipts(now=None) -> int:
    """Expo receipts: phone tak pahuncha ya nahi. Band ho chuke phones (DeviceNotRegistered) hata deta hai."""
    if not settings.PUSH_ENABLED:
        return 0
    now = now or timezone.now()
    tickets = list(
        PushTicket.objects.filter(status="ok", receipt_status="", created_at__lt=now - RECEIPT_DELAY)
        .exclude(ticket_id="")
        .order_by("id")[:MAX_RECEIPTS_PER_REQUEST]
    )
    if not tickets:
        return 0
    try:
        response = get_receipts([ticket.ticket_id for ticket in tickets])
    except ExpoTransportError as exc:
        logger.warning("Receipts nahi mile: %s", exc)
        return 0
    receipts = response.get("data") or {}
    checked = 0
    for ticket in tickets:
        receipt = receipts.get(ticket.ticket_id)
        if receipt is None:
            if ticket.created_at < now - GIVE_UP_RECEIPT_AFTER:
                ticket.receipt_status, ticket.checked_at = "unknown", now
                ticket.save(update_fields=["receipt_status", "checked_at"])
            continue
        checked += 1
        ticket.receipt_status = receipt.get("status", "error")
        ticket.receipt_error = str((receipt.get("details") or {}).get("error") or receipt.get("message") or "")[:60]
        ticket.checked_at = now
        ticket.save(update_fields=["receipt_status", "receipt_error", "checked_at"])
        if ticket.receipt_error == "DeviceNotRegistered" and ticket.device_id:
            PushDevice.objects.filter(id=ticket.device_id).update(is_active=False, last_error="DeviceNotRegistered")
        elif ticket.receipt_status == "error":
            logger.warning("Push receipt error %s: %s", ticket.ticket_id, ticket.receipt_error)
    return checked
