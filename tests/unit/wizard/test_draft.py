"""The session draft: age, token ownership and completeness (SR-056, SR-096, contract 10)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from django.contrib.sessions.backends.db import SessionStore

from incident_reporting.wizard import draft as drafts

START = datetime(2026, 12, 8, 15, 0, 0, tzinfo=UTC)
TOKEN = "0123456789abcdef0123456789abcdef"

pytestmark = pytest.mark.django_db


def fresh() -> tuple[SessionStore, drafts.DraftData]:
    session = SessionStore()
    return session, drafts.create(session, now=START)


def test_a_new_draft_has_the_contract_structure() -> None:
    session, draft = fresh()
    assert set(draft) == {
        "v",
        "created_at",
        "check_passed",
        "category",
        "lat",
        "lng",
        "location_source",
        "location_text",
        "description",
        "noticed_on",
        "email",
        "photos",
        "submission_token",
    }
    assert draft["v"] == 1
    assert draft["created_at"] == "2026-12-08T15:00:00Z"
    assert draft["check_passed"] is False
    assert draft["photos"] == []
    assert len(draft["submission_token"]) >= 43  # token_urlsafe(32)
    assert session["draft"] == draft


def test_every_draft_gets_its_own_submission_token() -> None:
    assert fresh()[1]["submission_token"] != fresh()[1]["submission_token"]


def test_starting_a_draft_forgets_the_last_reference() -> None:
    session = SessionStore()
    session[drafts.LAST_REFERENCE_KEY] = "K7QM4TXP9WDR"
    drafts.create(session, now=START)
    assert drafts.LAST_REFERENCE_KEY not in session


def test_sr056_a_draft_is_kept_at_23h59_and_discarded_at_24h01() -> None:
    session, _draft = fresh()
    assert drafts.load(session, now=START + timedelta(hours=23, minutes=59)) is not None
    assert drafts.load(session, now=START + timedelta(hours=24, minutes=1)) is None
    assert "draft" not in session


@pytest.mark.parametrize(
    "broken",
    ["text", 5, {}, {"v": 2, "created_at": "2026-12-08T15:00:00Z"}, {"v": 1, "created_at": "x"}],
)
def test_an_unreadable_draft_is_discarded(broken: object) -> None:
    session = SessionStore()
    session["draft"] = broken
    assert drafts.load(session, now=START) is None
    assert "draft" not in session


@pytest.mark.parametrize(
    ("token", "owned"),
    [
        (TOKEN, True),
        (TOKEN.upper(), False),
        ("../" + TOKEN[3:], False),
        (TOKEN[:-1], False),
        ("f" * 32, False),  # well formed, but not this session's
        ("", False),
    ],
)
def test_sr096_only_a_well_formed_token_of_this_draft_is_owned(token: str, owned: bool) -> None:
    session, draft = fresh()
    draft["photos"] = [{"token": TOKEN, "name": "a.jpg", "width": 1, "height": 1, "bytes": 1}]
    drafts.save(session, draft)
    assert (drafts.owned_token(session, token) == token) is owned


def test_sr096_no_draft_owns_no_token() -> None:
    assert drafts.owned_token(SessionStore(), TOKEN) is None


def test_first_incomplete_walks_the_steps_in_order() -> None:
    _session, draft = fresh()
    assert drafts.first_incomplete(draft) == "wizard:check"
    draft["check_passed"] = True
    assert drafts.first_incomplete(draft) == "wizard:where"
    draft["category"] = "pothole"
    assert drafts.first_incomplete(draft) == "wizard:where"  # no location yet
    draft["location_text"] = "Corner of Main St"
    assert drafts.first_incomplete(draft) == "wizard:details"
    draft["description"] = "short"
    assert drafts.first_incomplete(draft) == "wizard:details"
    draft["description"] = "A pothole that is long enough"
    assert drafts.first_incomplete(draft) is None


def test_has_content_ignores_the_check_answer_only() -> None:
    _session, draft = fresh()
    draft["check_passed"] = True
    assert drafts.has_content(draft) is False
    draft["lat"], draft["lng"] = "25.77", "-80.19"
    assert drafts.has_content(draft) is True
