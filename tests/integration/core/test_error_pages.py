"""Error pages and the stub page (contract section 3, SR-012, SR-123)."""

from __future__ import annotations

import json
from typing import Any

import pytest
from django.http import HttpResponse
from django.test import Client, RequestFactory

from incident_reporting.core import views
from incident_reporting.core.stubs import not_built_response

PROBE = "tests.integration.core.urls_probe"
DEMO_LINE = b"Prototype with fictional demo data"


def first_region_precedes_main(html: bytes) -> bool:
    text = html.decode()
    return 0 <= text.find('role="region"') < text.find("<main")


def test_a_404_page_is_inside_the_shell(client: Client) -> None:
    response = client.get("/no-such-page")
    assert response.status_code == 404
    assert b"Page not found." in response.content
    assert b'href="tel:911"' in response.content
    assert first_region_precedes_main(response.content)
    assert b"dismiss" not in response.content.lower()


def test_the_stub_page_says_not_built_yet() -> None:
    response = not_built_response(RequestFactory().get("/anything"))
    assert response.status_code == 501
    assert b"Not built yet" in response.content
    assert b'href="tel:911"' in response.content


@pytest.mark.django_db
@pytest.mark.parametrize("path", ["/no-such-page", "/about"])
def test_the_demo_label_follows_demo_mode(client: Client, settings: Any, path: str) -> None:
    settings.DEMO_MODE = True
    assert DEMO_LINE in client.get(path).content
    settings.DEMO_MODE = False
    assert DEMO_LINE not in client.get(path).content


@pytest.mark.urls(PROBE)
def test_a_500_page_has_no_traceback_and_keeps_the_banner_and_demo_label() -> None:
    response = Client(raise_request_exception=False).get("/probe/boom")
    assert response.status_code == 500
    text = response.content.decode()
    assert "Something went wrong on our side. Please try again." in text
    assert "Traceback" not in text
    assert "RuntimeError" not in text
    assert "owner@example.org" not in text
    assert 'href="tel:911"' in text
    assert DEMO_LINE.decode() in text


@pytest.mark.urls(PROBE)
def test_a_json_route_gets_a_problem_document_on_500() -> None:
    response = Client(raise_request_exception=False).get("/api/probe-boom")
    assert response.status_code == 500
    assert response["Content-Type"] == "application/problem+json"
    body = response.json()
    assert body == {"type": "/problems/internal", "title": "Internal error", "status": 500}
    assert "owner@example.org" not in json.dumps(body)


def test_the_500_handler_does_not_depend_on_context_processors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def failing(request: object) -> dict[str, object]:
        raise AssertionError("context processors must not run for the 500 page")

    monkeypatch.setattr("incident_reporting.core.context_processors.demo_mode", failing)
    response = views.server_error(RequestFactory().get("/anything"))
    assert response.status_code == 500
    assert DEMO_LINE in response.content


def test_the_csrf_failure_page_is_a_403_in_the_shell(csrf_client: Client) -> None:
    response = csrf_client.post("/lookup")
    assert response.status_code == 403
    assert b"Go back and try again." in response.content
    assert b'href="tel:911"' in response.content


def test_handlers_return_the_documented_statuses() -> None:
    request = RequestFactory().get("/x")
    cases: list[tuple[HttpResponse, int, bytes]] = [
        (views.bad_request(request, Exception()), 400, b"could not be understood"),
        (
            views.permission_denied(request, Exception()),
            403,
            b"You do not have access to this page.",
        ),
        (views.page_not_found(request, Exception()), 404, b"Page not found."),
        (views.csrf_failure(request), 403, b"Go back and try again."),
    ]
    for response, status, text in cases:
        assert response.status_code == status
        assert text in response.content


def test_sr012_debug_is_off_so_django_never_renders_its_debug_page(client: Client) -> None:
    response = client.get("/no-such-page")
    assert b"You're seeing this error because you have" not in response.content
    assert b"URLconf" not in response.content
