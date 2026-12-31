"""Django settings.

Secrets are never written here. They come from environment variables:
on my computer from the .env file, on the live server from the Render dashboard.
"""
import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = BACKEND_DIR.parent
REACT_BUILD_DIR = PROJECT_DIR / "frontend" / "dist"

load_dotenv(PROJECT_DIR / ".env")


def required_setting(name):
    """Read a setting that must exist. Better to stop with a clear message than to run unsafely."""
    value = os.environ.get(name)
    if not value:
        raise ImproperlyConfigured(f"The setting {name} is missing. Look at .env.example.")
    return value


def list_setting(name):
    """Read a setting that holds several values separated by commas."""
    return [value.strip() for value in os.environ.get(name, "").split(",") if value.strip()]


# --- Basic settings ---------------------------------------------------------

SECRET_KEY = required_setting("SECRET_KEY")

# DEBUG shows private details on error pages, so it is off unless we ask for it.
DEBUG = os.environ.get("DEBUG", "False").lower() == "true"

ALLOWED_HOSTS = list_setting("ALLOWED_HOSTS")
if os.environ.get("RENDER_EXTERNAL_HOSTNAME"):
    # Render tells us the address of our website, for example invoice-rescue.onrender.com
    ALLOWED_HOSTS.append(os.environ["RENDER_EXTERNAL_HOSTNAME"])
CSRF_TRUSTED_ORIGINS = list_setting("CSRF_TRUSTED_ORIGINS")

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    "rest_framework",
    "invoices",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # WhiteNoise serves the built React files, so we do not need a second server for them.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# --- Database ---------------------------------------------------------------

DATABASES = {"default": dj_database_url.parse(required_setting("DATABASE_URL"), conn_max_age=60)}

DATABASE_IS_LOCAL = DATABASES["default"]["HOST"] in ("localhost", "127.0.0.1", "::1")
if not DATABASE_IS_LOCAL:
    # The live database is reached over the internet, so the connection must be encrypted.
    DATABASES["default"].setdefault("OPTIONS", {})["sslmode"] = "require"


# --- Login ------------------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

REST_FRAMEWORK = {
    # Every API needs a login unless a view says something else.
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_AUTHENTICATION_CLASSES": ["invoices.api.session_login.SessionLogin"],
    # Only plain JSON. We do not need the web pages that REST framework can add.
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
}


# --- Language and time ------------------------------------------------------

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Karachi"
USE_TZ = True
USE_I18N = False


# --- React files ------------------------------------------------------------

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # "npm run build" puts index.html in this folder.
        "DIRS": [REACT_BUILD_DIR],
        "APP_DIRS": False,
    }
]

STATIC_URL = "/static/"
STATIC_ROOT = BACKEND_DIR / "staticfiles"
STATICFILES_DIRS = [REACT_BUILD_DIR] if REACT_BUILD_DIR.exists() else []
# Also serve the files directly from frontend/dist. Otherwise, with DEBUG off, a new React build without
# "collectstatic" gives a white page: index.html is new, but its files are not found.
WHITENOISE_USE_FINDERS = True
STORAGES = {
    # Also makes a compressed copy of every file, so the pages load faster.
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}


# --- Security on the live server --------------------------------------------

if not DEBUG:
    # Render receives the https request and tells Django about it with this header.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
    # Browsers only send these cookies over https.
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
