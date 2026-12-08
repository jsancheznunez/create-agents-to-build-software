"""Compile every ``locale/*/LC_MESSAGES/django.po`` to ``django.mo`` without GNU gettext."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand

from incident_reporting.core.catalogue import compile_file

PACKAGE_ROOT = Path(__file__).resolve().parents[3]


class Command(BaseCommand):
    help = "Compile the .po catalogues to .mo (stdlib, no gettext needed)."

    def handle(self, *args: Any, **options: Any) -> None:
        for po_path in sorted(PACKAGE_ROOT.glob("*/locale/*/LC_MESSAGES/django.po")):
            self.stdout.write(f"compiled {compile_file(po_path).relative_to(PACKAGE_ROOT)}")
