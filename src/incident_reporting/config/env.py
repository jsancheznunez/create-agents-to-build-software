"""Validated configuration read once from the environment (contract section 11).

``load_config`` is the app factory for the Django settings. Every value comes from the process
environment first. The two secrets then fall back to ``DATA_DIR/.secrets.env``, which
``incident_reporting.bootstrap`` writes on first start. Start-up fails with a message that names the
variable and the rule, and never echoes a value (SR-010, SR-011).
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

from incident_reporting.bootstrap import (
    DEFAULT_DATA_DIR,
    PLACEHOLDER_PREFIX,
    SECRETS_FILE_NAME,
    read_env_file,
)

SECRET_KEY_MIN_LENGTH = 50
HMAC_KEY_MIN_LENGTH = 32
DEMO_EMAIL_DOMAIN = "@example.org"
_TRUE = frozenset({"1", "true", "yes", "on"})
_FALSE = frozenset({"0", "false", "no", "off"})
_LANGUAGE_CODE_RE = re.compile(r"^[a-z]{2,3}(-[a-z0-9]{2,8})?$")
_TILE_PLACEHOLDERS = ("{z}", "{x}", "{y}")


class ConfigError(Exception):
    """The environment is invalid. The message lists problems and never contains a value."""

    def __init__(self, problems: Sequence[str]) -> None:
        self.problems = tuple(problems)
        super().__init__("Invalid configuration:\n" + "\n".join(f"  - {p}" for p in self.problems))


@dataclass(frozen=True, slots=True)
class Config:
    """Every environment-driven setting, validated. Fields are the variable names in lower case."""

    secret_key: str = field(repr=False)
    throttle_hmac_key: str = field(repr=False)
    debug: bool
    allowed_hosts: tuple[str, ...]
    site_base_url: str
    cookie_secure: bool
    data_dir: Path
    log_level: str
    app_languages: tuple[tuple[str, str], ...]
    demo_mode: bool
    staff_area_enabled: bool
    trusted_proxy_hops: int
    feature_photos: bool
    feature_email_updates: bool
    map_tile_url: str
    map_tile_attribution: str
    map_marker_cap: int
    map_default_center: tuple[float, float]
    map_default_zoom: int
    submit_limit_per_hour: int
    lookup_limit_per_10_min: int
    draft_limit_per_hour: int
    upload_limit_per_hour: int
    signin_limit_per_15_min: int
    lockout_threshold: int
    lockout_minutes: int
    signin_alert_per_day: int
    min_submit_seconds: int
    photo_max_pixels: int
    photo_concurrency: int
    password_hash_concurrency: int
    staging_max_bytes: int
    staff_idle_minutes: int
    staff_absolute_hours: int
    retention_months_default: int
    housekeeping_interval_seconds: int
    email_host: str
    email_port: int
    email_from: str
    demo_admin_email: str
    demo_moderator1_email: str
    demo_moderator2_email: str

    @property
    def site_origin(self) -> str:
        """Scheme and host of ``SITE_BASE_URL``: the only CSRF trusted origin."""
        parts = urlsplit(self.site_base_url)
        return f"{parts.scheme}://{parts.netloc}"

    @property
    def tile_csp_source(self) -> str:
        """The CSP ``img-src`` source for the map tiles (``{s}`` becomes a subdomain wildcard)."""
        parts = urlsplit(self.map_tile_url)
        return f"{parts.scheme}://{parts.netloc.replace('{s}', '*')}"


class _Reader:
    """Reads and validates variables, collecting every problem instead of stopping at the first."""

    def __init__(self, environ: Mapping[str, str]) -> None:
        self._environ = environ
        self.problems: list[str] = []

    def given(self, name: str) -> str | None:
        value = self._environ.get(name)
        return value.strip() if value is not None and value.strip() else None

    def text(self, name: str, default: str) -> str:
        return self.given(name) or default

    def flag(self, name: str, default: bool) -> bool:
        value = self.given(name)
        if value is None:
            return default
        lowered = value.lower()
        if lowered in _TRUE:
            return True
        if lowered in _FALSE:
            return False
        self.problems.append(f"{name} must be true or false")
        return default

    def integer(self, name: str, default: int, minimum: int, maximum: int) -> int:
        value = self.given(name)
        if value is None:
            return default
        try:
            number = int(value)
        except ValueError:
            number = None
        if number is None or not minimum <= number <= maximum:
            self.problems.append(f"{name} must be an integer from {minimum} to {maximum}")
            return default
        return number

    def secret(self, name: str, minimum: int, fallback: Mapping[str, str]) -> str:
        value = self.given(name) or (fallback.get(name) or "").strip() or None
        if value is None:
            self.problems.append(
                f"{name} is not set. Set it in the environment or run "
                "python -m incident_reporting.bootstrap"
            )
            return ""
        if value.lower().startswith(PLACEHOLDER_PREFIX):
            self.problems.append(f"{name} is a placeholder. Replace it with a real random value")
            return ""
        if len(value) < minimum:
            self.problems.append(f"{name} is too short (at least {minimum} characters)")
            return ""
        return value

    def demo_email(self, name: str, default: str) -> str:
        value = self.text(name, default).lower()
        if not value.endswith(DEMO_EMAIL_DOMAIN) or len(value) <= len(DEMO_EMAIL_DOMAIN):
            self.problems.append(f"{name} must be an address on example.org")
            return default
        return value


def _parse_languages(reader: _Reader, default: str) -> tuple[tuple[str, str], ...]:
    languages: list[tuple[str, str]] = []
    for entry in reader.text("APP_LANGUAGES", default).split(","):
        code, _, name = entry.strip().partition(":")
        code, name = code.strip().lower(), name.strip()
        if not _LANGUAGE_CODE_RE.match(code) or not name:
            reader.problems.append(
                "APP_LANGUAGES entries must look like code:Name, e.g. en:English"
            )
            return _parse_languages(_Reader({}), default)
        languages.append((code, name))
    if "en" not in {code for code, _ in languages}:
        reader.problems.append("APP_LANGUAGES must include en")
    return tuple(languages)


def _parse_center(reader: _Reader, default: str) -> tuple[float, float]:
    raw = reader.text("MAP_DEFAULT_CENTER", default)
    try:
        lat_text, lng_text = raw.split(",")
        lat, lng = float(lat_text), float(lng_text)
    except ValueError:
        lat = lng = 1000.0
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        reader.problems.append("MAP_DEFAULT_CENTER must look like 25.76,-80.19")
        lat, lng = (float(part) for part in default.split(","))
    return lat, lng


def _parse_tile_url(reader: _Reader, default: str) -> str:
    url = reader.text("MAP_TILE_URL", default)
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        reader.problems.append("MAP_TILE_URL must be an http(s) URL")
        return default
    if not all(token in url for token in _TILE_PLACEHOLDERS):
        reader.problems.append("MAP_TILE_URL must contain {z}, {x} and {y}")
        return default
    return url


def _parse_site_base_url(reader: _Reader, default: str) -> str:
    url = reader.text("SITE_BASE_URL", default).rstrip("/")
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        reader.problems.append("SITE_BASE_URL must be an http(s) URL such as http://localhost:8000")
        return default
    return url


def _parse_allowed_hosts(reader: _Reader, default: str) -> tuple[str, ...]:
    hosts = tuple(h.strip() for h in reader.text("ALLOWED_HOSTS", default).split(",") if h.strip())
    if not hosts or "*" in hosts:
        reader.problems.append("ALLOWED_HOSTS must list explicit hosts and must not contain *")
        return tuple(default.split(","))
    return hosts


def load_config(environ: Mapping[str, str] | None = None, *, testing: bool = False) -> Config:
    """Build the validated configuration. ``testing`` is set only by the pytest settings."""
    env = os.environ if environ is None else environ
    reader = _Reader(env)
    data_dir = Path(reader.text("DATA_DIR", DEFAULT_DATA_DIR))
    try:
        stored = read_env_file(data_dir / SECRETS_FILE_NAME)
    except OSError:
        reader.problems.append(f"{SECRETS_FILE_NAME} in DATA_DIR exists but cannot be read")
        stored = {}

    secret_key = reader.secret("SECRET_KEY", SECRET_KEY_MIN_LENGTH, stored)
    hmac_key = reader.secret("THROTTLE_HMAC_KEY", HMAC_KEY_MIN_LENGTH, stored)
    if secret_key and secret_key == hmac_key:
        reader.problems.append("SECRET_KEY and THROTTLE_HMAC_KEY must be different values")

    debug = reader.flag("DEBUG", False)
    if debug and not testing:
        reader.problems.append("DEBUG=true is refused outside the test settings")
    cookie_secure = reader.flag("COOKIE_SECURE", False)
    demo_mode = reader.flag("DEMO_MODE", True)
    if not demo_mode and not cookie_secure:
        reader.problems.append("DEMO_MODE=false requires COOKIE_SECURE=true")

    log_level = reader.text("LOG_LEVEL", "INFO").upper()
    if log_level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
        reader.problems.append("LOG_LEVEL must be DEBUG, INFO, WARNING, ERROR or CRITICAL")
        log_level = "INFO"

    config = Config(
        secret_key=secret_key,
        throttle_hmac_key=hmac_key,
        debug=debug,
        allowed_hosts=_parse_allowed_hosts(reader, "localhost,127.0.0.1"),
        site_base_url=_parse_site_base_url(reader, "http://localhost:8000"),
        cookie_secure=cookie_secure,
        data_dir=data_dir,
        log_level=log_level,
        app_languages=_parse_languages(reader, "en:English,es:Español"),
        demo_mode=demo_mode,
        staff_area_enabled=reader.flag("STAFF_AREA_ENABLED", True),
        trusted_proxy_hops=reader.integer("TRUSTED_PROXY_HOPS", 0, 0, 5),
        feature_photos=reader.flag("FEATURE_PHOTOS", True),
        feature_email_updates=reader.flag("FEATURE_EMAIL_UPDATES", False),
        map_tile_url=_parse_tile_url(reader, "https://tile.openstreetmap.org/{z}/{x}/{y}.png"),
        map_tile_attribution=reader.text(
            "MAP_TILE_ATTRIBUTION", "&copy; OpenStreetMap contributors"
        ),
        map_marker_cap=reader.integer("MAP_MARKER_CAP", 200, 50, 1000),
        map_default_center=_parse_center(reader, "25.76,-80.19"),
        map_default_zoom=reader.integer("MAP_DEFAULT_ZOOM", 10, 8, 16),
        submit_limit_per_hour=reader.integer("SUBMIT_LIMIT_PER_HOUR", 5, 1, 100000),
        lookup_limit_per_10_min=reader.integer("LOOKUP_LIMIT_PER_10_MIN", 20, 1, 100000),
        draft_limit_per_hour=reader.integer("DRAFT_LIMIT_PER_HOUR", 60, 1, 100000),
        upload_limit_per_hour=reader.integer("UPLOAD_LIMIT_PER_HOUR", 30, 1, 100000),
        signin_limit_per_15_min=reader.integer("SIGNIN_LIMIT_PER_15_MIN", 20, 1, 100000),
        lockout_threshold=reader.integer("LOCKOUT_THRESHOLD", 5, 1, 1000),
        lockout_minutes=reader.integer("LOCKOUT_MINUTES", 15, 1, 1440),
        signin_alert_per_day=reader.integer("SIGNIN_ALERT_PER_DAY", 50, 1, 100000),
        min_submit_seconds=reader.integer("MIN_SUBMIT_SECONDS", 5, 0, 3600),
        photo_max_pixels=reader.integer("PHOTO_MAX_PIXELS", 20_000_000, 1_000_000, 500_000_000),
        photo_concurrency=reader.integer("PHOTO_CONCURRENCY", 1, 1, 16),
        password_hash_concurrency=reader.integer("PASSWORD_HASH_CONCURRENCY", 2, 1, 16),
        staging_max_bytes=reader.integer("STAGING_MAX_BYTES", 1_073_741_824, 1_048_576, 2**40),
        staff_idle_minutes=reader.integer("STAFF_IDLE_MINUTES", 30, 1, 1440),
        staff_absolute_hours=reader.integer("STAFF_ABSOLUTE_HOURS", 12, 1, 168),
        retention_months_default=reader.integer("RETENTION_MONTHS_DEFAULT", 12, 1, 12),
        housekeeping_interval_seconds=reader.integer(
            "HOUSEKEEPING_INTERVAL_SECONDS", 3600, 60, 86400
        ),
        email_host=reader.text("EMAIL_HOST", "mailpit"),
        email_port=reader.integer("EMAIL_PORT", 1025, 1, 65535),
        email_from=reader.text("EMAIL_FROM", "noreply@example.org"),
        demo_admin_email=reader.demo_email("DEMO_ADMIN_EMAIL", "admin@example.org"),
        demo_moderator1_email=reader.demo_email("DEMO_MODERATOR1_EMAIL", "moderator1@example.org"),
        demo_moderator2_email=reader.demo_email("DEMO_MODERATOR2_EMAIL", "moderator2@example.org"),
    )
    if reader.problems:
        raise ConfigError(reader.problems)
    return config
