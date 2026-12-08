"""The server-side report draft kept in the session (ADR-006, contract section 10).

Only this module reads or writes ``session["draft"]``. A draft is discarded when it is older than
24 hours, counted from its creation and whatever the session's sliding expiry (SR-056).
"""

from __future__ import annotations

import secrets
from datetime import UTC, datetime
from typing import Any, TypedDict

from django.contrib.sessions.backends.base import SessionBase
from django.utils import timezone

from incident_reporting.photos import services as photo_services
from incident_reporting.photos import storage as photo_storage
from incident_reporting.reports.domain.rules import (
    DESCRIPTION_MIN,
    DRAFT_MAX_AGE,
)

DRAFT_KEY = "draft"
LAST_REFERENCE_KEY = "last_reference"
VERSION = 1
SUBMISSION_TOKEN_BYTES = 32
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


class DraftPhoto(TypedDict):
    token: str
    name: str
    width: int
    height: int
    bytes: int


class DraftData(TypedDict):
    v: int
    created_at: str
    check_passed: bool
    category: str | None
    lat: str | None
    lng: str | None
    location_source: str | None
    location_text: str | None
    description: str | None
    noticed_on: str | None
    email: str | None
    photos: list[DraftPhoto]
    submission_token: str


def _stamp(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime(TIME_FORMAT)


def created_at(draft: DraftData) -> datetime:
    return datetime.strptime(draft["created_at"], TIME_FORMAT).replace(tzinfo=UTC)


def age_seconds(draft: DraftData, *, now: datetime | None = None) -> float:
    return ((now or timezone.now()) - created_at(draft)).total_seconds()


def _is_usable(value: Any, now: datetime) -> bool:
    if not isinstance(value, dict) or value.get("v") != VERSION:
        return False
    try:
        started = datetime.strptime(str(value["created_at"]), TIME_FORMAT).replace(tzinfo=UTC)
    except (KeyError, ValueError):
        return False
    return now - started <= DRAFT_MAX_AGE


def load(session: SessionBase, *, now: datetime | None = None) -> DraftData | None:
    """The current draft, or ``None``. An expired or unreadable draft is deleted first."""
    now = now or timezone.now()
    value = session.get(DRAFT_KEY)
    if value is None:
        return None
    if not _is_usable(value, now):
        discard(session)
        return None
    draft: DraftData = value
    return draft


def create(session: SessionBase, *, now: datetime | None = None) -> DraftData:
    """Start an empty draft (emergency check not yet passed); forget the last reference."""
    discard(session)
    draft: DraftData = {
        "v": VERSION,
        "created_at": _stamp(now or timezone.now()),
        "check_passed": False,
        "category": None,
        "lat": None,
        "lng": None,
        "location_source": None,
        "location_text": None,
        "description": None,
        "noticed_on": None,
        "email": None,
        "photos": [],
        "submission_token": secrets.token_urlsafe(SUBMISSION_TOKEN_BYTES),
    }
    session.pop(LAST_REFERENCE_KEY, None)
    save(session, draft)
    return draft


def save(session: SessionBase, draft: DraftData) -> None:
    session[DRAFT_KEY] = draft
    session.modified = True


def discard(session: SessionBase, *, remove_files: bool = True) -> None:
    """Delete the draft and, unless the photos were moved to a report, its staged files."""
    value = session.pop(DRAFT_KEY, None)
    if remove_files and isinstance(value, dict):
        for photo in value.get("photos", []):
            token = photo.get("token") if isinstance(photo, dict) else None
            if isinstance(token, str):
                photo_services.discard_staged(token)
    session.modified = True


def owned_token(session: SessionBase, token: str) -> str | None:
    """``token`` when it is 32 lower-case hex characters **and** in this draft's photos (SR-096)."""
    if not photo_storage.is_valid_token(token):
        return None
    draft = session.get(DRAFT_KEY)
    if not isinstance(draft, dict):
        return None
    tokens = {item.get("token") for item in draft.get("photos", []) if isinstance(item, dict)}
    return token if token in tokens else None


def has_point(draft: DraftData) -> bool:
    return draft["lat"] is not None and draft["lng"] is not None


def has_content(draft: DraftData) -> bool:
    """True when the person entered something that a cancel would throw away."""
    return bool(
        draft["category"]
        or has_point(draft)
        or draft["location_text"]
        or draft["description"]
        or draft["noticed_on"]
        or draft["email"]
        or draft["photos"]
    )


def first_incomplete(draft: DraftData) -> str | None:
    """The URL name of the first step that still needs input (``None`` when all are complete)."""
    if not draft["check_passed"]:
        return "wizard:check"
    if not draft["category"] or not (has_point(draft) or draft["location_text"]):
        return "wizard:where"
    if len((draft["description"] or "").strip()) < DESCRIPTION_MIN:
        return "wizard:details"
    return None
