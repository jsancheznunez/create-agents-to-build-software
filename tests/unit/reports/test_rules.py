"""The business-rule constants match the contract and the database limits (contract 9.2)."""

from __future__ import annotations

from datetime import timedelta

from incident_reporting.reports.domain import rules


def test_the_limits_are_the_contract_values() -> None:
    assert (rules.DESCRIPTION_MIN, rules.DESCRIPTION_MAX) == (10, 2000)
    assert (rules.LOCATION_TEXT_MIN, rules.LOCATION_TEXT_MAX) == (5, 300)
    assert (rules.PUBLIC_NOTE_MAX, rules.INTERNAL_NOTE_MAX, rules.EMAIL_MAX) == (500, 2000, 254)
    assert (rules.PHOTOS_MAX, rules.PHOTO_MAX_BYTES) == (3, 10 * 1024 * 1024)
    assert (rules.EXCERPT_CHARS, rules.LIST_PAGE_SIZE, rules.STAFF_PAGE_SIZE) == (140, 20, 25)
    assert timedelta(hours=24) == rules.DRAFT_MAX_AGE


def test_the_redaction_placeholder_satisfies_both_minimums() -> None:
    assert len(rules.REDACTED_PLACEHOLDER) == 24
    assert rules.REDACTED_PLACEHOLDER == "[removed by a moderator]"
    assert len(rules.REDACTED_PLACEHOLDER) >= rules.DESCRIPTION_MIN
    assert len(rules.REDACTED_PLACEHOLDER) >= rules.LOCATION_TEXT_MIN
