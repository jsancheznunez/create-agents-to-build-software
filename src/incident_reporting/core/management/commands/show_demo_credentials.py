"""Print the generated demo logins to the caller's stdout (contract section 13, SR-022).

Run through ``docker compose exec`` so the passwords never reach the container log.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from incident_reporting.bootstrap import CREDENTIALS_FILE_NAME, read_demo_credentials


class Command(BaseCommand):
    help = "Print the demo staff logins generated for this install."

    def handle(self, *args: Any, **options: Any) -> None:
        if not settings.DEMO_MODE:
            raise CommandError("DEMO_MODE is false, so there are no demo logins.")
        credentials = read_demo_credentials(Path(settings.DATA_DIR))
        if not credentials:
            raise CommandError(
                f"{CREDENTIALS_FILE_NAME} was not found in DATA_DIR. "
                "Start the web service once so that bootstrap can create it."
            )
        self.stdout.write("Demo staff logins (sign in at /staff/sign-in):")
        for item in credentials:
            self.stdout.write(f"  {item.role:<10} {item.email:<28} {item.password}")
