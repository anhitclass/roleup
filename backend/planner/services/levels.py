LEVEL_THRESHOLDS = [0, 1000, 3000, 7000, 15000]
DEFAULT_LEVEL_NAMES = ["Rookie", "Rising", "Pro", "Star", "Legend"]


def level_index(total_xp: int) -> int:
    index = 0
    for i, threshold in enumerate(LEVEL_THRESHOLDS):
        if total_xp >= threshold:
            index = i
    return index


def level_info(total_xp: int, level_names=None) -> dict:
    names = list(level_names or [])
    names += DEFAULT_LEVEL_NAMES[len(names):]
    index = level_index(total_xp)
    floor = LEVEL_THRESHOLDS[index]
    next_at = LEVEL_THRESHOLDS[index + 1] if index + 1 < len(LEVEL_THRESHOLDS) else None
    progress = 1.0 if next_at is None else (total_xp - floor) / (next_at - floor)
    return {
        "number": index + 1,
        "name": names[index],
        "next_name": names[index + 1] if next_at is not None else None,
        "xp_floor": floor,
        "next_at": next_at,
        "progress": round(progress, 3),
    }
