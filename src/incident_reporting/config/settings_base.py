"""One definition of the Django settings, built from a validated ``Config``.

``settings`` (production) and ``settings_test`` (pytest, mypy) both call ``build_settings``.
Importing this module reads nothing from the environment.
"""

from __future__ import annotations

from dataclasses import fields
from pathlib import Path
from typing import Any

from django.conf.locale import LANG_INFO

from incident_reporting.config.database import build_databases
from incident_reporting.config.env import Config
from incident_reporting.core import limits
from incident_reporting.core.logging import build_logging_config

BASE_DIR = Path(__file__).resolve().parents[3]
PACKAGE = "incident_reporting"


def _installed_apps() -> list[str]:
    django_apps = [
        "django.contrib.auth",
        "django.contrib.contenttypes",
        "django.contrib.sessions",
        "django.contrib.messages",
        "django.contrib.staticfiles",
    ]
    own = [
        "core",
        "staff",
        "catalog",
        "reports",
        "photos",
        "wizard",
        "pages",
        "browse",
        "moderation",
        "retention",
        "notifications",
        "demo",
    ]
    # No django.contrib.admin and no debug toolbar (SR-074).
    return django_apps + [f"{PACKAGE}.{name}.apps.{name.capitalize()}Config" for name in own]


def _extra_languages(languages: tuple[tuple[str, str], ...]) -> dict[str, dict[str, Any]]:
    """Language info for codes Django does not know, so a new language needs no code (REQ-143)."""
    return {
        code: {"bidi": False, "code": code, "name": name, "name_local": name}
        for code, name in languages
        if code not in LANG_INFO
    }


