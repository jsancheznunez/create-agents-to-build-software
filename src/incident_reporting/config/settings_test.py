"""Settings for pytest and mypy: fixed non-secret keys, a temporary data directory, plain storage.

This is the only settings module that may run with ``DEBUG=true`` (SR-012). The keys below are
fixed test values, not secrets.
"""

from __future__ import annotations

import atexit
import shutil
import tempfile
from pathlib import Path
from typing import Any

from incident_reporting.config.env import load_config
from incident_reporting.config.settings_base import build_settings

TEST_DATA_DIR = tempfile.mkdtemp(prefix="incident-tests-")
atexit.register(shutil.rmtree, TEST_DATA_DIR, ignore_errors=True)

TEST_ENVIRON = {
    "SECRET_KEY": "test-only-secret-key-not-for-production-" + "k" * 24,
    "THROTTLE_HMAC_KEY": "test-only-hmac-key-not-for-production-" + "h" * 8,
    "DATA_DIR": TEST_DATA_DIR,
    "DEMO_MODE": "true",
    "COOKIE_SECURE": "false",
    "ALLOWED_HOSTS": "testserver,localhost",
}


# Declarations of the settings that Django does not define itself. They let mypy (django-stubs
# reads this module) type ``settings.X``. The values are assigned by ``globals().update`` below.
# A unit test checks that every ``Config`` field has a declaration here.
BASE_DIR: Path
THROTTLE_HMAC_KEY: str
SITE_BASE_URL: str
COOKIE_SECURE: bool
DATA_DIR: Path
LOG_LEVEL: str
APP_LANGUAGES: tuple[tuple[str, str], ...]
DEMO_MODE: bool
STAFF_AREA_ENABLED: bool
TRUSTED_PROXY_HOPS: int
FEATURE_PHOTOS: bool
FEATURE_EMAIL_UPDATES: bool
MAP_TILE_URL: str
MAP_TILE_ATTRIBUTION: str
MAP_TILE_CSP_SOURCE: str
MAP_MARKER_CAP: int
MAP_DEFAULT_CENTER: tuple[float, float]
MAP_DEFAULT_ZOOM: int
SUBMIT_LIMIT_PER_HOUR: int
LOOKUP_LIMIT_PER_10_MIN: int
DRAFT_LIMIT_PER_HOUR: int
UPLOAD_LIMIT_PER_HOUR: int
SIGNIN_LIMIT_PER_15_MIN: int
LOCKOUT_THRESHOLD: int
LOCKOUT_MINUTES: int
SIGNIN_ALERT_PER_DAY: int
MIN_SUBMIT_SECONDS: int
PHOTO_MAX_PIXELS: int
PHOTO_CONCURRENCY: int
PASSWORD_HASH_CONCURRENCY: int
STAGING_MAX_BYTES: int
STAFF_IDLE_MINUTES: int
STAFF_ABSOLUTE_HOURS: int
RETENTION_MONTHS_DEFAULT: int
HOUSEKEEPING_INTERVAL_SECONDS: int
EMAIL_FROM: str
DEMO_ADMIN_EMAIL: str
DEMO_MODERATOR1_EMAIL: str
DEMO_MODERATOR2_EMAIL: str


def build_test_settings() -> dict[str, Any]:
    values = build_settings(load_config(TEST_ENVIRON, testing=True))
    values["STORAGES"] = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
    values["EMAIL_BACKEND"] = "django.core.mail.backends.locmem.EmailBackend"
    values["STATIC_ROOT"] = Path(TEST_DATA_DIR) / "static"
    values["STATIC_ROOT"].mkdir(exist_ok=True)  # WhiteNoise warns when the directory is missing
    return values


globals().update(build_test_settings())
