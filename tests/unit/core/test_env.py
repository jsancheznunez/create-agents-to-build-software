"""Environment parsing and start-up guards (SR-010 to SR-015, REQ-117)."""

from __future__ import annotations

from pathlib import Path

import pytest

from incident_reporting.config.env import ConfigError, load_config

SECRET = "s" * 60
HMAC = "h" * 40


def good_env(tmp_path: Path, **overrides: str) -> dict[str, str]:
    env = {"SECRET_KEY": SECRET, "THROTTLE_HMAC_KEY": HMAC, "DATA_DIR": str(tmp_path)}
    env.update(overrides)
    return env


def problems(env: dict[str, str], **kwargs: bool) -> tuple[str, ...]:
    with pytest.raises(ConfigError) as caught:
        load_config(env, **kwargs)
    return caught.value.problems


def test_defaults_match_the_contract(tmp_path: Path) -> None:
    config = load_config(good_env(tmp_path))
    assert config.debug is False
    assert config.demo_mode is True
    assert config.cookie_secure is False
    assert config.allowed_hosts == ("localhost", "127.0.0.1")
    assert config.site_base_url == "http://localhost:8000"
    assert config.staff_area_enabled is True
    assert config.trusted_proxy_hops == 0
    assert config.feature_photos is True
    assert config.feature_email_updates is False
    assert config.app_languages == (("en", "English"), ("es", "Español"))
    assert config.map_default_center == (25.76, -80.19)
    assert (config.map_marker_cap, config.map_default_zoom) == (200, 10)
    assert config.submit_limit_per_hour == 5
    assert config.lookup_limit_per_10_min == 20
    assert config.lockout_threshold == 5
    assert config.staging_max_bytes == 1_073_741_824
    assert config.retention_months_default == 12
    assert config.demo_admin_email == "admin@example.org"


@pytest.mark.parametrize("name", ["SECRET_KEY", "THROTTLE_HMAC_KEY"])
def test_sr010_missing_secret_is_refused(tmp_path: Path, name: str) -> None:
    env = good_env(tmp_path)
    del env[name]
    found = problems(env)
    assert any(name in p and "not set" in p for p in found)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("SECRET_KEY", "change-me-" + "x" * 60),
        ("THROTTLE_HMAC_KEY", "Change-Me-" + "x" * 60),
    ],
)
def test_sr010_placeholder_secret_is_refused(tmp_path: Path, name: str, value: str) -> None:
    found = problems(good_env(tmp_path, **{name: value}))
    assert any(name in p and "placeholder" in p for p in found)


@pytest.mark.parametrize(
    ("name", "value"), [("SECRET_KEY", "a" * 49), ("THROTTLE_HMAC_KEY", "b" * 31)]
)
def test_sr010_short_secret_is_refused(tmp_path: Path, name: str, value: str) -> None:
    found = problems(good_env(tmp_path, **{name: value}))
    assert any(name in p and "too short" in p for p in found)


def test_sr010_messages_never_contain_a_secret_value(tmp_path: Path) -> None:
    secret = "supersecretvalue-" + "z" * 5
    env = good_env(tmp_path, SECRET_KEY=secret, THROTTLE_HMAC_KEY=secret, DEBUG="true")
    with pytest.raises(ConfigError) as caught:
        load_config(env)
    assert secret not in str(caught.value)
    short = problems(good_env(tmp_path, SECRET_KEY="tiny-secret-marker"))
    assert not any("tiny-secret-marker" in p for p in short)


def test_sr011_equal_secrets_are_refused(tmp_path: Path) -> None:
    same = "q" * 60
    found = problems(good_env(tmp_path, SECRET_KEY=same, THROTTLE_HMAC_KEY=same))
    assert any("different" in p for p in found)


def test_secrets_fall_back_to_the_generated_file(tmp_path: Path) -> None:
    (tmp_path / ".secrets.env").write_text(f"SECRET_KEY={SECRET}\nTHROTTLE_HMAC_KEY={HMAC}\n")
    config = load_config({"DATA_DIR": str(tmp_path)})
    assert config.secret_key == SECRET
    assert config.throttle_hmac_key == HMAC


def test_environment_takes_precedence_over_the_generated_file(tmp_path: Path) -> None:
    (tmp_path / ".secrets.env").write_text(f"SECRET_KEY={'f' * 60}\nTHROTTLE_HMAC_KEY={'g' * 40}\n")
    config = load_config(good_env(tmp_path))
    assert config.secret_key == SECRET


def test_a_placeholder_in_the_generated_file_is_still_refused(tmp_path: Path) -> None:
    (tmp_path / ".secrets.env").write_text(f"SECRET_KEY=change-me-{'x' * 60}\n")
    found = problems({"DATA_DIR": str(tmp_path), "THROTTLE_HMAC_KEY": HMAC})
    assert any("SECRET_KEY" in p and "placeholder" in p for p in found)


def test_sr012_debug_true_is_refused_outside_tests(tmp_path: Path) -> None:
    found = problems(good_env(tmp_path, DEBUG="true"))
    assert any("DEBUG" in p for p in found)


