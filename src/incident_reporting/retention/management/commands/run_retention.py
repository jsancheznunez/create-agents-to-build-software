"""``run_retention``. STUB from WP-001: prints "not built yet" and exits 0. WP-014 builds it."""

from __future__ import annotations

from typing import Any

from django.core.management.base import BaseCommand, CommandParser


class Command(BaseCommand):
    help = "Run the retention job once (not built yet)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--now", default=None, help="ISO 8601 time to use as the current time")

    def handle(self, *args: Any, **options: Any) -> None:
        self.stdout.write("run_retention: not built yet")
