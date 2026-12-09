"""QA acceptance tests, round 1 (plain Django test client; Playwright is not installed here).

Named STORY-### ACn so the QA report can map them. They drive the real URLs, forms and sessions
like a browser would, without reaching into the service layer.
"""

from __future__ import annotations

import re
from collections.abc import Callable

import pytest
from django.test import Client

from incident_reporting.staff.models import StaffUser

pytestmark = pytest.mark.django_db

REFERENCE = re.compile(r"[A-Z0-9]{4}(?:-[A-Z0-9]{4})+")


def _token(client: Client, url: str) -> str:
    html = client.get(url).content.decode()
    match = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html)
    assert match, url
    return match.group(1)


def _submit_report(client: Client, description: str, point: tuple[str, str]) -> str:
    client.post("/report/check", {"answer": "no"})
    where = client.get("/report/where").content.decode()
    category = re.findall(r'name="category" value="([^"]+)"', where)[0]
    client.post(
        "/report/where",
        {"category": category, "lat": point[0], "lng": point[1], "action": "continue"},
    )
    client.post("/report/details", {"description": description, "action": "continue"})
    client.post("/report/submit", {})
    done = client.get("/report/done").content.decode()
    found = REFERENCE.findall(re.sub(r"<[^>]+>", " ", done))
    assert found, "no reference on the confirmation page"
    return found[0]


@pytest.mark.parametrize(
    "path", ["/", "/about", "/privacy", "/lookup", "/reports", "/report/check"]
)
@pytest.mark.parametrize("lang", ["en", "es"])
def test_story_001_ac1_ac4_911_banner_first_with_tel_link_and_no_dismiss(
    client: Client, path: str, lang: str
) -> None:
    client.post("/i18n/setlang", {"language": lang, "next": "/"})
    html = client.get(path).content.decode()
    assert html.index("911") < html.index("<main")
    assert 'href="tel:911"' in html
    assert "dismiss" not in html.lower()


@pytest.mark.parametrize("lang", ["en", "es"])
def test_story_002_ac1_ac3_independence_notice_and_official_channel_text_on_home(
    client: Client, lang: str
) -> None:
    client.post("/i18n/setlang", {"language": lang, "next": "/"})
    html = client.get("/").content.decode()
    assert 'href="/about"' in html
    if lang == "en":
        assert "Independent community tool - not an official Miami-Dade County service" in html
        assert "does not send your report to the County" in html
    else:
        assert "Herramienta comunitaria independiente" in html
        assert "no envía su reporte al Condado" in html


def test_story_035_ac3_demo_footer_on_public_and_staff_pages(client: Client) -> None:
    for path in ("/", "/staff/sign-in", "/nope-404"):
        assert "Prototype with fictional demo data" in client.get(path).content.decode()


def test_story_003_ac2_ac3_ac4_emergency_check(client: Client) -> None:
    assert client.get("/report/where").status_code == 303  # AC4: no answer yet
    for answer in ("yes", "unsure"):
        reply = client.post("/report/check", {"answer": answer})
        assert "call-911" in reply["Location"]
        assert client.get("/report/where").status_code == 303
    assert client.post("/report/check", {}).status_code == 400
    assert client.post("/report/check", {"answer": "no"})["Location"].endswith("/report/where")
    assert client.get("/report/where").status_code == 200


def test_story_004_ac1_twelve_categories_listed(client: Client) -> None:
    client.post("/report/check", {"answer": "no"})
    html = client.get("/report/where").content.decode()
    assert len(re.findall(r'name="category" value="', html)) == 12


def test_story_007_ac1_ac2_description_boundaries(client: Client) -> None:
    client.post("/report/check", {"answer": "no"})
    category = re.findall(
        r'name="category" value="([^"]+)"', client.get("/report/where").content.decode()
    )[0]
    client.post(
        "/report/where",
        {"category": category, "location_text": "Corner of A and B", "action": "continue"},
    )
    for text, status in (("a" * 9, 400), ("a" * 10, 303), ("a" * 2000, 303), ("a" * 2001, 400)):
        reply = client.post("/report/details", {"description": text, "action": "continue"})
        assert reply.status_code == status, len(text)


def test_story_010_012_014_submit_lookup_and_browse_privacy(
    client: Client, settings: object, make_staff: Callable[..., StaffUser]
) -> None:
    settings.MIN_SUBMIT_SECONDS = 0  # type: ignore[attr-defined]
    reference = _submit_report(
        client, "QA pothole near the school entrance", ("25.7617", "-80.1918")
    )
    # AC (STORY-010 AC5): reloading the confirmation shows the same reference, no second report
    assert REFERENCE.findall(client.get("/report/done").content.decode())[0] == reference

    # STORY-012 AC1: lookup shows "Awaiting review" only, by POST
    lookup = Client()
    reply = lookup.post("/lookup", {"reference": reference})
    body = reply.content.decode()
    assert reply.status_code == 200
    assert "Awaiting review" in body
    assert "<img" not in body
    assert lookup.post("/lookup", {"reference": "AAAA-BBBB-CCCC"}).status_code == 404

    # STORY-014: nothing unapproved in the public list or the map data, no exact coordinates
    anon = Client()
    assert "QA pothole" not in anon.get("/reports").content.decode()
    points = anon.get("/api/v1/public/map-points").content.decode()
    assert "25.7617" not in points
    assert "-80.1918" not in points
    assert "@" not in points


def test_story_019_031_staff_pages_need_sign_in_and_admin_pages_need_admin(
    client: Client, moderator: StaffUser, administrator: StaffUser
) -> None:
    for path in ("/staff/queue", "/staff/accounts", "/staff/reports/1", "/staff/photos/1"):
        assert client.get(path).status_code == 302
    client.force_login(moderator)
    assert client.get("/staff/queue").status_code == 200
    assert client.get("/staff/accounts").status_code == 403
    client.force_login(administrator)
    assert client.get("/staff/accounts").status_code == 200


def test_story_011_ac1_oversized_body_is_refused_with_413(client: Client) -> None:
    assert client.post("/lookup", {"reference": "A" * 3_000_000}).status_code == 413
