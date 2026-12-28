"""Django settings for the C1 intake service."""
import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
LOCAL = os.environ.get("AEGIS_LOCAL") == "1"
SIMPLE_AUTH = os.environ.get("AEGIS_SIMPLE_AUTH") == "1"
SECRET_KEY = os.environ.get("AEGIS_SECRET_KEY", "")
LINKAGE_KEY = os.environ.get("AEGIS_LINKAGE_KEY", "")
if len(SECRET_KEY) < 50 or len(LINKAGE_KEY) < 43 or SECRET_KEY == LINKAGE_KEY:
    raise ImproperlyConfigured("Configure distinct, randomly generated Aegis secrets.")

DEBUG = False
ALLOWED_HOSTS = os.environ.get("AEGIS_HOSTS", "localhost,127.0.0.1").split(",")
CSRF_TRUSTED_ORIGINS = [
    f"https://{h.strip().lstrip('.')}"
    for h in ALLOWED_HOSTS
    if h.strip() and h.strip() not in ("localhost", "127.0.0.1")
] if not LOCAL else []
ROOT_URLCONF = "aegis.urls"
STATIC_URL = "/static/"
WSGI_APPLICATION = "aegis.wsgi.application"
INSTALLED_APPS = [
    "django.contrib.auth", "django.contrib.contenttypes", "django.contrib.sessions", "intake",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware", "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware", "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware", "intake.http.private_responses",
]
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
SESSION_COOKIE_SECURE = not LOCAL
CSRF_COOKIE_SECURE = not LOCAL
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 1800
SESSION_SAVE_EVERY_REQUEST = False
PASSWORD_RESET_TIMEOUT = 3600
SECURE_SSL_REDIRECT = not LOCAL
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https") if not LOCAL else None
SECURE_HSTS_SECONDS = 31536000 if not LOCAL else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = not LOCAL and os.environ.get("AEGIS_HSTS_SUBDOMAINS") == "1"
SECURE_HSTS_PRELOAD = SECURE_HSTS_INCLUDE_SUBDOMAINS and os.environ.get("AEGIS_HSTS_PRELOAD") == "1"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "no-referrer"

if LOCAL and not os.environ.get("AEGIS_DB_NAME"):
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / ".state" / "app.sqlite3"}}
else:
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("AEGIS_DB_NAME", ""),
        "USER": os.environ.get("AEGIS_DB_USER", ""),
        "PASSWORD": os.environ.get("AEGIS_DB_PASSWORD", ""),
        "HOST": os.environ.get("AEGIS_DB_HOST", ""),
        "PORT": os.environ.get("AEGIS_DB_PORT", "5432"),
        "OPTIONS": {"sslmode": os.environ.get("AEGIS_DB_SSLMODE", "verify-full"),
                    "connect_timeout": 5},
    }}
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher", "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
DATA_UPLOAD_MAX_MEMORY_SIZE = 8 * 1024 * 1024
DATA_UPLOAD_MAX_NUMBER_FIELDS = 32

EMAIL_BACKEND = (
    "django.core.mail.backends.console.EmailBackend"
    if (LOCAL or SIMPLE_AUTH or not os.environ.get("AEGIS_SMTP_HOST"))
    else "django.core.mail.backends.smtp.EmailBackend"
)
EMAIL_HOST = os.environ.get("AEGIS_SMTP_HOST", "")
EMAIL_PORT = int(os.environ.get("AEGIS_SMTP_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("AEGIS_SMTP_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("AEGIS_SMTP_PASSWORD", "")
EMAIL_USE_TLS = True
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = os.environ.get("AEGIS_FROM_EMAIL", "verify@localhost")
AEGIS_STORAGE = Path(os.environ.get("AEGIS_STORAGE", str(BASE_DIR / ".state" / "intake"))).resolve()
AEGIS_INSPECTION_IMAGE = os.environ.get("AEGIS_INSPECTION_IMAGE", "")
AEGIS_BINDINGS = os.environ.get("AEGIS_BINDINGS", "")
AEGIS_BINDINGS_SHA256 = os.environ.get("AEGIS_BINDINGS_SHA256", "")
AEGIS_TERMINOLOGY = os.environ.get("AEGIS_TERMINOLOGY", "")
AEGIS_TERMINOLOGY_SHA256 = os.environ.get("AEGIS_TERMINOLOGY_SHA256", "")
AEGIS_ALLOW_DRAFT_TERMINOLOGY = os.environ.get("AEGIS_ALLOW_DRAFT_TERMINOLOGY") == "1"
AEGIS_SIGNATURES = Path(os.environ.get("AEGIS_SIGNATURES", str(BASE_DIR / ".state" / "signatures")))
