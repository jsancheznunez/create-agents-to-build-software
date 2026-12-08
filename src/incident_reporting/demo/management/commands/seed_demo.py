"""``seed_demo``. STUB from WP-001: prints "not built yet" and exits 0. WP-015 builds it."""

from __future__ import annotations

from typing import Any

from django.core.management.base import BaseCommand, CommandParser


class Command(BaseCommand):
    help = "Seed the demo dataset (not built yet)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--if-empty", action="store_true")
        parser.add_argument("--perf", type=int, default=0)
        parser.add_argument("--include-expired", action="store_true")

    def handle(self, *args: Any, **options: Any) -> None:
        self.stdout.write("seed_demo: not built yet")
