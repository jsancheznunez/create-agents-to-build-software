"""The privacy harness (SR-112, REQ-121).

``make_private_report()`` creates a published report that is full of private data, plus a SUBMITTED
and a REJECTED report with distinctive descriptions. ``assert_no_private_data()`` fails when any of
those markers appears in a public response. Every public work package calls it on its pages.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from incident_reporting.photos.models import Photo, PhotoDecision
from incident_reporting.reports.domain.enums import ActorType, ReportEventType, ReportStatus
from incident_reporting.reports.domain.references import format_reference
from incident_reporting.reports.models import Report, ReportInternalNote
from incident_reporting.staff.models import StaffUser
from tests.factories import make_event, make_photo, make_report, make_staff

# A distinctive integer id: a plain substring search is then reliable.
PRIVATE_REPORT_ID = 8675309
PRIVATE_EMAIL = "reporter.secret@example.org"
MASKED_EMAIL = "r•••@example.org"
EXACT_LAT = "25.761681"
EXACT_LNG = "-80.191788"
SUBMISSION_TOKEN = "submission-token-marker-Qm4Zt8Lw2Vx9"
INTERNAL_NOTE = "INTERNAL-NOTE-MARKER-kd83js"
SUBMITTED_DESCRIPTION = "SUBMITTED-DESCRIPTION-MARKER-xq91 pending moderator review"
REJECTED_DESCRIPTION = "REJECTED-DESCRIPTION-MARKER-zp47 refused by a moderator"
STAFF_NAME = "Private Staffer Zebediah"
STAFF_EMAIL = "private.staffer@example.org"
CASE_INSENSITIVE = ("reference", "reference_formatted")


@dataclass
class PrivateData:
    """The records and the marker strings that must never leak."""

    published: Report
    submitted: Report
    rejected: Report
    staff: StaffUser
    approved_photo: Photo
    hidden_photo: Photo
    markers: dict[str, str] = field(default_factory=dict)

    def marker_names_of(self, report: Report) -> list[str]:
        """The marker names that belong to ``report``'s own reference (for the lookup page)."""
        names = {
            self.published.pk: ("reference", "reference_formatted"),
            self.submitted.pk: ("submitted_reference", "submitted_reference_formatted"),
            self.rejected.pk: ("rejected_reference", "rejected_reference_formatted"),
        }
        return list(names[report.pk])


def make_private_report() -> PrivateData:
    """Create the private fixture. Call it in a test that has database access."""
    staff = make_staff(name=STAFF_NAME, email=STAFF_EMAIL, role="ADMIN")
    token_hash = hashlib.sha256(SUBMISSION_TOKEN.encode()).hexdigest()
    published = make_report(
        id=PRIVATE_REPORT_ID,
        status=ReportStatus.APPROVED,
        reporter_email=PRIVATE_EMAIL,
        lat=EXACT_LAT,
        lng=EXACT_LNG,
        assignee=staff,
        submission_token_hash=token_hash,
    )
    make_event(published, event_type=ReportEventType.SUBMITTED, actor_type=ActorType.REPORTER)
    make_event(
        published,
        event_type=ReportEventType.STATUS_CHANGED,
        actor_type=ActorType.STAFF,
        actor=staff,
        from_status=ReportStatus.SUBMITTED,
        to_status=ReportStatus.APPROVED,
        public_note="Thank you, we have published this report.",
        details={"assignee_id": staff.pk},
    )
    ReportInternalNote.objects.create(report=published, author=staff, body=INTERNAL_NOTE)
    approved = make_photo(published, 1, decision=PhotoDecision.APPROVED)
    hidden = make_photo(published, 2, decision=PhotoDecision.HIDDEN)
    submitted = make_report(
        status=ReportStatus.SUBMITTED,
        description=SUBMITTED_DESCRIPTION,
        location_text="Hidden St 1",
    )
    rejected = make_report(
        status=ReportStatus.REJECTED, description=REJECTED_DESCRIPTION, location_text="Hidden St 2"
    )
    markers = {
        "reference": published.reference,
        "reference_formatted": format_reference(published.reference),
        "submitted_reference": submitted.reference,
        "submitted_reference_formatted": format_reference(submitted.reference),
        "rejected_reference": rejected.reference,
        "rejected_reference_formatted": format_reference(rejected.reference),
        "staff_name": STAFF_NAME,
        "staff_email": STAFF_EMAIL,
        "reporter_email": PRIVATE_EMAIL,
        "masked_email": MASKED_EMAIL,
        "exact_lat": EXACT_LAT,
        "exact_lng": EXACT_LNG,
        "submission_token": SUBMISSION_TOKEN,
        "submission_token_hash": token_hash,
        "integer_report_id": str(PRIVATE_REPORT_ID),
        "internal_note": INTERNAL_NOTE,
        "hidden_photo_public_id": hidden.public_id,
        "hidden_photo_storage_hex": hidden.storage_key.rsplit("/", 1)[-1].split(".")[0],
        "submitted_description": SUBMITTED_DESCRIPTION,
        "rejected_description": REJECTED_DESCRIPTION,
    }
    return PrivateData(published, submitted, rejected, staff, approved, hidden, markers)


def _as_text(content: Any) -> str:
    if isinstance(content, bytes):
        return content.decode("utf-8", errors="replace")
    if isinstance(content, str):
        return content
    return json.dumps(content, ensure_ascii=False)


def find_private_data(
    content: Any, private: PrivateData, *, allow: Iterable[str] = ()
) -> list[str]:
    """Return the names of the markers found in ``content`` (HTML, JSON text, a dict or bytes)."""
    text = _as_text(content)
    upper = text.upper()
    allowed = set(allow)
    found = []
    for name, value in private.markers.items():
        if name in allowed:
            continue
        haystack, needle = (upper, value.upper()) if name in _reference_names() else (text, value)
        if needle in haystack:
            found.append(name)
    return found


def _reference_names() -> set[str]:
    return {
        "reference",
        "reference_formatted",
        "submitted_reference",
        "submitted_reference_formatted",
        "rejected_reference",
        "rejected_reference_formatted",
    }


def assert_no_private_data(
    content: Any, private: PrivateData, *, allow: Iterable[str] = ()
) -> None:
    """Fail when a private marker appears in ``content``. ``allow`` names markers that may show
    (for example the report's own reference on its own lookup result)."""
    found = find_private_data(content, private, allow=allow)
    assert not found, f"private data leaked into a public response: {found}"
