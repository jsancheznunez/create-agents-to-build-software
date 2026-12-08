"""List empty or fuzzy entries in every non-English catalogue (contract section 7)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser

from incident_reporting.core.catalogue import parse_po

PACKAGE_ROOT = Path(__file__).resolve().parents[3]


def untranslated(po_text: str) -> list[str]:
    """Msgids that have no translation or are marked fuzzy."""
    return [
        entry.msgid
        for entry in parse_po(po_text)
        if entry.msgid and (not entry.msgstr or entry.fuzzy)
    ]


class Command(BaseCommand):
    help = "List untranslated entries per non-English language."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--strict", action="store_true", help="Exit 1 when any gap exists.")

    def handle(self, *args: Any, **options: Any) -> None:
        gaps = 0
        for code, _ in settings.LANGUAGES:
            if code == "en":
                continue
            for po_path in sorted(PACKAGE_ROOT.glob(f"*/locale/{code}/LC_MESSAGES/django.po")):
                missing = untranslated(po_path.read_text(encoding="utf-8"))
                gaps += len(missing)
                for msgid in missing:
                    self.stdout.write(f"{code} {po_path.parents[3].name}: {msgid}")
        self.stdout.write(f"{gaps} untranslated entries")
        if options["strict"] and gaps:
            raise CommandError(f"{gaps} untranslated entries")
