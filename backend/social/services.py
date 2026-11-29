from datetime import date, timedelta

from django.db.models import Q

from competition.badges import BADGES
from competition.models import LeagueMembership
from core.i18n import badge_text, month_label, persona_level_names, tr

from .models import Block, Post

# Competitor chat ka rule: 7 din ka streak YA 1000 XP (Level 2) ke baad chat khulti hai.
CHAT_UNLOCK_STREAK = 7
CHAT_UNLOCK_XP = 1000
# In achievements ki post apne aap Home feed par jaati hai.
SHAREABLE_BADGES = {"streak_7", "streak_30", "streak_100", "weekly_champion"}


def blocked_ids(user) -> set[int]:
    """Jinhe maine block kiya, ya jinhone mujhe."""
    pairs = Block.objects.filter(Q(blocker=user) | Q(blocked=user)).values_list("blocker_id", "blocked_id")
    return {blocked if blocker == user.id else blocker for blocker, blocked in pairs}


def is_blocked(first, second) -> bool:
    return Block.objects.filter(
        Q(blocker=first, blocked=second) | Q(blocker=second, blocked=first)
    ).exists()


def chat_unlocked(profile, today: date) -> bool:
    return profile.effective_streak(today) >= CHAT_UNLOCK_STREAK or profile.total_xp >= CHAT_UNLOCK_XP


def league_id_for(user, day: date):
    week = day - timedelta(days=day.weekday())
    return LeagueMembership.objects.filter(user=user, week_start=week).values_list("league_id", flat=True).first()


def share_achievement(user, profile, meta: dict) -> None:
    if profile.solo_mode or not profile.share_achievements:
        return
    Post.objects.create(user=user, kind=Post.Kind.ACHIEVEMENT, meta=meta)


def achievement_text(post, lang: str) -> tuple[str, str, str]:
    """(text, emoji, style). Text dekhne wale ki bhasha me banta hai."""
    name = post.user.username
    meta = post.meta or {}
    if meta.get("type") == "level":
        persona = post.user.profile.persona
        names = persona_level_names(persona, lang)
        number = min(max(int(meta.get("number", 1)), 1), len(names))
        emoji = persona.emoji if persona else "⭐"
        return tr("ach_level", lang, name=name, level=names[number - 1], emoji=emoji), emoji, "level"
    if meta.get("type") == "challenge":
        from arena.models import Challenge

        challenge = Challenge.objects.filter(slug=meta.get("slug", "")).first()
        texts = (challenge.texts.get(lang) or challenge.texts.get("hinglish") or {}) if challenge else {}
        emoji = challenge.emoji if challenge else "🎯"
        return tr("ach_challenge", lang, name=name, title=texts.get("title", ""), emoji=emoji), emoji, "level"
    if meta.get("type") == "season":
        return tr("ach_season", lang, name=name, season=month_label(str(meta.get("season", "")), lang)), "🥇", "gold"
    code = str(meta.get("code", ""))
    if code == "duel_winner":
        return tr("ach_duel", lang, name=name), "⚔️", "fire"
    if code == "weekly_champion":
        return tr("ach_champion", lang, name=name), "🏆", "gold"
    if code.startswith("streak_"):
        return tr("ach_streak", lang, name=name, n=code.split("_", 1)[1]), "🔥", "fire"
    if code in BADGES:
        emoji = BADGES[code]["emoji"]
        return tr("ach_badge", lang, name=name, badge=badge_text(code, lang)[0], emoji=emoji), emoji, "gold"
    return name, "🎖️", "gold"
