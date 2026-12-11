"""
Play Store ke liye public pages: Privacy Policy, Terms of Use aur account delete karne ka web page.
English default hai; ?lang=hi se Hindi.
"""
from django.conf import settings
from django.contrib.auth import authenticate
from django.core.cache import cache
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_http_methods

PAGE_TITLES = {
    "privacy": {"en": "Privacy Policy", "hi": "प्राइवेसी पॉलिसी"},
    "terms": {"en": "Terms of Use", "hi": "उपयोग की शर्तें"},
    "delete": {"en": "Delete your account", "hi": "अपना अकाउंट डिलीट करें"},
}
DELETE_ERRORS = {
    "wrong": {"en": "Wrong username or password.", "hi": "यूज़रनेम या पासवर्ड ग़लत है।"},
    "confirm": {"en": "Please tick the confirmation box.", "hi": "कृपया पुष्टि वाला बॉक्स टिक करें।"},
    "too_many": {
        "en": "Too many attempts. Please try again in 10 minutes.",
        "hi": "बहुत ज़्यादा कोशिशें हो गईं। 10 मिनट बाद फिर कोशिश करें।",
    },
}
MAX_ATTEMPTS = 5
LOCK_SECONDS = 600


def page_lang(request) -> str:
    value = request.POST.get("lang") or request.GET.get("lang")
    return "hi" if value == "hi" else "en"


def legal_context(lang: str, page: str) -> dict:
    owner = settings.LEGAL_OWNER_NAME.strip()
    email = settings.LEGAL_CONTACT_EMAIL.strip()
    return {
        "lang": lang,
        "page": page,
        "page_title": PAGE_TITLES[page][lang],
        "app_name": settings.APP_NAME,
        "owner": owner or "[OWNER NAME]",
        "email": email or "[CONTACT EMAIL]",
        "effective_date": settings.LEGAL_EFFECTIVE_DATE,
        "jurisdiction": settings.LEGAL_JURISDICTION,
        "missing_settings": not (owner and email),
    }


@require_GET
def privacy(request):
    lang = page_lang(request)
    context = {**legal_context(lang, "privacy"), "content_template": f"legal/content/privacy_{lang}.html"}
    return render(request, "legal/page.html", context)


@require_GET
def terms(request):
    lang = page_lang(request)
    context = {**legal_context(lang, "terms"), "content_template": f"legal/content/terms_{lang}.html"}
    return render(request, "legal/page.html", context)


@require_http_methods(["GET", "POST"])
def delete_account(request):
    """Google Play ki shart: app ke bahar se bhi account delete karne ka raasta."""
    lang = page_lang(request)
    context = legal_context(lang, "delete")
    status = 200
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        key = f"legal-delete:{request.META.get('REMOTE_ADDR', 'unknown')}:{username.lower()}"
        attempts = cache.get(key, 0)
        if attempts >= MAX_ATTEMPTS:
            context["error"], status = DELETE_ERRORS["too_many"][lang], 429
        elif request.POST.get("confirm") != "yes":
            context["error"], status = DELETE_ERRORS["confirm"][lang], 400
        else:
            user = authenticate(request, username=username, password=password)
            if user is None:
                cache.set(key, attempts + 1, LOCK_SECONDS)
                context["error"], status = DELETE_ERRORS["wrong"][lang], 400
            else:
                user.delete()
                cache.delete(key)
                context["deleted"] = True
    return render(request, "legal/delete_account.html", context, status=status)