def build_settings(config: Config) -> dict[str, Any]:
    """Return every Django setting derived from ``config``."""
    data_dir = config.data_dir
    values: dict[str, Any] = {
        # Core
        "BASE_DIR": BASE_DIR,
        "SECRET_KEY": config.secret_key,
        "DEBUG": config.debug,
        "ALLOWED_HOSTS": list(config.allowed_hosts),
        "USE_X_FORWARDED_HOST": False,
        "ROOT_URLCONF": f"{PACKAGE}.config.urls",
        "WSGI_APPLICATION": f"{PACKAGE}.config.wsgi.application",
        "INSTALLED_APPS": _installed_apps(),
        "DEFAULT_AUTO_FIELD": "django.db.models.BigAutoField",
        "APPEND_SLASH": False,
        "AUTH_USER_MODEL": "staff.StaffUser",
        "LOGIN_URL": "staff:sign_in",
        # BodySizeLimitMiddleware must stay first (SR-090).
        "MIDDLEWARE": [
            f"{PACKAGE}.core.middleware.BodySizeLimitMiddleware",
            f"{PACKAGE}.core.middleware.RequestIdMiddleware",
            f"{PACKAGE}.core.middleware.SecurityHeadersMiddleware",
            "whitenoise.middleware.WhiteNoiseMiddleware",
            "django.contrib.sessions.middleware.SessionMiddleware",
            "django.middleware.locale.LocaleMiddleware",
            f"{PACKAGE}.core.middleware.StaffEnglishMiddleware",
            f"{PACKAGE}.core.middleware.StaffAreaSwitchMiddleware",
            "django.middleware.common.CommonMiddleware",
            "django.middleware.csrf.CsrfViewMiddleware",
            "django.contrib.auth.middleware.AuthenticationMiddleware",
            f"{PACKAGE}.staff.middleware.StaffSessionMiddleware",
            "django.contrib.messages.middleware.MessageMiddleware",
        ],
        "TEMPLATES": [
            {
                "BACKEND": "django.template.backends.django.DjangoTemplates",
                "DIRS": [],
                "APP_DIRS": True,
                "OPTIONS": {
                    "context_processors": [
                        "django.template.context_processors.request",
                        "django.template.context_processors.i18n",
                        "django.contrib.auth.context_processors.auth",
                        "django.contrib.messages.context_processors.messages",
                        f"{PACKAGE}.core.context_processors.demo_mode",
                        f"{PACKAGE}.core.context_processors.map_config",
                        f"{PACKAGE}.core.context_processors.staff_nav",
                    ],
                },
            }
        ],
        # Data
        "DATABASES": build_databases(data_dir),
        "MEDIA_ROOT": data_dir / "media",  # no MEDIA_URL and no route serves it (SR-074)
        "STATIC_URL": "/static/",
        "STATIC_ROOT": BASE_DIR / "staticfiles",
        "STORAGES": {
            "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
            "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
        },
        # Time and language
        "TIME_ZONE": "America/New_York",
        "USE_TZ": True,
        "USE_I18N": True,
        "LANGUAGE_CODE": "en",
        "LANGUAGES": list(config.app_languages),
        "EXTRA_LANG_INFO": _extra_languages(config.app_languages),
        "FORMAT_MODULE_PATH": f"{PACKAGE}.core.formats",
        "LANGUAGE_COOKIE_SAMESITE": "Lax",
        "LANGUAGE_COOKIE_HTTPONLY": True,
        "LANGUAGE_COOKIE_SECURE": config.cookie_secure,
        # Sessions and CSRF (SR-040 to SR-051)
        "SESSION_ENGINE": "django.contrib.sessions.backends.db",
        "SESSION_SERIALIZER": "django.contrib.sessions.serializers.JSONSerializer",
        "SESSION_COOKIE_NAME": "sid",
        "SESSION_COOKIE_AGE": 24 * 60 * 60,
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": config.cookie_secure,
        "MESSAGE_STORAGE": "django.contrib.messages.storage.session.SessionStorage",
        "CSRF_COOKIE_HTTPONLY": True,
        "CSRF_COOKIE_SAMESITE": "Lax",
        "CSRF_COOKIE_SECURE": config.cookie_secure,
        "CSRF_TRUSTED_ORIGINS": [config.site_origin],
        "CSRF_FAILURE_VIEW": f"{PACKAGE}.core.views.csrf_failure",
        # Passwords (SR-060)
        "PASSWORD_HASHERS": [
            "django.contrib.auth.hashers.Argon2PasswordHasher",
            "django.contrib.auth.hashers.PBKDF2PasswordHasher",
        ],
        "AUTH_PASSWORD_VALIDATORS": [
            {
                "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
                "OPTIONS": {"min_length": 12},
            },
            {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
            {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
            {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
        ],
        # Uploads: memory only, nothing spooled to disk (SR-091, SR-092)
        "FILE_UPLOAD_HANDLERS": [
            f"{PACKAGE}.photos.upload.CappedUploadHandler",
            "django.core.files.uploadhandler.MemoryFileUploadHandler",
        ],
        "FILE_UPLOAD_MAX_MEMORY_SIZE": limits.UPLOAD_TOTAL_CAP,
        "DATA_UPLOAD_MAX_NUMBER_FILES": limits.MAX_FILES_PER_REQUEST,
        "DATA_UPLOAD_MAX_NUMBER_FIELDS": limits.MAX_FIELDS_PER_REQUEST,
        "DATA_UPLOAD_MAX_MEMORY_SIZE": limits.BODY_CAP_DEFAULT,
        # Email (ADR-014)
        "EMAIL_HOST": config.email_host,
        "EMAIL_PORT": config.email_port,
        "EMAIL_TIMEOUT": 10,
        "DEFAULT_FROM_EMAIL": config.email_from,
        # Logging (SR-120)
        "LOGGING_CONFIG": "logging.config.dictConfig",
        "LOGGING": build_logging_config(config.log_level),
        "MAP_TILE_CSP_SOURCE": config.tile_csp_source,
    }
    # Every other variable is exposed under its own name (contract section 11).
    for item in fields(config):
        name = item.name.upper()
        if name not in values:
            values[name] = getattr(config, item.name)
    return values
