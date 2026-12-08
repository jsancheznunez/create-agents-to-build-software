"""Small helpers that walk the report flow with the Django test client."""

from __future__ import annotations

from typing import Any

from django.http import HttpResponse
from django.test import Client

DOWNTOWN = {"lat": "25.774123", "lng": "-80.193512"}  # inside Miami-Dade County
FORT_LAUDERDALE = {"lat": "26.122400", "lng": "-80.137300"}  # outside the county
DESCRIPTION = "A large pothole at the corner, deep enough to damage a tyre."
LOCATION_TEXT = "Corner of NW 7th St and 2nd Ave"


def draft_of(client: Client) -> dict[str, Any]:
    draft = client.session.get("draft")
    assert draft is not None, "the session has no draft"
    return dict(draft)


def answer_no(client: Client) -> HttpResponse:
    """Open the check and answer "No, it is not an emergency"."""
    assert client.get("/report/check").status_code == 200
    return client.post("/report/check", {"answer": "no"})


def post_where(client: Client, **fields: Any) -> HttpResponse:
    data: dict[str, Any] = {"category": "pothole", **DOWNTOWN, "location_source": "map"}
    data.update(fields)
    return client.post("/report/where", data)


def reach_details(client: Client) -> None:
    """Check answered, what and where done: the next page is step 3."""
    assert answer_no(client).status_code == 303
    assert post_where(client).status_code == 303


def post_details(client: Client, **fields: Any) -> HttpResponse:
    data: dict[str, Any] = {"description": DESCRIPTION}
    data.update(fields)
    return client.post("/report/details", data)


def reach_review(client: Client, **details: Any) -> None:
    reach_details(client)
    response = post_details(client, **details)
    assert response.status_code == 303, response.content.decode()[:500]


def text(response: HttpResponse) -> str:
    return response.content.decode("utf-8")
