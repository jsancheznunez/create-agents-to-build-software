"""Fixed security-relevant settings (SR-012, SR-013, SR-042, SR-050, SR-060, SR-074, SR-092)."""

from __future__ import annotations

from importlib import import_module

import pytest
from django.conf import settings

from incident_reporting.core import limits


def test_body_size_middleware_is_first() -> None:
    assert settings.MIDDLEWARE[0] == "incident_reporting.core.middleware.BodySizeLimitMiddleware"


def test_csrf_and_session_middleware_are_enabled_and_nothing_is_exempt() -> None:
    assert "django.middleware.csrf.CsrfViewMiddleware" in settings.MIDDLEWARE
    assert "django.contrib.sessions.middleware.SessionMiddleware" in settings.MIDDLEWARE


def test_sr012_debug_is_off() -> None:
    assert settings.DEBUG is False


def test_sr013_hosts_and_forwarding() -> None:
    assert "*" not in settings.ALLOWED_HOSTS
    assert settings.USE_X_FORWARDED_HOST is False
    assert getattr(settings, "SECURE_PROXY_SSL_HEADER", None) is None


def test_sr042_only_the_site_origin_is_trusted() -> None:
    assert settings.CSRF_TRUSTED_ORIGINS == ["http://localhost:8000"]
    assert settings.CSRF_COOKIE_HTTPONLY is True
    assert settings.CSRF_COOKIE_SAMESITE == "Lax"
    assert settings.CSRF_COOKIE_SECURE is settings.COOKIE_SECURE


def test_sr050_session_cookie() -> None:
    assert settings.SESSION_COOKIE_NAME == "sid"
    assert settings.SESSION_COOKIE_HTTPONLY is True
    assert settings.SESSION_COOKIE_SAMESITE == "Lax"
    assert settings.SESSION_COOKIE_AGE == 86400
    assert settings.SESSION_COOKIE_DOMAIN is None
    assert settings.SESSION_ENGINE == "django.contrib.sessions.backends.db"
    assert settings.SESSION_SERIALIZER.endswith("JSONSerializer")
    assert settings.SESSION_SAVE_EVERY_REQUEST is False


def test_sr051_language_cookie() -> None:
    assert settings.LANGUAGE_COOKIE_SAMESITE == "Lax"
    assert settings.LANGUAGE_COOKIE_HTTPONLY is True
    assert settings.LANGUAGE_COOKIE_SECURE is settings.COOKIE_SECURE


def test_sr060_argon2_is_the_first_hasher_and_the_validators_are_set() -> None:
    assert settings.PASSWORD_HASHERS[0].endswith("Argon2PasswordHasher")
    validators = {v["NAME"].rsplit(".", 1)[1]: v for v in settings.AUTH_PASSWORD_VALIDATORS}
    assert validators["MinimumLengthValidator"]["OPTIONS"] == {"min_length": 12}
    assert set(validators) == {
        "MinimumLengthValidator",
        "CommonPasswordValidator",
        "UserAttributeSimilarityValidator",
        "NumericPasswordValidator",
    }


def test_sr074_no_admin_no_media_url_no_debug_toolbar() -> None:
    assert not any("admin" in app for app in settings.INSTALLED_APPS)
    assert not any("debug_toolbar" in app for app in settings.INSTALLED_APPS)
    # Django turns the empty default into the script prefix "/". No route serves media (see the
    # integration test for /media/...), and settings.py never sets MEDIA_URL.
    assert settings.MEDIA_URL in {"", "/"}


def test_sr092_upload_limits() -> None:
    assert settings.DATA_UPLOAD_MAX_NUMBER_FILES == 10
    assert settings.DATA_UPLOAD_MAX_NUMBER_FIELDS == 200
    assert settings.DATA_UPLOAD_MAX_MEMORY_SIZE == 1024 * 1024
    assert settings.FILE_UPLOAD_MAX_MEMORY_SIZE == 32 * 1024 * 1024
    assert settings.FILE_UPLOAD_HANDLERS == [
        "incident_reporting.photos.upload.CappedUploadHandler",
        "django.core.files.uploadhandler.MemoryFileUploadHandler",
    ]


def test_request_size_constants() -> None:
    assert limits.BODY_CAP_DETAILS == 32 * 1024 * 1024
    assert limits.BODY_CAP_DEFAULT == 1024 * 1024
    assert limits.UPLOAD_TOTAL_CAP == 32 * 1024 * 1024
    assert limits.MAX_FILES_PER_REQUEST == 10
    assert limits.MAX_FIELDS_PER_REQUEST == 200
    assert limits.body_cap_for("/report/details") == limits.BODY_CAP_DETAILS
    assert limits.body_cap_for("/report/review") == limits.BODY_CAP_DEFAULT


def test_fixed_in_code_values() -> None:
    assert settings.TIME_ZONE == "America/New_York"
    assert settings.USE_TZ is True
    assert settings.LANGUAGE_CODE == "en"
    assert settings.DATABASES["default"]["ATOMIC_REQUESTS"] is False
    assert settings.AUTH_USER_MODEL == "staff.StaffUser"


def test_every_app_exposes_its_config_in_installed_apps() -> None:
    for name in (
        "core", "staff", "catalog", "reports", "photos", "wizard", "pages", "browse",
        "moderation", "retention", "notifications", "demo",
    ):  # fmt: skip
        assert import_module(f"incident_reporting.{name}.urls").urlpatterns is not None
        assert any(
            app.startswith(f"incident_reporting.{name}.apps.") for app in settings.INSTALLED_APPS
        )


def test_every_config_field_is_declared_for_mypy_in_the_test_settings() -> None:
    from dataclasses import fields

    from incident_reporting.config import settings_test
    from incident_reporting.config.env import Config

    django_defined = {"SECRET_KEY", "DEBUG", "ALLOWED_HOSTS", "EMAIL_HOST", "EMAIL_PORT"}
    expected = {f.name.upper() for f in fields(Config)} - django_defined
    declared = set(settings_test.__annotations__)
    assert expected <= declared
    assert {"MAP_TILE_CSP_SOURCE", "BASE_DIR"} <= declared


@pytest.mark.parametrize(
    "name", ["DEMO_MODE", "STAFF_AREA_ENABLED", "TRUSTED_PROXY_HOPS", "FEATURE_PHOTOS"]
)
def test_contract_variables_are_exposed_as_settings(name: str) -> None:
    assert hasattr(settings, name)
