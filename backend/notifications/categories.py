"""
Notification ki categories. User app me har category ka push alag se on/off kar sakta hai.
`channel` Android notification channel hai (app me same ID ke channels bante hain, mobile/src/lib/push.ts).
Naam aur description core/i18n.py me `ncat_<key>` aur `ncat_<key>_d` se teeno bhashaon me aate hain.
"""

CATEGORIES = {
    "daily": {"channel": "reminders"},
    "tasks": {"channel": "reminders"},
    "streak": {"channel": "reminders"},
    "league": {"channel": "competition"},
    "duels": {"channel": "competition", "priority": "high"},
    "chat": {"channel": "chat", "priority": "high"},
    "social": {"channel": "social"},
    "squad": {"channel": "competition"},
    "challenges": {"channel": "reminders"},
    "goals": {"channel": "reminders"},
    "rewards": {"channel": "competition"},
    "announcements": {"channel": "announcements"},
}

ANDROID_CHANNELS = ("reminders", "competition", "chat", "social", "announcements")


def channel_for(category: str) -> str:
    return CATEGORIES.get(category, {}).get("channel", "announcements")


def priority_for(category: str) -> str:
    return CATEGORIES.get(category, {}).get("priority", "default")
