"""The shell: 911 banner, independence notice, demo label, language switch (WP-001 part B)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
from django.conf import settings
from django.test import Client

from incident_reporting.core import catalogue

STATIC_ROOT = Path(__file__).resolve().parents[3] / "src" / "incident_reporting" / "core" / "static"
LOCALE_PO = (
    Path(__file__).resolve().parents[3]
    / "src/incident_reporting/core/locale/es/LC_MESSAGES/django.po"
)
DEMO_EN = "Prototype with fictional demo data"
DEMO_ES = "Prototipo con datos de demostración ficticios"
SHELL_PATHS = ["/no-such-page", "/about", "/staff/queue"]

pytestmark = pytest.mark.django_db  # /about reads the site texts


@pytest.mark.parametrize("path", SHELL_PATHS)
def test_story_001_the_911_region_is_the_first_element_with_a_tel_link(
    client: Client, path: str
) -> None:
    html = client.get(path, follow=True).content.decode()
    body = html[html.index("<body>") + len("<body>") :].lstrip()
    assert body.startswith('<div role="region"')
    assert html.count('href="tel:911"') == 1
    assert "dismiss" not in html.lower()
    assert "emergency-banner" in html


def test_story_001_the_banner_is_sticky_in_the_css() -> None:
    css = (STATIC_ROOT / "core/css/app.css").read_text(encoding="utf-8")
    assert re.search(r"\.emergency-banner\s*\{[^}]*position:\s*sticky", css)


@pytest.mark.parametrize("path", SHELL_PATHS)
def test_story_002_independence_notice_and_wordmark_only(client: Client, path: str) -> None:
    html = client.get(path, follow=True).content.decode()
    assert "Independent community tool - not an official Miami-Dade County service." in html
    assert "<img" not in html


@pytest.mark.parametrize("path", SHELL_PATHS)
def test_req_029_demo_label_follows_demo_mode(client: Client, settings: Any, path: str) -> None:
    settings.DEMO_MODE = True
    html = client.get(path, follow=True).content.decode()
    assert f'<p class="demo-label">{DEMO_EN}</p>' in html
    assert html.index("demo-label") > html.index("<footer")
    settings.DEMO_MODE = False
    assert DEMO_EN not in client.get(path, follow=True).content.decode()


def test_story_017_spanish_text_and_lang_from_accept_language(client: Client) -> None:
    response = client.get("/no-such-page", headers={"accept-language": "es"})
    html = response.content.decode()
    assert '<html lang="es">' in html
    assert "Llamar al 911" in html
    assert DEMO_ES in html
    assert "Página no encontrada." in html


def test_story_017_the_language_cookie_beats_the_header(client: Client) -> None:
    client.cookies[settings.LANGUAGE_COOKIE_NAME] = "es"
    html = client.get("/no-such-page", headers={"accept-language": "en"}).content.decode()
    assert '<html lang="es">' in html


def test_story_017_the_switch_sets_the_cookie_and_refuses_an_unsafe_next(client: Client) -> None:
    ok = client.post("/i18n/setlang", {"language": "es", "next": "/about"})
    assert ok.status_code == 302
    assert ok["Location"] == "/about"
    assert client.cookies[settings.LANGUAGE_COOKIE_NAME].value == "es"
    unsafe = client.post("/i18n/setlang", {"language": "en", "next": "https://evil.example/"})
    assert unsafe["Location"] == "/"


def test_story_017_the_switch_lists_both_languages_with_their_own_lang(client: Client) -> None:
    html = client.get("/no-such-page").content.decode()
    assert 'lang="en" class="link-button" aria-current="true">English' in html
    assert 'lang="es" class="link-button">Español' in html


def test_story_017_an_unknown_language_falls_back_to_english(client: Client) -> None:
    html = client.get("/no-such-page", headers={"accept-language": "fr"}).content.decode()
    assert '<html lang="en">' in html


def test_the_staff_shell_is_english_even_with_a_spanish_browser(client: Client) -> None:
    response = client.get("/staff/queue", headers={"accept-language": "es"}, follow=True)
    html = response.content.decode()
    assert '<html lang="en">' in html
    assert "Call 911" in html


def test_the_staff_menu_hides_stub_links(client: Client, moderator: Any) -> None:
    client.force_login(moderator)
    html = client.get("/staff/").content.decode()
    assert "Review queue" not in html  # every route is still a stub in WP-001


def test_the_committed_mo_matches_the_po() -> None:
    mo = LOCALE_PO.with_suffix(".mo")
    expected = catalogue.write_mo(catalogue.parse_po(LOCALE_PO.read_text(encoding="utf-8")))
    assert mo.read_bytes() == expected, "run: python -m ... compile_catalogues"


def test_no_innerhtml_in_the_shared_javascript() -> None:
    for script in (STATIC_ROOT / "core/js").glob("*.js"):
        text = script.read_text(encoding="utf-8")
        for banned in (
            "innerHTML",
            "outerHTML",
            "insertAdjacentHTML",
            "document.write",
            "bindPopup(",
        ):
            assert banned not in text, f"{script.name} uses {banned}"


def test_the_demo_label_is_never_hidden_by_css() -> None:
    css = (STATIC_ROOT / "core/css/app.css").read_text(encoding="utf-8")
    block = re.search(r"\.demo-label\s*\{([^}]*)\}", css)
    assert block is not None
    assert "display: none" not in block.group(1)
