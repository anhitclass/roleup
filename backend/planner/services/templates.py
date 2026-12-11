"""
Bina AI key ke (ya AI fail hone par) persona ki task library se plan banata hai.
Output bhi wahi guardrails se guzarta hai jo AI plan ke liye hain.
"""
import random
from datetime import date

from core.i18n import builtin_task_text, persona_text, task_text, tr

from .guardrails import MAX_TASK_POINTS, MAX_TASKS, MIN_TASK_POINTS, MIN_TASKS, PILLARS, CleanTask, clean_plan
from .timeutils import busy_applies, from_min, offset, span, to_min

# Text core/i18n.py ke BUILTIN_TASKS se aata hai (teeno bhashaon me).
MORNING_ANCHOR = {"key": "anchor_morning", "builtin": True, "pillar": "discipline", "duration": 10, "points": 10, "proof": "none"}
NIGHT_ANCHOR = {"key": "anchor_night", "builtin": True, "pillar": "discipline", "duration": 10, "points": 15, "proof": "none"}
GENERIC_TASKS = [
    {"key": "generic_walk", "builtin": True, "pillar": "body", "duration": 15, "points": 15, "slot": "evening", "proof": "steps"},
    {"key": "generic_read", "builtin": True, "pillar": "mind", "duration": 15, "points": 15, "slot": "night", "proof": "none"},
    {"key": "generic_top3", "builtin": True, "pillar": "discipline", "duration": 10, "points": 10, "slot": "night", "proof": "none"},
]

EXTRA_TASKS = {"easy": 3, "normal": 4, "pro": 5}
DURATION_SCALE = {"easy": 0.75, "normal": 1.0, "pro": 1.25}
GAP = 10
SLOT_ORDER = {"morning": 0, "night": 1, "evening": 2, "any": 3}
SLOT_PIVOT = {"any": 0.35, "evening": 0.55}


def _round5(value: float) -> int:
    return max(5, int(round(value / 5.0)) * 5)


