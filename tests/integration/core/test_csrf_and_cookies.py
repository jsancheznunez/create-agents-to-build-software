"""CSRF on every POST, cookie attributes and the language switch (SR-040 to SR-051, SR-135)."""

from __future__ import annotations

from typing import Any

import pytest
from django.test import Client

from tests.integration.core.urlwalk import RouteInfo, iter_routes

PROBE = "tests.integration.core.urls_probe"
ROUTES = iter_routes()


@pytest.mark.parametrize("route", ROUTES, ids=[r.view_name for r in ROUTES])
def test_sr040_a_post_without_a_token_is_refused_on_every_route(
    route: RouteInfo, csrf_client: Client
) -> None:
    response = csrf_client.post(route.path, {"field": "value"})
    assert response.status_code == 403
    assert b"Go back and try again." in response.content


@pytest.mark.urls(PROBE)
def test_sr040_a_post_with_a_valid_token_passes_the_csrf_check(csrf_client: Client) -> None:
    token = csrf_client.get("/probe/csrf").content.decode()
    response = csrf_client.post(
        "/i18n/setlang", {"language": "es", "next": "/", "csrfmiddlewaretoken": token}
    )
    assert response.status_code == 302


@pytest.mark.urls(PROBE)
def test_sr041_the_csrf_header_works_for_xhr(csrf_client: Client) -> None:
    token = csrf_client.get("/probe/csrf").content.decode()
    response = csrf_client.post("/i18n/setlang", {"language": "es"}, headers={"X-CSRFToken": token})
    assert response.status_code == 302


@pytest.mark.urls(PROBE)
def test_sr041_sr042_the_csrf_cookie_attributes() -> None:
    response = Client().get("/probe/csrf")
    cookie = response.cookies["csrftoken"]
    assert cookie["httponly"] is True
    assert cookie["samesite"] == "Lax"
    assert cookie["secure"] == ""
    assert cookie["domain"] == ""


@pytest.mark.urls(PROBE)
def test_sr042_the_csrf_cookie_is_secure_with_secure_cookies(settings: Any) -> None:
    settings.CSRF_COOKIE_SECURE = True
    assert Client().get("/probe/csrf").cookies["csrftoken"]["secure"] is True


@pytest.mark.urls(PROBE)
@pytest.mark.django_db
def test_sr050_the_session_cookie_attributes() -> None:
    response = Client().get("/probe/session")
    cookie = response.cookies["sid"]
    assert cookie["httponly"] is True
    assert cookie["samesite"] == "Lax"
    assert cookie["path"] == "/"
    assert cookie["domain"] == ""
    assert cookie["secure"] == ""
    assert cookie["max-age"] == 86400


@pytest.mark.urls(PROBE)
@pytest.mark.django_db
def test_sr050_the_session_cookie_is_secure_with_secure_cookies(settings: Any) -> None:
    settings.SESSION_COOKIE_SECURE = True
    assert Client().get("/probe/session").cookies["sid"]["secure"] is True


@pytest.mark.django_db
def test_sr050_the_session_is_stored_in_the_database_as_json() -> None:
    from django.contrib.sessions.models import Session

    session = Client().session
    session["draft"] = {"v": 1}
    session.save()
    stored = Session.objects.get(session_key=session.session_key)
    assert stored.get_decoded() == {"draft": {"v": 1}}


def test_sr051_the_language_cookie_attributes() -> None:
    response = Client().post("/i18n/setlang", {"language": "es", "next": "/about"})
    assert response.status_code == 302
    cookie = response.cookies["django_language"]
    assert cookie.value == "es"
    assert cookie["httponly"] is True
    assert cookie["samesite"] == "Lax"
    assert cookie["secure"] == ""


def test_sr051_the_language_cookie_is_secure_with_secure_cookies(settings: Any) -> None:
    settings.LANGUAGE_COOKIE_SECURE = True
    response = Client().post("/i18n/setlang", {"language": "es", "next": "/about"})
    assert response.cookies["django_language"]["secure"] is True


@pytest.mark.parametrize(
    "unsafe",
    [
        "//evil.example",
        "/\\evil.example",
        "https://evil.example",
        "javascript:alert(1)",
        "///evil.example",
    ],
)
def test_sr135_set_language_refuses_unsafe_next_values(unsafe: str) -> None:
    response = Client().post("/i18n/setlang", {"language": "es", "next": unsafe})
    assert response.status_code == 302
    assert response["Location"] == "/"


def test_set_language_follows_a_safe_next_value() -> None:
    response = Client().post("/i18n/setlang", {"language": "es", "next": "/about"})
    assert response["Location"] == "/about"


def test_set_language_ignores_an_unknown_language() -> None:
    response = Client().post("/i18n/setlang", {"language": "xx", "next": "/about"})
    assert "django_language" not in response.cookies


@pytest.mark.django_db
def test_the_chosen_language_is_used_on_the_next_page() -> None:
    client = Client()
    client.post("/i18n/setlang", {"language": "es", "next": "/about"})
    assert b'lang="es"' in client.get("/about").content


@pytest.mark.django_db
def test_the_language_follows_accept_language_without_a_cookie() -> None:
    response = Client().get("/about", headers={"Accept-Language": "es-MX,es;q=0.9"})
    assert b'lang="es"' in response.content
    assert response["Content-Language"] == "es"


@pytest.mark.django_db
def test_an_unsupported_language_falls_back_to_english() -> None:
    response = Client().get("/about", headers={"Accept-Language": "fr"})
    assert b'lang="en"' in response.content


@pytest.mark.django_db
def test_staff_pages_are_always_english(moderator: Any) -> None:
    client = Client()
    client.force_login(moderator)
    client.cookies["django_language"] = "es"
    response = client.get("/staff/queue", headers={"Accept-Language": "es"})
    assert b'lang="en"' in response.content
    assert response["Content-Language"] == "en"
