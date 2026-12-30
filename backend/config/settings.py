import os
from dotenv import load_dotenv
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env', override=False, interpolate=False, encoding="utf-8-sig")
DEBUG = os.getenv("DJANGO_DEBUG") == "1"
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY") or ("local-development-only" if DEBUG else None)
if not SECRET_KEY:
    raise ImproperlyConfigured("Set DJANGO_SECRET_KEY.")
ALLOWED_HOSTS = [host.strip() for host in os.getenv(
    "DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1"
).split(",") if host.strip()]
# Every Vercel deployment has a generated hostname. Trust only the exact host
# Vercel supplies for this deployment, alongside the configured stable domain.
VERCEL_HOST = os.getenv("VERCEL_URL", "").strip().lower()
if VERCEL_HOST and VERCEL_HOST not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(VERCEL_HOST)
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
INSTALLED_APPS = [
    "django.contrib.auth", "django.contrib.contenttypes", "django.contrib.sessions",
    "rest_framework", "drf_spectacular", "accounts", "farms", "climate", "rotation", "coreui", "chat", "records",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
]
AUTH_USER_MODEL = "accounts.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{name}"}
    for name in ("UserAttributeSimilarityValidator", "MinimumLengthValidator",
                 "CommonPasswordValidator", "NumericPasswordValidator")
]
def _first_env(*names, default):
    return next((os.environ[name] for name in names if os.getenv(name)), default)


DATABASES = {"default": {
    "ENGINE": "django.db.backends.postgresql",
    # Vercel's Neon integration exposes both POSTGRES_* and libpq-style
    # POSTGRES_PG* names. Keep the existing local POSTGRES_DB contract first.
    "NAME": _first_env("POSTGRES_DB", "POSTGRES_DATABASE", "POSTGRES_PGDATABASE", default="agroshift"),
    "USER": _first_env("POSTGRES_USER", "POSTGRES_PGUSER", default="agroshift"),
    "PASSWORD": _first_env("POSTGRES_PASSWORD", "POSTGRES_PGPASSWORD", default=""),
    "HOST": _first_env("POSTGRES_HOST", "POSTGRES_PGHOST", default="localhost"),
    "PORT": _first_env("POSTGRES_PORT", "POSTGRES_PGPORT", default="5432"),
}}
# Production PostgreSQL providers require TLS. Local development keeps its
# existing connection settings unless the operator supplies this option.
if os.getenv("POSTGRES_SSLMODE"):
    DATABASES["default"]["OPTIONS"] = {"sslmode": os.environ["POSTGRES_SSLMODE"]}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True
TIME_ZONE = "UTC"
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_HTTPONLY = True
# Opt in only once HTTPS and proxy scheme forwarding have been verified.
SECURE_SSL_REDIRECT = not DEBUG and os.getenv("DJANGO_SSL_REDIRECT") == "1"
# Enable only behind a trusted proxy that replaces X-Forwarded-Proto.
if os.getenv("DJANGO_TRUST_PROXY") == "1":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_HSTS_SECONDS = 0 if DEBUG else int(os.getenv("DJANGO_HSTS_SECONDS", "0"))
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_TRUSTED_ORIGINS = [
    origin for origin in os.getenv("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if origin
]
if VERCEL_HOST:
    CSRF_TRUSTED_ORIGINS.append(f"https://{VERCEL_HOST}")
if DEBUG:
    CSRF_TRUSTED_ORIGINS += ["http://localhost:5173", "http://127.0.0.1:5173"]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}
SPECTACULAR_SETTINGS = {
    "ENUM_NAME_OVERRIDES": {"PlanKindEnum": ["current", "water_saver", "soil_builder"]},
    "TITLE": "AgroShift API", "VERSION": "1.0.0", "SERVE_INCLUDE_SCHEMA": False}
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True}]
CONTACT_EMAIL = os.getenv("AGROSHIFT_CONTACT_EMAIL", "")
PLACE_CONTACT = os.getenv("AGROSHIFT_PLACE_CONTACT", "").strip()
PLACE_URL = os.getenv("AGROSHIFT_PLACE_URL", "https://nominatim.openstreetmap.org/search")
ENABLE_ESRI_IMAGERY = os.getenv("AGROSHIFT_ENABLE_ESRI_IMAGERY") == "1"
WEB_PUSH_PUBLIC_KEY = os.getenv("AGROSHIFT_WEB_PUSH_PUBLIC_KEY", "")
WEB_PUSH_PRIVATE_KEY = os.getenv("AGROSHIFT_WEB_PUSH_PRIVATE_KEY", "")
