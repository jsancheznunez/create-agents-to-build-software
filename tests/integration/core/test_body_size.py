"""The body-size middleware refuses before the view runs and before the body is read (SR-090)."""

from __future__ import annotations

import logging
from typing import Any

import pytest
from django.test import Client

from tests.integration.core import urls_probe

PROBE = "tests.integration.core.urls_probe"
MIB = 1024 * 1024

pytestmark = pytest.mark.urls(PROBE)


@pytest.fixture(autouse=True)
def clear_calls() -> None:
    urls_probe.CALLS.clear()


class ExplodingInput:
    """A request body that fails the test if anything reads it."""

    def read(self, *args: Any) -> bytes:
        raise AssertionError("the body must not be read")

    readline = read


def declared(client: Client, path: str, length: int, **extra: Any) -> Any:
    return client.generic(
        "POST", path, b"", content_type="text/plain", CONTENT_LENGTH=str(length), **extra
    )


def test_sr090_33_mib_declared_on_details_gets_413_and_the_view_is_not_called() -> None:
    response = declared(Client(), "/report/details", 33 * MIB)
    assert response.status_code == 413
    assert urls_probe.CALLS == []
    assert b"The upload is too large" in response.content


def test_sr090_one_byte_over_32_mib_is_refused_and_exactly_32_mib_passes() -> None:
    assert declared(Client(), "/report/details", 32 * MIB + 1).status_code == 413
    assert declared(Client(), "/report/details", 32 * MIB).status_code == 200
    assert urls_probe.CALLS == ["POST"]


def test_sr090_31_mib_passes() -> None:
    assert declared(Client(), "/report/details", 31 * MIB).status_code == 200


def test_sr090_other_routes_are_capped_at_1_mib() -> None:
    assert declared(Client(), "/report/check", MIB + 1).status_code == 413
    assert declared(Client(), "/report/check", MIB).status_code == 200
    assert declared(Client(), "/lookup", MIB + 1).status_code == 413
    assert urls_probe.CALLS == ["POST"]


def test_sr090_a_chunked_post_without_content_length_gets_411() -> None:
    response = Client().generic(
        "POST", "/report/details", b"", content_type="text/plain", HTTP_TRANSFER_ENCODING="chunked"
    )
    assert response.status_code == 411
    assert urls_probe.CALLS == []
    assert b"The upload is too large" in response.content


def test_sr090_the_refusal_happens_before_the_body_is_read() -> None:
    too_big = declared(Client(), "/report/details", 40 * MIB, **{"wsgi.input": ExplodingInput()})
    assert too_big.status_code == 413
    no_length = Client().generic("POST", "/report/details", b"", **{"wsgi.input": ExplodingInput()})
    assert no_length.status_code == 411


@pytest.mark.parametrize("length", ["abc", "-5", "1e3"])
def test_a_malformed_content_length_gets_400(length: str) -> None:
    response = Client().generic("POST", "/report/check", b"", CONTENT_LENGTH=length)
    assert response.status_code == 400
    assert urls_probe.CALLS == []


def test_get_requests_are_not_size_checked() -> None:
    response = Client().generic("GET", "/report/check", b"", CONTENT_LENGTH=str(50 * MIB))
    assert response.status_code == 200


def test_the_refusal_page_has_security_headers_and_the_shell_basics() -> None:
    response = declared(Client(), "/report/details", 33 * MIB)
    assert response["X-Content-Type-Options"] == "nosniff"
    assert "Content-Security-Policy" in response
    assert response["Cache-Control"] == "no-store"
    assert b"tel:911" in response.content


def test_the_refusal_uses_the_visitors_language() -> None:
    response = declared(Client(), "/report/details", 33 * MIB, HTTP_ACCEPT_LANGUAGE="es")
    assert b'lang="es"' in response.content


def test_the_refusal_is_logged_with_route_and_status_only(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        declared(Client(), "/report/details", 33 * MIB)
    record = next(r for r in caplog.records if r.getMessage() == "request_too_large")
    assert record.__dict__["route"] == "recording_details"
    assert record.__dict__["status"] == 413
    assert record.levelno == logging.WARNING
