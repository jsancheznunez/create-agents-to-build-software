"""The report lifecycle: one transition table, public labels, the disclaimer rule (ADR-012).

``ALLOWED_TRANSITIONS`` is the single source of truth for every service, view and test.
Labels never contain "referred", "forwarded" or "sent" (STORY-016 AC7, BR-05).
"""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Literal

from django.utils.functional import Promise
from django.utils.translation import pgettext_lazy

from incident_reporting.reports.domain.enums import (
    ClosureReason,
    RejectionReason,
    ReportStatus,
)
from incident_reporting.reports.errors import TransitionNotAllowed

S = ReportStatus

# Contract 8.3. Approve and reject, the generic status change, reopen (SHOULD) and reverse
# rejection (SHOULD) all appear here; only the generic targets are offered by ``allowed_next``.
ALLOWED_TRANSITIONS: Mapping[ReportStatus, frozenset[ReportStatus]] = MappingProxyType(
    {
        S.SUBMITTED: frozenset({S.APPROVED, S.REJECTED}),
        S.APPROVED: frozenset({S.IN_PROGRESS, S.RESOLVED, S.CLOSED}),
        S.IN_PROGRESS: frozenset({S.RESOLVED, S.CLOSED}),
        S.RESOLVED: frozenset({S.IN_PROGRESS}),
        S.CLOSED: frozenset({S.IN_PROGRESS}),
        S.REJECTED: frozenset({S.APPROVED}),
    }
)

# The targets of the generic ``/status`` endpoint (WP-013); the other pairs have their own endpoint.
_GENERIC_SOURCES = frozenset({S.APPROVED, S.IN_PROGRESS})
_DISCLAIMER_STATUSES = frozenset({S.APPROVED, S.IN_PROGRESS})

_STATUS_LABELS: dict[str, Promise] = {
    S.SUBMITTED: pgettext_lazy("status.submitted", "Awaiting review"),
    S.APPROVED: pgettext_lazy("status.approved", "Open"),
    S.REJECTED: pgettext_lazy("status.rejected", "Not published"),
    S.IN_PROGRESS: pgettext_lazy("status.in_progress", "Being followed up"),
    S.RESOLVED: pgettext_lazy("status.resolved", "Resolved"),
    S.CLOSED: pgettext_lazy("status.closed", "Closed"),
}

_CLOSURE_LABELS: dict[str, Promise] = {
    ClosureReason.DUPLICATE: pgettext_lazy("closure.duplicate", "Closed: duplicate"),
    ClosureReason.USE_OFFICIAL_CHANNEL: pgettext_lazy(
        "closure.use_official_channel",
        "Closed: please use the official County channel (311)",
    ),
    ClosureReason.NOT_VERIFIED: pgettext_lazy(
        "closure.not_verified", "Closed: could not be verified"
    ),
    ClosureReason.NO_LONGER_RELEVANT: pgettext_lazy(
        "closure.no_longer_relevant", "Closed: no longer relevant"
    ),
}

_REJECTION_LABELS: dict[str, Promise] = {
    RejectionReason.SPAM: pgettext_lazy("reject.spam", "Spam or advertising"),
    RejectionReason.EMERGENCY: pgettext_lazy("reject.emergency", "Emergency (call 911)"),
    RejectionReason.OUT_OF_AREA: pgettext_lazy("reject.out_of_area", "Outside the service area"),
    RejectionReason.OFFENSIVE: pgettext_lazy("reject.offensive", "Offensive or abusive"),
    RejectionReason.PRIVATE_MATTER: pgettext_lazy(
        "reject.private_matter",
        "Personal or private matter, not a public-space issue",
    ),
    RejectionReason.DUPLICATE: pgettext_lazy("reject.duplicate", "Duplicate of another report"),
    RejectionReason.UNREMOVABLE_PERSONAL_DATA: pgettext_lazy(
        "reject.unremovable_personal_data",
        "Cannot be published because it contains personal details that cannot be removed",
    ),
}


def check_transition(from_status: ReportStatus, to_status: ReportStatus) -> None:
    """Raise ``TransitionNotAllowed`` unless the pair is in ``ALLOWED_TRANSITIONS``."""
    if to_status not in ALLOWED_TRANSITIONS.get(from_status, frozenset()):
        raise TransitionNotAllowed(f"{from_status} -> {to_status}")


def allowed_next(status: ReportStatus) -> list[ReportStatus]:
    """The targets the generic status form may offer (in table order of the enum)."""
    if status not in _GENERIC_SOURCES:
        return []
    return [target for target in ReportStatus if target in ALLOWED_TRANSITIONS[status]]


def public_label(status: str, closure_reason: str | None = None) -> str:
    """The public label in the active language. A CLOSED report shows its closure reason."""
    if status == S.CLOSED and closure_reason in _CLOSURE_LABELS:
        return str(_CLOSURE_LABELS[str(closure_reason)])
    return str(_STATUS_LABELS[ReportStatus(status)])


def rejection_label(reason: str | None) -> str:
    """The public label of a rejection reason in the active language (generic when unknown)."""
    if reason in _REJECTION_LABELS:
        return str(_REJECTION_LABELS[str(reason)])
    return str(_STATUS_LABELS[S.REJECTED])


def shows_disclaimer(status: ReportStatus) -> bool:
    """True for the labels "Open" and "Being followed up" (REQ-028)."""
    return status in _DISCLAIMER_STATUSES


def open311_status(status: ReportStatus) -> Literal["open", "closed"] | None:
    """The Open311 mapping (data-model 4.4). ``None`` for statuses outside the public feed."""
    if status in (S.APPROVED, S.IN_PROGRESS):
        return "open"
    if status in (S.RESOLVED, S.CLOSED):
        return "closed"
    return None
