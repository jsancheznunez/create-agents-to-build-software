"""``python -m incident_reporting <command>`` runs a Django management command."""

import os
import sys


def main(argv: list[str] | None = None) -> int:
    """Run a management command and return the exit code."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "incident_reporting.config.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(["incident_reporting", *(sys.argv[1:] if argv is None else argv)])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
