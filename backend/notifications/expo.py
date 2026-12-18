"""Expo Push API se baat (https://docs.expo.dev/push-notifications/sending-notifications/)."""
import json
import logging
import urllib.error
import urllib.request

from django.conf import settings

logger = logging.getLogger(__name__)

MAX_MESSAGES_PER_REQUEST = 100
MAX_RECEIPTS_PER_REQUEST = 1000


class ExpoTransportError(Exception):
    """Network ya Expo server ki dikkat: baad me dobara koshish karni chahiye."""


def _headers() -> dict:
    headers = {"Accept": "application/json", "Content-Type": "application/json"}
    if settings.EXPO_ACCESS_TOKEN:
        headers["Authorization"] = f"Bearer {settings.EXPO_ACCESS_TOKEN}"
    return headers


def post_json(url: str, payload, timeout: float = 15) -> dict:
    request = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=_headers(), method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        if exc.code == 429 or exc.code >= 500:
            raise ExpoTransportError(f"HTTP {exc.code}") from exc
        try:
            return json.loads(body)
        except ValueError:
            raise ExpoTransportError(f"HTTP {exc.code}: {body[:120]}") from exc
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        raise ExpoTransportError(str(exc)[:150]) from exc


def send_messages(messages: list[dict]) -> dict:
    """Ek request me 100 tak messages. Jawab: {"data": [ticket, ...]} ya {"errors": [...]}."""
    return post_json(settings.EXPO_PUSH_URL, messages)


def get_receipts(ticket_ids: list[str]) -> dict:
    return post_json(settings.EXPO_RECEIPTS_URL, {"ids": ticket_ids})


def is_expo_token(token: str) -> bool:
    return (token.startswith("ExponentPushToken[") or token.startswith("ExpoPushToken[")) and token.endswith("]")
