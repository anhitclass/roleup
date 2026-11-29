"""
Posts aur chat ke liye basic safety filter: gaali-galoch, aur phone number, email ya link
(strangers ke beech scam aur personal info share hone se bachane ke liye).
"""
import re

_WORDS = [
    "fuck", "fucker", "fucking", "motherfucker", "shit", "bitch", "bastard", "asshole", "slut", "whore", "cunt",
    "dick", "porn", "nude", "nudes",
    "chutiya", "chutiye", "chootiya", "madarchod", "maderchod", "behenchod", "bhenchod", "bhosdi", "bhosdike",
    "bhosdiwale", "gandu", "gaandu", "randi", "harami", "lund", "lauda", "lawda", "lodu",
]
_DEVANAGARI = ["चूतिया", "चुतिया", "मादरचोद", "बहनचोद", "भोसड़ी", "भोसडी", "गांडू", "गाँडू", "रंडी", "हरामी", "लौड़ा", "लंड"]

_OFFENSIVE = re.compile(r"\b(" + "|".join(_WORDS) + r")\b", re.IGNORECASE)
_LINK = re.compile(r"(https?://|www\.)|\b[\w-]+\.(com|in|net|org|io|app|xyz|link|ly|me|co)\b", re.IGNORECASE)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_PHONE = re.compile(r"(?:\d[\s-]?){10,}")


def check_text(text: str) -> str | None:
    """Problem ho toh message ka code (core/i18n.py), warna None."""
    if _OFFENSIVE.search(text) or any(word in text for word in _DEVANAGARI):
        return "ugc_offensive"
    if _EMAIL.search(text) or _LINK.search(text) or _PHONE.search(text):
        return "ugc_contact"
    return None
