from datetime import date, datetime, time, timedelta

from django.utils import timezone


def to_min(value: time) -> int:
    return value.hour * 60 + value.minute


def from_min(minutes: int) -> time:
    minutes %= 1440
    return time(minutes // 60, minutes % 60)


def span(start: time, end: time) -> int:
    """start se end tak kitne minute (raat 12 ke paar bhi sahi)."""
    return (to_min(end) - to_min(start)) % 1440


def offset(value: time, start: time) -> int:
    """start ke baad value kitne minute par hai."""
    return (to_min(value) - to_min(start)) % 1440


def busy_applies(profile, day: date) -> bool:
    """College/office ka time Monday se Saturday lagu hota hai, Sunday free."""
    return bool(profile.busy_start and profile.busy_end) and day.weekday() < 6


def overlaps_busy(start: time, duration: int, profile) -> bool:
    busy_len = span(profile.busy_start, profile.busy_end)
    if offset(start, profile.busy_start) < busy_len:
        return True
    return offset(profile.busy_start, start) < duration


def day_start_for(profile) -> time:
    """User ka 'din' kab shuru hota hai. Raat 2 baje tak jaagne wale ka din abhi khatam nahi hua."""
    return from_min(max(0, min(to_min(profile.wake_time) - 120, 240)))


def user_today(profile, now: datetime | None = None) -> date:
    now = timezone.localtime(now) if now else timezone.localtime()
    if now.time() < day_start_for(profile):
        return now.date() - timedelta(days=1)
    return now.date()


def task_datetime(plan_date: date, task_time: time, profile) -> datetime:
    day = plan_date + timedelta(days=1) if task_time < day_start_for(profile) else plan_date
    return timezone.make_aware(datetime.combine(day, task_time))
