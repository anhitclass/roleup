"""
AI (ya template) ke har plan par safety aur realism ke rules.
Plan save hone se pehle yahan se guzarta hai.
"""
import re
from dataclasses import dataclass
from datetime import date, time

from .timeutils import busy_applies, offset, overlaps_busy, span

PILLARS = ("body", "mind", "skill", "discipline")
PROOFS = ("none", "note", "photo", "steps")
MIN_TASKS = 3
MAX_TASKS = 8
MIN_TASK_POINTS = 5
MAX_TASK_POINTS = 30
MAX_PLAN_POINTS = 130
MIN_DURATION = 5
MAX_DURATION = 120
EXTRA_MINUTES = 30  # uthne/sone jaise chhote habits ke liye free time ke upar

_UNSAFE = re.compile(
    "|".join(
        [
            r"crash\s*diet",
            r"\bfasting\b",
            r"\bfast\s+(rakh\w*|kar\w*)",
            r"\bup[vw]aa?s\b",
            r"\bskip\w*\s+(the\s+)?(breakfast|lunch|dinner|meals?|khana)",
            r"\b(breakfast|lunch|dinner|meals?|khana)\s+(skip|chhod)\w*",
            r"\bsteroids?\b",
            r"\bsupplements?\b",
            r"\bwhey\b",
            r"pre[-\s]?workout\s+(powder|drink|supplement)",
            r"fat\s*burn(er|ing\s+pills?)",
            r"\blaxatives?\b",
            r"diet\s*pills?",
            r"\bstarv\w*",
            r"\bpurg\w*",
            r"\bvomit\w*",
            r"\b\d{3,4}\s*(k?cal|calories)\b",
            r"\bcalorie\s+(deficit|limit|target)",
        ]
    ),
    re.IGNORECASE,
)


@dataclass
class CleanTask:
    time: time
    title: str
    why: str
    pillar: str
    duration_min: int
    points: int
    proof: str


class PlanRejected(Exception):
    pass


def is_unsafe(text: str) -> bool:
    return bool(_UNSAFE.search(text or ""))


def parse_time(value) -> time | None:
    if isinstance(value, time):
        return value.replace(second=0, microsecond=0)
    if not isinstance(value, str):
        return None
    match = re.fullmatch(r"\s*(\d{1,2}):(\d{2})(?::\d{2})?\s*", value)
    if not match:
        return None
    hours, minutes = int(match.group(1)), int(match.group(2))
    if hours > 23 or minutes > 59:
        return None
    return time(hours, minutes)


def _to_int(value, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, value))


def clean_plan(raw_tasks, profile, day: date) -> tuple[list[CleanTask], list[str]]:
    """Plan ko check aur repair karta hai. Bekaar plan par PlanRejected."""
    if not isinstance(raw_tasks, list):
        raise PlanRejected("tasks ek list honi chahiye")

    notes: list[str] = []
    awake = span(profile.wake_time, profile.sleep_time)
    check_busy = busy_applies(profile, day)
    seen: set[str] = set()
    tasks: list[CleanTask] = []

    for item in raw_tasks[:15]:
        if not isinstance(item, dict):
            notes.append("galat format wala task hataya")
            continue
        title = " ".join(str(item.get("title", "")).split())[:140]
        why = " ".join(str(item.get("why", "")).split())[:240]
        start = parse_time(item.get("time"))
        pillar = str(item.get("pillar", "")).strip().lower()
        proof = str(item.get("proof", "none")).strip().lower()

        if not title or start is None:
            notes.append("bina title ya time wala task hataya")
            continue
        if title.lower() in seen:
            continue
        if pillar not in PILLARS:
            notes.append(f"galat pillar wala task hataya: {title}")
            continue
        if proof not in PROOFS:
            proof = "none"
        if is_unsafe(f"{title} {why}"):
            notes.append(f"unsafe task hataya: {title}")
            continue

        duration = _clamp(_to_int(item.get("duration_min"), 15), MIN_DURATION, MAX_DURATION)
        points = _clamp(_to_int(item.get("points"), 10), MIN_TASK_POINTS, MAX_TASK_POINTS)

        if offset(start, profile.wake_time) + duration > awake:
            notes.append(f"neend ke time wala task hataya: {title}")
            continue
        if check_busy and overlaps_busy(start, duration, profile):
            notes.append(f"busy time wala task hataya: {title}")
            continue

        seen.add(title.lower())
        tasks.append(CleanTask(start, title, why, pillar, duration, points, proof))

    if len(tasks) > MAX_TASKS:
        tasks.sort(key=lambda task: task.points, reverse=True)
        tasks = tasks[:MAX_TASKS]
        notes.append("zyada tasks the, kuch hataye")

    budget = profile.free_minutes + EXTRA_MINUTES
    while sum(task.duration_min for task in tasks) > budget and len(tasks) > MIN_TASKS:
        longest = max(tasks, key=lambda task: task.duration_min)
        tasks.remove(longest)
        notes.append(f"free time se bahar tha: {longest.title}")

    if len(tasks) < MIN_TASKS:
        raise PlanRejected(
            f"sirf {len(tasks)} valid tasks bache, kam se kam {MIN_TASKS} chahiye. " + "; ".join(notes)
        )
    if sum(task.duration_min for task in tasks) > budget:
        raise PlanRejected("tasks user ke free time me fit nahi hote")

    total = sum(task.points for task in tasks)
    if total > MAX_PLAN_POINTS:
        factor = MAX_PLAN_POINTS / total
        for task in tasks:
            task.points = max(MIN_TASK_POINTS, int(task.points * factor))
        while sum(task.points for task in tasks) > MAX_PLAN_POINTS:
            biggest = max(tasks, key=lambda task: task.points)
            if biggest.points <= MIN_TASK_POINTS:
                break
            biggest.points -= 1

    tasks.sort(key=lambda task: offset(task.time, profile.wake_time))
    return tasks, notes