def test_sr012_debug_true_is_allowed_by_the_test_settings(tmp_path: Path) -> None:
    assert load_config(good_env(tmp_path, DEBUG="true"), testing=True).debug is True


def test_sr015_demo_mode_off_requires_secure_cookies(tmp_path: Path) -> None:
    found = problems(good_env(tmp_path, DEMO_MODE="false"))
    assert any("COOKIE_SECURE" in p for p in found)
    config = load_config(good_env(tmp_path, DEMO_MODE="false", COOKIE_SECURE="true"))
    assert config.demo_mode is False


@pytest.mark.parametrize("hosts", ["*", "localhost,*", "  "])
def test_sr013_wildcard_allowed_hosts_are_refused(tmp_path: Path, hosts: str) -> None:
    env = good_env(tmp_path, ALLOWED_HOSTS=hosts)
    if hosts.strip():
        assert any("ALLOWED_HOSTS" in p for p in problems(env))
    else:
        assert load_config(env).allowed_hosts == ("localhost", "127.0.0.1")


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("TRUSTED_PROXY_HOPS", "6"),
        ("TRUSTED_PROXY_HOPS", "-1"),
        ("TRUSTED_PROXY_HOPS", "two"),
        ("MAP_MARKER_CAP", "49"),
        ("MAP_MARKER_CAP", "1001"),
        ("MAP_DEFAULT_ZOOM", "7"),
        ("RETENTION_MONTHS_DEFAULT", "13"),
        ("HOUSEKEEPING_INTERVAL_SECONDS", "59"),
        ("EMAIL_PORT", "0"),
    ],
)
def test_bad_numbers_fail_fast_and_name_the_variable(tmp_path: Path, name: str, value: str) -> None:
    found = problems(good_env(tmp_path, **{name: value}))
    assert any(p.startswith(name) for p in found)
    assert not any(value in p for p in found if len(value) > 2)


def test_every_problem_is_reported_at_once(tmp_path: Path) -> None:
    env = good_env(tmp_path, TRUSTED_PROXY_HOPS="9", MAP_MARKER_CAP="x", DEBUG="maybe")
    assert len(problems(env)) == 3


@pytest.mark.parametrize("value", ["true", "TRUE", "1", "yes"])
def test_flags_accept_common_spellings(tmp_path: Path, value: str) -> None:
    assert load_config(good_env(tmp_path, FEATURE_EMAIL_UPDATES=value)).feature_email_updates


def test_demo_emails_must_be_on_example_org(tmp_path: Path) -> None:
    found = problems(good_env(tmp_path, DEMO_ADMIN_EMAIL="boss@company.com"))
    assert any("DEMO_ADMIN_EMAIL" in p and "example.org" in p for p in found)


def test_languages_can_add_a_new_code_without_code_changes(tmp_path: Path) -> None:
    config = load_config(
        good_env(tmp_path, APP_LANGUAGES="en:English,es:Español,ht:Kreyòl ayisyen")
    )
    assert ("ht", "Kreyòl ayisyen") in config.app_languages


@pytest.mark.parametrize("value", ["es:Español", "en", "EN:English,xx yy:Bad"])
def test_languages_must_include_english_and_be_well_formed(tmp_path: Path, value: str) -> None:
    assert any("APP_LANGUAGES" in p for p in problems(good_env(tmp_path, APP_LANGUAGES=value)))


def test_tile_url_drives_the_csp_source(tmp_path: Path) -> None:
    default = load_config(good_env(tmp_path))
    assert default.tile_csp_source == "https://tile.openstreetmap.org"
    subdomains = load_config(
        good_env(tmp_path, MAP_TILE_URL="https://{s}.tiles.example.net/{z}/{x}/{y}.png")
    )
    assert subdomains.tile_csp_source == "https://*.tiles.example.net"


@pytest.mark.parametrize(
    "url", ["ftp://tiles.example.net/{z}/{x}/{y}.png", "https://tiles.example.net/tile.png"]
)
def test_bad_tile_urls_are_refused(tmp_path: Path, url: str) -> None:
    assert any("MAP_TILE_URL" in p for p in problems(good_env(tmp_path, MAP_TILE_URL=url)))


def test_site_origin_is_the_only_trusted_origin_source(tmp_path: Path) -> None:
    config = load_config(good_env(tmp_path, SITE_BASE_URL="https://reports.example.org:8443/"))
    assert config.site_base_url == "https://reports.example.org:8443"
    assert config.site_origin == "https://reports.example.org:8443"


def test_blank_variables_count_as_unset(tmp_path: Path) -> None:
    config = load_config(good_env(tmp_path, LOG_LEVEL="", MAP_MARKER_CAP="  "))
    assert config.log_level == "INFO"
    assert config.map_marker_cap == 200


def test_the_config_repr_hides_secrets(tmp_path: Path) -> None:
    assert SECRET not in repr(load_config(good_env(tmp_path)))
