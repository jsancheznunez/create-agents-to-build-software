"""``check_translations`` and the catalogue helpers (contract section 7)."""

from __future__ import annotations

import io

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from incident_reporting.core.catalogue import parse_po, write_mo
from incident_reporting.core.management.commands.check_translations import untranslated

GAPPY = 'msgctxt "a"\nmsgid "One"\nmsgstr ""\n\n#, fuzzy\nmsgctxt "b"\nmsgid "Two"\nmsgstr "Dos"\n'


def test_untranslated_finds_empty_and_fuzzy_entries() -> None:
    assert untranslated(GAPPY) == ["One", "Two"]


def test_the_shipped_spanish_catalogue_has_no_gaps_in_strict_mode() -> None:
    out = io.StringIO()
    call_command("check_translations", "--strict", stdout=out)
    assert "0 untranslated entries" in out.getvalue()


def test_strict_mode_fails_when_a_gap_exists(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "incident_reporting.core.management.commands.check_translations.untranslated",
        lambda text: ["One"],
    )
    with pytest.raises(CommandError):
        call_command("check_translations", "--strict", stdout=io.StringIO())


def test_the_mo_writer_skips_fuzzy_and_empty_entries() -> None:
    assert b"Dos" not in write_mo(parse_po(GAPPY))
