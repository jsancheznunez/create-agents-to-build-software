"""``seed_demo``: fill the app with the fictional demo dataset (WP-015, STORY-035)."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser

from incident_reporting.demo.seeder import SeedError, seed


class Command(BaseCommand):
    help = "Seed fictional demo reports and demo staff accounts. Needs DEMO_MODE=true."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--if-empty", action="store_true", help="do nothing if reports exist")
        parser.add_argument("--perf", type=int, default=0, help="add N more published reports")
        parser.add_argument(
            "--include-expired",
            action="store_true",
            help="also add reports older than the retention cutoff",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        if not settings.DEMO_MODE:
            raise CommandError("seed_demo refuses to run unless DEMO_MODE=true.")
        if options["perf"] < 0:
            raise CommandError("--perf must be 0 or more.")
        try:
            result = seed(
                if_empty=options["if_empty"],
                perf=options["perf"],
                include_expired=options["include_expired"],
                say=self.stdout.write,
            )
        except SeedError as error:
            raise CommandError(str(error)) from error
        self.stdout.write(
            f"seed_demo: {result.created} reports created, {result.existing} already present, "
            f"{result.accounts_created} accounts created. "
            "Run `show_demo_credentials` to see the sign-in details."
        )
