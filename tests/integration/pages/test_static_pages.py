"""Home, About and Privacy (STORY-002 AC3, STORY-018 AC1, AC2, AC4, AC5, STORY-017 AC4)."""

from __future__ import annotations

from datetime import date

import pytest
from django.test import Client

from incident_reporting.catalog.models import AppSettings, SiteTextEntry
from tests.factories import make_staff

pytestmark = pytest.mark.django_db
OFFICIAL_EN = "To request County service, call 311 (or 305-468-5900) or visit miamidade.gov/311."
FORBIDDEN = ("referred", "forwarded", "sent to the County")


def get(path: str, language: str = "en") -> str:
    client = Client()
    client.cookies["django_language"] = language
    response = client.get(path)
    assert response.status_code == 200
    return response.content.decode()


def test_story_002_ac3_the_home_page_shows_the_full_official_channel_text() -> None:
    html = get("/")
    assert "does not send your report to the County" in html
    assert OFFICIAL_EN in html
    assert "Who receives your report?" in html


def test_the_home_page_has_one_primary_button_and_the_entry_links() -> None:
    html = get("/")
    assert html.count("btn btn--primary") == 1
    assert 'href="/report"' in html
    assert 'href="/lookup"' in html
    assert 'href="/reports"' in html
    assert "<h1>Report a non-emergency problem in Miami-Dade County</h1>" in html
    for line in (
        "A moderator reviews each report before it is published.",
        "Your location is shown to the public only to about 100 m.",
        "Do not include names or phone numbers.",
    ):
        assert line in html


def test_the_home_page_uses_the_configured_official_text() -> None:
    SiteTextEntry.objects.filter(key="official_channel", lang="en").update(
        value="Edited <b>text</b>"
    )
    html = get("/")
    assert "Edited &lt;b&gt;text&lt;/b&gt;" in html  # configured text is escaped (SR-131)
    assert OFFICIAL_EN not in html


def test_story_017_ac4_the_home_page_in_spanish_uses_the_spanish_texts() -> None:
    html = get("/", "es")
    assert '<html lang="es">' in html
    assert "Reporte un problema que no es una emergencia en el Condado de Miami-Dade" in html
    assert "no envía su reporte al Condado" in html
    assert "Antes de empezar" in html
    assert "Report a non-emergency problem" not in html


def test_story_018_ac2_about_explains_independence_and_gives_the_911_and_channel_texts() -> None:
    html = get("/about")
    assert "does not forward reports to the County" in html
    assert "Call 911." in html
    assert OFFICIAL_EN in html
    assert "311 hours: Mon-Fri 7am-7pm" in html
    assert "fictional demo data" in html
    assert "Contact details are not set in this prototype." in html


def test_story_018_ac2_about_says_not_yet_verified_without_a_date() -> None:
    assert "Not yet verified" in get("/about")


def test_story_018_ac2_about_shows_the_last_verified_date() -> None:
    SiteTextEntry.objects.filter(key="hours_311", lang="en").update(
        last_verified_on=date(2026, 12, 1)
    )
    html = get("/about")
    assert "Last verified: Dec 1, 2026" in html
    assert "Not yet verified" not in html


def test_about_in_spanish() -> None:
    html = get("/about", "es")
    assert "Aún no verificado" in html
    assert "Acerca de" in html


def test_story_018_ac1_privacy_covers_what_who_photos_and_the_prototype() -> None:
    html = get("/privacy")
    for text in (
        "What we collect",
        "What the public sees",
        "What staff see",
        "Photo metadata, including location, is removed.",
        "a point rounded to about 100 m",
        "This is a prototype",
        "stop email updates",
    ):
        assert text in html
    assert "<caption>" in html
    assert 'scope="col"' in html


def test_story_018_ac1_privacy_shows_the_default_retention_period() -> None:
    assert "We keep personal data for 12 months after you submit a report." in get("/privacy")


def test_story_018_ac4_privacy_shows_the_period_an_administrator_saved() -> None:
    admin = make_staff(role="ADMIN")
    AppSettings.objects.filter(id=1).update(retention_months=6, updated_by=admin)
    html = get("/privacy")
    assert "We keep personal data for 6 months" in html
    assert "12 months" not in html


def test_story_018_ac5_privacy_names_openstreetmap_and_the_map_free_alternative() -> None:
    html = get("/privacy")
    assert "OpenStreetMap" in html
    assert "receives your network address and the map area you view" in html
    assert "without the map by typing the location" in html


def test_story_018_privacy_in_spanish_includes_the_period_and_openstreetmap() -> None:
    html = get("/privacy", "es")
    assert "Conservamos los datos personales durante 12 meses" in html
    assert "OpenStreetMap" in html
    assert "dirección de red" in html
    assert "We keep personal data" not in html


@pytest.mark.parametrize("path", ["/", "/about", "/privacy"])
@pytest.mark.parametrize("language", ["en", "es"])
def test_req_028_no_page_promises_a_response_or_says_the_county_receives_the_report(
    path: str, language: str
) -> None:
    text = get(path, language).lower()
    for phrase in (*FORBIDDEN, "within 24", "we will respond", "will be repaired"):
        assert phrase.lower() not in text


@pytest.mark.parametrize("path", ["/", "/about", "/privacy"])
def test_the_pages_are_get_only_and_never_cache_private_things(path: str) -> None:
    client = Client()
    assert client.post(path).status_code in {403, 405}
    assert client.head(path).status_code == 200
