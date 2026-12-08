"""The transition table, labels and disclaimer rule (STORY-024 AC6, STORY-016 AC3/AC7, ADR-012)."""

from __future__ import annotations

import itertools

import pytest
from django.utils import translation

from incident_reporting.reports.domain.enums import (
    PUBLISHED,
    ClosureReason,
    RejectionReason,
    ReportStatus,
)
from incident_reporting.reports.domain.lifecycle import (
    ALLOWED_TRANSITIONS,
    allowed_next,
    check_transition,
    open311_status,
    public_label,
    rejection_label,
    shows_disclaimer,
)
from incident_reporting.reports.errors import TransitionNotAllowed

S = ReportStatus
EXPECTED = {
    (S.SUBMITTED, S.APPROVED),
    (S.SUBMITTED, S.REJECTED),
    (S.APPROVED, S.IN_PROGRESS),
    (S.APPROVED, S.RESOLVED),
    (S.APPROVED, S.CLOSED),
    (S.IN_PROGRESS, S.RESOLVED),
    (S.IN_PROGRESS, S.CLOSED),
    (S.RESOLVED, S.IN_PROGRESS),
    (S.CLOSED, S.IN_PROGRESS),
    (S.REJECTED, S.APPROVED),
}


@pytest.mark.parametrize(("source", "target"), sorted(EXPECTED))
def test_every_allowed_transition_passes(source: S, target: S) -> None:
    check_transition(source, target)


@pytest.mark.parametrize(
    ("source", "target"),
    [pair for pair in itertools.product(S, S) if pair not in EXPECTED],
)
def test_every_other_pair_is_refused(source: S, target: S) -> None:
    with pytest.raises(TransitionNotAllowed):
        check_transition(source, target)


def test_the_table_is_exactly_the_contract_table() -> None:
    pairs = {(src, dst) for src, targets in ALLOWED_TRANSITIONS.items() for dst in targets}
    assert pairs == EXPECTED
    assert set(ALLOWED_TRANSITIONS) == set(S)


def test_the_table_cannot_be_changed_at_run_time() -> None:
    with pytest.raises(TypeError):
        ALLOWED_TRANSITIONS[S.SUBMITTED] = frozenset()  # type: ignore[index]


@pytest.mark.parametrize(
    ("status", "targets"),
    [
        (S.APPROVED, [S.IN_PROGRESS, S.RESOLVED, S.CLOSED]),
        (S.IN_PROGRESS, [S.RESOLVED, S.CLOSED]),
        (S.SUBMITTED, []),  # approve and reject have their own endpoints
        (S.REJECTED, []),
        (S.RESOLVED, []),  # reopen has its own endpoint
        (S.CLOSED, []),
    ],
)
def test_allowed_next_lists_only_the_generic_status_targets(status: S, targets: list[S]) -> None:
    assert allowed_next(status) == targets


EN_LABELS = {
    S.SUBMITTED: "Awaiting review",
    S.APPROVED: "Open",
    S.REJECTED: "Not published",
    S.IN_PROGRESS: "Being followed up",
    S.RESOLVED: "Resolved",
}
ES_LABELS = {
    S.SUBMITTED: "En espera de revisión",
    S.APPROVED: "Abierto",
    S.REJECTED: "No publicado",
    S.IN_PROGRESS: "En seguimiento",
    S.RESOLVED: "Resuelto",
}
EN_CLOSURE = {
    ClosureReason.DUPLICATE: "Closed: duplicate",
    ClosureReason.USE_OFFICIAL_CHANNEL: "Closed: please use the official County channel (311)",
    ClosureReason.NOT_VERIFIED: "Closed: could not be verified",
    ClosureReason.NO_LONGER_RELEVANT: "Closed: no longer relevant",
}
ES_CLOSURE = {
    ClosureReason.DUPLICATE: "Cerrado: duplicado",
    ClosureReason.USE_OFFICIAL_CHANNEL: "Cerrado: use el canal oficial del Condado (311)",
    ClosureReason.NOT_VERIFIED: "Cerrado: no se pudo verificar",
    ClosureReason.NO_LONGER_RELEVANT: "Cerrado: ya no es relevante",
}


def test_english_public_labels() -> None:
    with translation.override("en"):
        assert {s: public_label(s) for s in EN_LABELS} == EN_LABELS
        assert {r: public_label(S.CLOSED, r) for r in ClosureReason} == EN_CLOSURE


def test_spanish_public_labels() -> None:
    with translation.override("es"):
        assert {s: public_label(s) for s in ES_LABELS} == ES_LABELS
        assert {r: public_label(S.CLOSED, r) for r in ClosureReason} == ES_CLOSURE


def test_the_official_channel_closure_wording_is_exact() -> None:
    with translation.override("en"):
        label = public_label(S.CLOSED, ClosureReason.USE_OFFICIAL_CHANNEL)
    assert label == "Closed: please use the official County channel (311)"


def test_a_closed_report_without_a_reason_still_has_a_label() -> None:
    with translation.override("en"):
        assert public_label(S.CLOSED, None) == "Closed"


@pytest.mark.parametrize("language", ["en", "es"])
def test_no_status_text_says_referred_forwarded_or_sent(language: str) -> None:
    banned = ("referred", "forwarded", "sent", "derivad", "remitid", "reenviad", "enviad")
    with translation.override(language):
        texts = [public_label(s) for s in S]
        texts += [public_label(S.CLOSED, r) for r in ClosureReason]
        texts += [rejection_label(r) for r in RejectionReason]
    for text in texts:
        assert not any(word in text.lower() for word in banned), text


def test_rejection_labels() -> None:
    with translation.override("en"):
        assert rejection_label(RejectionReason.EMERGENCY) == "Emergency (call 911)"
        assert rejection_label(RejectionReason.OUT_OF_AREA) == "Outside the service area"
        assert len({rejection_label(r) for r in RejectionReason}) == 7
    with translation.override("es"):
        assert rejection_label(RejectionReason.SPAM) == "Spam o publicidad"
        assert rejection_label(RejectionReason.EMERGENCY) == "Emergencia (llame al 911)"


def test_the_disclaimer_shows_for_open_and_being_followed_up_only() -> None:
    assert {s for s in S if shows_disclaimer(s)} == {S.APPROVED, S.IN_PROGRESS}


def test_the_published_set_and_the_open311_mapping() -> None:
    assert {S.APPROVED, S.IN_PROGRESS, S.RESOLVED, S.CLOSED} == PUBLISHED
    assert open311_status(S.APPROVED) == open311_status(S.IN_PROGRESS) == "open"
    assert open311_status(S.RESOLVED) == open311_status(S.CLOSED) == "closed"
    assert open311_status(S.SUBMITTED) is None
    assert open311_status(S.REJECTED) is None
