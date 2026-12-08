"""Reference and public-id generation and normalisation (REQ-116, ADR-006, STORY-012 AC5)."""

from __future__ import annotations

import itertools
import secrets

import pytest

from incident_reporting.reports.domain import references
from incident_reporting.reports.domain.references import (
    ALPHABET,
    format_reference,
    new_public_id,
    new_reference,
    normalise_reference,
)


def test_the_alphabet_has_32_symbols_without_look_alikes() -> None:
    assert len(ALPHABET) == len(set(ALPHABET)) == 32
    assert not set("01IOl") & set(ALPHABET)


def test_a_reference_has_12_symbols_and_a_public_id_has_10() -> None:
    assert len(new_reference()) == 12
    assert len(new_public_id()) == 10
    assert set(new_reference() + new_public_id()) <= set(ALPHABET)


def test_references_are_not_sequential_or_repeated() -> None:
    sample = [new_reference() for _ in range(500)]
    assert len(set(sample)) == 500
    assert sample != sorted(sample)
    assert sample != sorted(sample, reverse=True)
    # neighbours share no long prefix, which a counter or timestamp scheme would produce
    assert all(a[:5] != b[:5] for a, b in itertools.pairwise(sample))
    # every position uses many symbols
    for position in range(12):
        assert len({ref[position] for ref in sample}) > 20


def test_references_come_from_the_secrets_module(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    def spy(sequence: str) -> str:
        calls.append(sequence)
        return sequence[0]

    monkeypatch.setattr(secrets, "choice", spy)
    assert references.new_reference() == "2" * 12
    assert references.new_public_id() == "2" * 10
    assert len(calls) == 22


@pytest.mark.parametrize(
    "raw",
    [
        "ABCD-EFGH-JKLM",
        "abcd-efgh-jklm",
        "abcdefghjklm",
        "  ABCD EFGH JKLM  ",
        "ABCD - EFGH - JKLM",
        "abcd\tefgh\njklm",
    ],
)
def test_normalise_accepts_case_spaces_and_dashes(raw: str) -> None:
    assert normalise_reference(raw) == "ABCDEFGHJKLM"


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "ABCD-EFGH-JKL",  # 11 symbols
        "ABCD-EFGH-JKLMN",  # 13 symbols
        "ABCD-EFGH-JKL0",  # zero is not in the alphabet
        "ABCD-EFGH-JKLO",  # nor the letter O
        "ABCD-EFGH-JKL1",
        "ABCD-EFGH-JKL!",
        "ABCD_EFGH_JKLM",
    ],
)
def test_normalise_refuses_anything_else(raw: str) -> None:
    assert normalise_reference(raw) is None


def test_format_groups_by_four() -> None:
    assert format_reference("ABCDEFGHJKLM") == "ABCD-EFGH-JKLM"
    reference = new_reference()
    assert normalise_reference(format_reference(reference)) == reference
