"""
RoleUp backend settings.

Sab secret aur environment-specific values .env file se aati hain (dekho .env.example).
"""
import os
from datetime import timedelta
from pathlib import Path

import dj_database_url
from corsheaders.defaults import default_headers
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_list(name: str) -> list[str]:
    return [item.strip() for item in os.environ.get(name, "").split(",") if item.strip()]


DEBUG = env_bool("DJANGO_DEBUG", False)

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "dev-only-insecure-key-do-not-use-in-production"
    else:
        raise ImproperlyConfigured(
            ".env file nahi mili (ya usme DJANGO_DEBUG=True nahi hai). Local testing ke liye backend "
            "folder me `cp .env.example .env` chalao (Windows: `copy .env.example .env`). "
            "Production server par DJANGO_SECRET_KEY set karna zaroori hai."
        )

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS")
if DEBUG and not ALLOWED_HOSTS:
    # Local development: phone se LAN IP par request aayegi, isliye sab allow.
    ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "corsheaders",
    "accounts",
    "personas",
    "planner",
    "competition",
    "legal",
    "social",
    "arena",
    "journeys",
    "notifications",
    "adminpanel",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# ---- Database ----
# Production: PostgreSQL. .env me do me se koi ek tareeka:
#   1) DATABASE_URL=postgres://roleup:password@localhost:5432/roleup
#   2) POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_HOST, POSTGRES_PORT
# Dono khaali hon toh SQLite file (backend/db.sqlite3), sirf local testing ke liye.
# Managed Postgres (SSL wala) ke liye POSTGRES_SSLMODE=require bhi daalo.
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
POSTGRES_DB = os.environ.get("POSTGRES_DB", "").strip()
POSTGRES_SSLMODE = os.environ.get("POSTGRES_SSLMODE", "").strip()
DB_CONN_MAX_AGE = int(os.environ.get("DB_CONN_MAX_AGE", "600"))

if DATABASE_URL:
    DATABASES = {
        "default": dj_database_url.parse(DATABASE_URL, conn_max_age=DB_CONN_MAX_AGE, conn_health_checks=True)
    }
elif POSTGRES_DB:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": POSTGRES_DB,
            "USER": os.environ.get("POSTGRES_USER", "").strip(),
            "PASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),
            "HOST": os.environ.get("POSTGRES_HOST", "localhost").strip(),
            "PORT": os.environ.get("POSTGRES_PORT", "5432").strip(),
            "CONN_MAX_AGE": DB_CONN_MAX_AGE,
            "CONN_HEALTH_CHECKS": True,
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

USING_POSTGRES = DATABASES["default"]["ENGINE"].endswith("postgresql")
if USING_POSTGRES:
    DATABASES["default"].setdefault("OPTIONS", {})
    if POSTGRES_SSLMODE:
        DATABASES["default"]["OPTIONS"]["sslmode"] = POSTGRES_SSLMODE
    # Koi query atak jaye toh 30 second me band ho, poora server na latke (0 = band)
    statement_timeout = int(os.environ.get("DB_STATEMENT_TIMEOUT_MS", "30000"))
    if statement_timeout > 0:
        DATABASES["default"]["OPTIONS"].setdefault("options", f"-c statement_timeout={statement_timeout}")
elif not DEBUG:
    import warnings

    warnings.warn("Production (DEBUG=False) me SQLite chal raha hai. .env me DATABASE_URL (Postgres) set karo.")

# Postgres par cache bhi database me: rate limits sab gunicorn workers me ek jaise gine jayein.
# (Iske liye ek baar `python manage.py createcachetable` chalana hota hai; deploy guide me hai.)
if USING_POSTGRES:
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.db.DatabaseCache", "LOCATION": "roleup_cache"}}

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
# MVP India ke liye hai, isliye "aaj" ka matlab IST ka aaj.
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "30/minute",
        "user": "240/minute",
    },
    # nginx ke peeche 1 rakho: tab rate limit asli user IP par lagta hai, nakli X-Forwarded-For header par nahi.
    "NUM_PROXIES": int(os.environ["DRF_NUM_PROXIES"]) if os.environ.get("DRF_NUM_PROXIES", "").strip() else None,
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(hours=1),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=30),
    "ROTATE_REFRESH_TOKENS": True,
}

# Native app ko CORS ki zaroorat nahi hoti; ye sirf web (expo start --web) ke liye hai.
CORS_ALLOW_ALL_ORIGINS = DEBUG
CORS_ALLOW_HEADERS = (*default_headers, "x-app-language")
CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS")
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "same-origin"
    # HTTPS chalne ke baad hi badhao (jaise 31536000); galat setup par browser site block kar deta hai.
    SECURE_HSTS_SECONDS = int(os.environ.get("SECURE_HSTS_SECONDS", "0"))

# ---- AI (Claude API) ----
# Key na ho toh app phir bhi chalega: plans built-in templates se banenge.
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
AI_MODEL = os.environ.get("AI_MODEL", "claude-haiku-5-5")
AI_TIMEOUT_SECONDS = float(os.environ.get("AI_TIMEOUT_SECONDS", "40"))

# ---- Push notifications (Expo) ----
# Expo push service se phones tak. FCM (Android) ki setup guide: DEPLOY-VPS.md.
PUSH_ENABLED = env_bool("PUSH_ENABLED", True)
# "thread": request ke baad background me turant (default). "off": sirf cron (notifications_tick) bhejega.
PUSH_DISPATCH = os.environ.get("PUSH_DISPATCH", "thread").strip() or "thread"
# Expo dashboard me "Enhanced push security" on karo toh yahan access token daalo (optional)
EXPO_ACCESS_TOKEN = os.environ.get("EXPO_ACCESS_TOKEN", "").strip()
EXPO_PUSH_URL = os.environ.get("EXPO_PUSH_URL", "https://exp.host/--/api/v2/push/send")
EXPO_RECEIPTS_URL = os.environ.get("EXPO_RECEIPTS_URL", "https://exp.host/--/api/v2/push/getReceipts")

# ---- Privacy policy / Terms pages (/privacy/, /terms/, /delete-account/) ----
APP_NAME = os.environ.get("APP_NAME", "RoleUp")
# Invite message me jaane wala download link (Play Store ka link milne par daalo)
APP_DOWNLOAD_URL = os.environ.get("APP_DOWNLOAD_URL", "")
LEGAL_OWNER_NAME = os.environ.get("LEGAL_OWNER_NAME", "")
LEGAL_CONTACT_EMAIL = os.environ.get("LEGAL_CONTACT_EMAIL", "")
LEGAL_EFFECTIVE_DATE = os.environ.get("LEGAL_EFFECTIVE_DATE", "1 December 2026")
LEGAL_JURISDICTION = os.environ.get("LEGAL_JURISDICTION", "India")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {
        "planner": {"handlers": ["console"], "level": "INFO"},
        "competition": {"handlers": ["console"], "level": "INFO"},
        "notifications": {"handlers": ["console"], "level": "INFO"},
        "adminpanel": {"handlers": ["console"], "level": "INFO"},
    },
}
