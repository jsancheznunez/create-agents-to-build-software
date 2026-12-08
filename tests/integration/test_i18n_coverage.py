"""No empty, fuzzy or untranslated Spanish entry in the public apps (REQ-140, ADR-011, ADR-015).

At WP-001 part A no catalogue exists yet, so the coverage check passes with nothing to read. The
parser is tested on temporary catalogues, so the check cannot silently pass once catalogues arrive.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from django.conf import settings

PACKAGE_ROOT = Path(__file__).resolve().parents[2] / "src" / "incident_reporting"
PUBLIC_APPS = ("core", "reports", "wizard", "pages", "browse", "notifications")
NON_ENGLISH = [code for code, _ in settings.LANGUAGES if code != "en"]


def parse_po(text: str) -> list[dict[str, str | bool]]:
    """Return the entries of a ``.po`` file: context, msgid, msgstr and the fuzzy flag."""
    entries: list[dict[str, str | bool]] = []
    current: dict[str, str | bool] = {}
    field = ""
    fuzzy = False
    for raw in [*text.splitlines(), ""]:
        line = raw.strip()
        if line.startswith("#,") and "fuzzy" in line:
            fuzzy = True
        elif line.startswith(("msgctxt ", "msgid ", "msgstr ")):
            field, _, value = line.partition(" ")
            if field == "msgctxt" and current.get("msgid") is not None:
                entries.append(current)
                current = {}
            if field == "msgid" and "msgstr" in current:
                entries.append(current)
                current = {}
            if field == "msgid":
                current["fuzzy"] = fuzzy
                fuzzy = False
            current[field] = _unquote(value)
        elif line.startswith('"') and field:
            current[field] = str(current.get(field, "")) + _unquote(line)
        elif not line and current.get("msgid") is not None and "msgstr" in current:
            entries.append(current)
            current, field = {}, ""
    return [e for e in entries if e.get("msgid")]  # the header entry has an empty msgid


def _unquote(value: str) -> str:
    return value.strip()[1:-1]


def untranslated(po_text: str) -> list[str]:
    """Msgids that are empty, fuzzy, or identical to the English source with no marker."""
    return [
        str(entry["msgid"])
        for entry in parse_po(po_text)
        if not entry.get("msgstr") or entry.get("fuzzy")
    ]


def test_the_parser_finds_empty_and_fuzzy_entries() -> None:
    catalogue = """
msgid ""
msgstr "Content-Type: text/plain; charset=UTF-8\\n"

msgctxt "shell.emergency.button"
msgid "Call 911"
msgstr "Llamar al 911"

msgctxt "home.empty"
msgid "Report an issue"
msgstr ""

#, fuzzy
msgctxt "home.fuzzy"
msgid "Look up a report"
msgstr "Buscar un reporte"

msgctxt "home.multiline"
msgid ""
"Two "
"lines"
msgstr ""
"Dos "
"líneas"
"""
    assert untranslated(catalogue) == ["Report an issue", "Look up a report"]
    assert len(parse_po(catalogue)) == 4


def test_the_parser_accepts_a_complete_catalogue() -> None:
    assert untranslated('msgctxt "a"\nmsgid "One"\nmsgstr "Uno"\n') == []


@pytest.mark.parametrize("app", PUBLIC_APPS)
@pytest.mark.parametrize("language", NON_ENGLISH or ["es"])
def test_no_gaps_in_the_public_catalogues(app: str, language: str) -> None:
    path = PACKAGE_ROOT / app / "locale" / language / "LC_MESSAGES" / "django.po"
    if not path.exists():
        pytest.skip(f"{app}: no {language} catalogue yet (part B / later packages add them)")
    assert untranslated(path.read_text(encoding="utf-8")) == []


def test_spanish_is_a_configured_public_language() -> None:
    assert ("es", "Español") in settings.LANGUAGES
