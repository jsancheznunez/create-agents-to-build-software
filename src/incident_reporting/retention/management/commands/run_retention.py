"""``run_retention``: run the retention job once (contract 13, ADR-013).

Prints a one-line JSON summary. The run is recorded with trigger ``AUTO``, like the worker's.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser

from incident_reporting.retention.models import RetentionTrigger
from incident_reporting.retention.services import run_retention


def parse_now(raw: str | None) -> datetime | None:
    """An ISO 8601 time (UTC when it has no offset), or ``None`` for the current time."""
    if raw is None:
        return None
    try:
        moment = datetime.fromisoformat(raw)
    except ValueError as error:
        raise CommandError(f"--now must be an ISO 8601 time, got {raw!r}") from error
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


class Command(BaseCommand):
    help = "Run the retention job once and print a JSON summary."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--now", default=None, help="ISO 8601 time to use as the current time")

    def handle(self, *args: Any, **options: Any) -> None:
        result = run_retention(now=parse_now(options["now"]), trigger=RetentionTrigger.AUTO)
        summary = {
            "runId": result.run_id,
            "anonymised": result.anonymised,
            "deleted": result.deleted,
            "skipped": result.skipped,
        }
        self.stdout.write(json.dumps(summary))
