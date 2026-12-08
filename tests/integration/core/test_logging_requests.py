"""Request-time log privacy (SR-120 to SR-123): what actually reaches the log stream."""

from __future__ import annotations

import io
import json
from typing import Any

import pytest
from django.test import Client

PROBE = "tests.integration.core.urls_probe"


def lines(stream: io.StringIO) -> list[dict[str, Any]]:
    return [json.loads(line) for line in stream.getvalue().splitlines() if line.strip()]


@pytest.mark.urls(PROBE)
def test_sr123_a_forced_exception_logs_no_marker_and_no_traceback(
    captured_logging: io.StringIO,
) -> None:
    Client(raise_request_exception=False).get("/probe/boom")
    output = captured_logging.getvalue()
    assert output, "the exception must be logged"
    assert "owner@example.org" not in output
    assert "203.0.113.9" not in output
    assert "Traceback" not in output
    error = next(line for line in lines(captured_logging) if "exc_summary" in line)
    assert error["exc_summary"]["type"] == "builtins.RuntimeError"
    assert error["exc_summary"]["message"] == "explosion for [email] from [ip]"
    assert error["route"] == "tests.integration.core.urls_probe.boom"
    assert "/probe/boom" not in output


def test_sr122_an_unknown_path_is_logged_as_unresolved_never_as_a_path(
    captured_logging: io.StringIO,
) -> None:
    Client().get("/report/photos/not-a-token-secret-path?q=secret-query")
    output = captured_logging.getvalue()
    assert "secret-query" not in output
    assert "not-a-token-secret-path" not in output
    assert any(line.get("route") == "unresolved" for line in lines(captured_logging))


def test_sr122_a_bad_host_is_logged_without_the_client_address(
    captured_logging: io.StringIO,
) -> None:
    Client().get("/about", HTTP_HOST="evil.example", REMOTE_ADDR="198.51.100.23")
    assert "198.51.100.23" not in captured_logging.getvalue()


def test_every_line_is_json_with_the_basic_fields(captured_logging: io.StringIO) -> None:
    Client().get("/no-such-page")
    parsed = lines(captured_logging)
    assert parsed
    for line in parsed:
        assert {"time", "level", "logger", "message"} <= set(line)
