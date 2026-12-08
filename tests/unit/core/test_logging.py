"""JSON logging and PII scrubbing (SR-120 to SR-123, REQ-156)."""

from __future__ import annotations

import io
import json
import logging
import logging.config
import warnings
from typing import Any

import pytest
from django.conf import settings
from django.test import RequestFactory
from django.urls import resolve

from incident_reporting.core.logging import (
    DROPPED_KEYS,
    JsonFormatter,
    PiiScrubFilter,
    mask_text,
)

REFERENCE = "K7QM-4TXP-9WDR"
EXPECTED_DROPPED = {
    "email", "reporter_email", "description", "lat", "lng", "location_text", "note", "body",
    "public_note", "internal_note", "reason", "reference", "duplicate_reference", "password",
    "current_password", "new_password", "new_password_confirm", "password_confirm", "token",
    "submission_token", "website", "name", "csrfmiddlewaretoken", "sid", "cookie",
    "authorization", "next", "remote_addr", "ip",
}  # fmt: skip


def emit(**extra: Any) -> dict[str, Any]:
    """Send one record through the real filter and formatter and parse the JSON line."""
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    handler.addFilter(PiiScrubFilter())
    logger = logging.getLogger("tests.scrub")
    logger.propagate = False
    logger.handlers = [handler]
    logger.setLevel(logging.DEBUG)
    message = extra.pop("message", "event")
    args = extra.pop("args", ())
    exc_info = extra.pop("exc_info", None)
    logger.warning(message, *args, extra=extra, exc_info=exc_info)
    return json.loads(stream.getvalue())  # type: ignore[no-any-return]


def test_the_dropped_key_list_is_the_contract_list() -> None:
    assert DROPPED_KEYS == EXPECTED_DROPPED


@pytest.mark.parametrize("key", sorted(EXPECTED_DROPPED - {"name"}))
def test_sr121_each_listed_key_is_dropped(key: str) -> None:
    line = emit(**{key: "value-that-must-not-appear", "report_id": 7})
    assert key not in line
    assert "value-that-must-not-appear" not in json.dumps(line)
    assert line["report_id"] == 7


def test_sr121_dropped_keys_are_removed_inside_nested_values() -> None:
    line = emit(details={"email": "a@b.org", "kept": "ok", "inner": {"password": "x", "n": 1}})
    assert line["details"] == {"kept": "ok", "inner": {"n": 1}}


@pytest.mark.parametrize(
    ("text", "masked"),
    [
        ("mail jane.doe+x@example.org now", "mail [email] now"),
        (f"ref {REFERENCE} found", "ref [reference] found"),
        ("ref K7QM4TXP9WDR found", "ref [reference] found"),
        ("point 25.774123,-80.193512 set", "point [coordinates],[coordinates] set"),
        ("client 203.0.113.42 sent", "client [ip] sent"),
        ("client 2001:db8::1 sent", "client [ip] sent"),
        ("client ::1 sent", "client [ip] sent"),
        ("client fe80:0:0:0:1:2:3:4 sent", "client [ip] sent"),
    ],
)
def test_sr121_patterns_are_masked_anywhere_in_a_message(text: str, masked: str) -> None:
    assert mask_text(text) == masked
    assert emit(message=text)["message"] == masked


@pytest.mark.parametrize(
    "text", ["took 12:30:45 to run", "version 1.2.3", "rounded 25.77", "HELLO WORLD", "count=42"]
)
def test_ordinary_text_is_left_alone(text: str) -> None:
    assert mask_text(text) == text


def test_message_arguments_are_masked_too() -> None:
    line = emit(message="failed for %s at %s", args=("a@b.org", "203.0.113.9"))
    assert line["message"] == "failed for [email] at [ip]"


def test_sr122_the_request_is_logged_as_a_url_name_never_a_path() -> None:
    token = "0123456789abcdef0123456789abcdef"
    request = RequestFactory().get(f"/report/photos/{token}", {"q": "secret-term"})
    request.resolver_match = resolve(f"/report/photos/{token}")
    line = emit(message="Not Found: %s", args=(request.path,), request=request, status_code=404)
    assert line["route"] == "wizard:draft_thumb"
    assert line["status"] == 404
    dumped = json.dumps(line)
    assert token not in dumped
    assert "secret-term" not in dumped
    assert "request" not in line


def test_sr122_unresolved_paths_are_not_logged_either() -> None:
    request = RequestFactory().get("/unsubscribe/whatever-secret?x=1")
    request.resolver_match = None
    line = emit(message="Not Found: %s", args=(request.get_full_path(),), request=request)
    assert line["route"] == "unresolved"
    assert "whatever-secret" not in json.dumps(line)


def test_sr123_exceptions_log_type_module_and_line_with_a_scrubbed_message() -> None:
    try:
        raise ValueError("bad value for owner@example.org")
    except ValueError:
        import sys

        line = emit(message="boom", exc_info=sys.exc_info())
    summary = line["exc_summary"]
    assert summary["type"] == "builtins.ValueError"
    assert summary["module"] == __name__
    assert isinstance(summary["line"], int)
    assert summary["message"] == "bad value for [email]"
    dumped = json.dumps(line)
    assert "owner@example.org" not in dumped
    assert "Traceback" not in dumped


def test_exception_frame_locals_are_never_logged() -> None:
    def explode() -> None:
        secret_local = "local-secret-marker"
        raise RuntimeError(f"failed {len(secret_local)}")

    try:
        explode()
    except RuntimeError:
        import sys

        line = emit(message="boom", exc_info=sys.exc_info())
    assert "local-secret-marker" not in json.dumps(line)


def test_every_line_has_time_level_logger_and_message() -> None:
    line = emit(message="hello")
    assert set(line) >= {"time", "level", "logger", "message"}
    assert line["level"] == "WARNING"
    assert line["logger"] == "tests.scrub"


# --- SR-120: the handler, not only the loggers, carries the filter -------------------------------


def test_sr120_the_filter_and_formatter_are_attached_to_the_handler() -> None:
    handler = settings.LOGGING["handlers"]["app_console"]
    assert handler["filters"] == ["pii_scrub"]
    assert handler["formatter"] == "json"


@pytest.mark.parametrize(
    "logger_name",
    [
        "",
        "tests.anything",
        "django",
        "django.request",
        "django.security.csrf",
        "django.security.DisallowedHost",
        "django.db.backends",
        "gunicorn.error",
        "py.warnings",
    ],
)
def test_sr120_records_from_every_named_logger_are_scrubbed(
    captured_logging: io.StringIO, logger_name: str
) -> None:
    logging.getLogger(logger_name).error("user owner@example.org at 203.0.113.7", extra={"ip": "x"})
    line = json.loads(captured_logging.getvalue().strip().splitlines()[-1])
    assert line["message"] == "user [email] at [ip]"
    assert "ip" not in line


def test_sr120_python_warnings_pass_through_the_handler(captured_logging: io.StringIO) -> None:
    # CoreConfig.ready() already captured warnings, but pytest swaps the hook per test: reinstall.
    logging.captureWarnings(False)
    logging.captureWarnings(True)
    # pytest records warnings.warn() itself, so call the hook that captureWarnings installed.
    warnings.showwarning(UserWarning("contact owner@example.org"), UserWarning, "module.py", 7)
    assert "owner@example.org" not in captured_logging.getvalue()
    assert "[email]" in captured_logging.getvalue()