def _ceil5(value: float) -> int:
    return int(-(-value // 5) * 5)


def _floor5(value: float) -> int:
    return int(value // 5 * 5)


def _subtract(intervals: list[list[int]], cut_start: int, cut_end: int) -> list[list[int]]:
    result = []
    for start, end in intervals:
        if cut_end <= start or cut_start >= end:
            result.append([start, end])
            continue
        if start < cut_start:
            result.append([start, cut_start])
        if cut_end < end:
            result.append([cut_end, end])
    return result


def free_intervals(profile, day: date) -> list[list[int]]:
    """Uthne ke baad ke minutes me khaali time ke tukde [start, end)."""
    awake = span(profile.wake_time, profile.sleep_time)
    intervals = [[0, awake]]
    if busy_applies(profile, day):
        busy_start = offset(profile.busy_start, profile.wake_time)
        busy_end = busy_start + span(profile.busy_start, profile.busy_end)
        # 30 min taiyar hone ke, 45 min aane-jaane aur aaram ke
        intervals = _subtract(intervals, busy_start - 30, busy_end + 45)
    return intervals


def _is_free(intervals: list[list[int]], start: int, end: int) -> bool:
    return any(begin <= start and end <= finish for begin, finish in intervals)


def _anchors(profile, intervals: list[list[int]], awake: int):
    """Subah aur raat ke fixed habits, agar wo busy time me na padein."""
    items = []
    if _is_free(intervals, 0, MORNING_ANCHOR["duration"]):
        items.append((0, MORNING_ANCHOR))
        intervals = _subtract(intervals, -GAP, MORNING_ANCHOR["duration"] + GAP)
    night = _floor5(awake - 30)
    if _is_free(intervals, night, night + NIGHT_ANCHOR["duration"]):
        items.append((night, NIGHT_ANCHOR))
        intervals = _subtract(intervals, night - GAP, awake + 1)
    return items, intervals


def _place(intervals: list[list[int]], duration: int, slot: str, awake: int) -> int | None:
    fits = [i for i, (start, end) in enumerate(intervals) if end - _ceil5(start) >= duration]
    if not fits:
        return None
    if slot == "morning":
        index = fits[0]
        start = _ceil5(intervals[index][0])
    elif slot == "night":
        index = fits[-1]
        start = _floor5(intervals[index][1] - duration)
    else:
        pivot = _ceil5(awake * SLOT_PIVOT.get(slot, 0.35))
        later = [i for i in fits if intervals[i][1] - max(_ceil5(intervals[i][0]), pivot) >= duration]
        if later:
            index = later[0]
            start = max(_ceil5(intervals[index][0]), pivot)
        else:
            index = fits[-1]
            start = _ceil5(intervals[index][0])

    begin, end = intervals[index]
    pieces = []
    if start - GAP > begin:
        pieces.append([begin, start - GAP])
    if start + duration + GAP < end:
        pieces.append([start + duration + GAP, end])
    intervals[index:index + 1] = pieces
    return start


def coach_message(profile, persona, rng: random.Random, adjust: str) -> str:
    lang = profile.language
    lines = (persona_text(persona, lang)["coach_lines"] if persona else None) or [tr("coach_default", lang)]
    message = rng.choice(lines)
    if adjust == "comeback":
        message = tr("coach_comeback", lang)
    elif adjust == "easier":
        message += tr("coach_easier", lang)
    elif adjust == "harder":
        message += tr("coach_harder", lang)
    if profile.sleep_hours() < 7:
        message += tr("coach_sleep", lang)
    return message[:400]


def _text(task: dict, persona, lang: str) -> tuple[str, str]:
    if task.get("builtin"):
        title, why = builtin_task_text(task["key"], lang)
    else:
        title, why = task_text(persona, task, lang)
    if task.get("levelup"):
        title = tr("levelup_title", lang, title=title)
    return title, why


def _raw(profile, persona, start_offset: int, task: dict) -> dict:
    clock = from_min(to_min(profile.wake_time) + start_offset)
    title, why = _text(task, persona, profile.language)
    return {
        "time": clock.strftime("%H:%M"),
        "title": title,
        "why": why,
        "pillar": task["pillar"],
        "duration_min": task["duration"],
        "points": task["points"],
        "proof": task.get("proof", "none"),
    }


def generate_template_plan(profile, persona, day: date, adjust: str = "same", variant: int = 0):
    rng = random.Random(f"{profile.user_id}-{day.isoformat()}-{variant}")
    library = [dict(task) for task in (persona.task_library if persona else [])] or [dict(t) for t in GENERIC_TASKS]

    from journeys.services import planner_stage

    stage = planner_stage(profile, day)
    journey_task = None
    if stage:
        # A curated, non-strenuous learning action, using the same scheduler and guardrails.
        title = stage["action"]
        why = "Build toward your current journey milestone."
        if profile.language == "hi":
            title, why = "अपने वर्तमान लक्ष्य की ओर एक छोटा अभ्यास करें", "अपने वर्तमान पड़ाव की दिशा में आगे बढ़ें।"
        elif profile.language == "hinglish":
            title, why = "Apne current goal ke liye ek chhota practice step lo", "Apne current milestone ki taraf progress karo."
        journey_task = {"key": "journey_practice", "title": title, "why": why, "pillar": stage["pillar"], "duration": 10, "points": 10, "slot": "any", "proof": "note"}
        library.append(journey_task)

    count = EXTRA_TASKS.get(profile.intensity, 4)
    scale = DURATION_SCALE.get(profile.intensity, 1.0)
    if adjust in ("easier", "comeback"):
        count, scale = max(2, count - 1), scale * 0.8
    elif adjust == "harder":
        count = min(count + 1, MAX_TASKS - 2)

    awake = span(profile.wake_time, profile.sleep_time)
    anchors, intervals = _anchors(profile, free_intervals(profile, day), awake)
    min_extra = max(0, MIN_TASKS - len(anchors))

    focus = (persona.pillar_focus if persona else None) or {pillar: 1 for pillar in PILLARS}
    pillars = [pillar for pillar, weight in focus.items() if weight > 0] or list(PILLARS)
    weights = [focus.get(pillar, 1) for pillar in pillars]

    def scaled(task: dict) -> int:
        return _round5(task["duration"] * scale)

    pool = library[:]
    rng.shuffle(pool)
    budget = profile.free_minutes
    selected: list[dict] = []
    while len(selected) < count and pool:
        # Itna time bachao ki kam se kam MIN_TASKS pure ho sakein.
        smallest = min(scaled(task) for task in pool)
        cap = budget - max(0, min_extra - len(selected) - 1) * smallest
        fitting = [task for task in pool if scaled(task) <= cap]
        if not fitting:
            break
        pillar = rng.choices(pillars, weights=weights)[0]
        options = [task for task in fitting if task["pillar"] == pillar] or fitting
        template = journey_task if journey_task in fitting else options[0]
        pool.remove(template)
        duration = scaled(template)
        points = round(template["points"] * (duration / template["duration"]) ** 0.5)
        selected.append({**template, "duration": duration, "points": max(MIN_TASK_POINTS, min(MAX_TASK_POINTS, points))})
        budget -= duration

    if adjust == "harder" and selected:
        top = max(selected, key=lambda task: task["points"])
        top["levelup"] = True
        top["points"] = min(MAX_TASK_POINTS, top["points"] + 5)

    placed = list(anchors)
    for task in sorted(selected, key=lambda t: SLOT_ORDER.get(t.get("slot", "any"), 3)):
        start = _place(intervals, task["duration"], task.get("slot", "any"), awake)
        if start is not None:
            placed.append((start, task))

    raw = [_raw(profile, persona, start, task) for start, task in placed]
    tasks, _notes = clean_plan(raw, profile, day)
    return tasks, coach_message(profile, persona, rng, adjust)


def minimal_plan(profile, day: date) -> tuple[list[CleanTask], str]:
    """Aakhri fallback (jaise jab din me khaali time hi na ho). Validation ke bina."""
    awake = span(profile.wake_time, profile.sleep_time)
    anchors, intervals = _anchors(profile, free_intervals(profile, day), awake)
    items = list(anchors)
    walk = GENERIC_TASKS[0]
    start = _place(intervals, walk["duration"], "evening", awake)
    items.append((start if start is not None else _floor5(awake / 2), walk))
    items.sort(key=lambda item: item[0])
    tasks = []
    for start, item in items:
        title, why = _text(item, None, profile.language)
        tasks.append(
            CleanTask(
                time=from_min(to_min(profile.wake_time) + start),
                title=title,
                why=why,
                pillar=item["pillar"],
                duration_min=item["duration"],
                points=item["points"],
                proof=item.get("proof", "none"),
            )
        )
    return tasks, tr("coach_minimal", profile.language)
