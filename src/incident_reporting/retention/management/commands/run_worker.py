"""``run_worker``. STUB from WP-001: touch the heartbeat file in a loop. WP-014 builds the job.

The worker container's healthcheck reads ``/tmp/worker.heartbeat``, so it works from day one.
"""

from __future__ import annotations

import signal
import tempfile
import threading
from pathlib import Path
from types import FrameType
from typing import Any

from django.core.management.base import BaseCommand, CommandParser

HEARTBEAT_NAME = "worker.heartbeat"
HEARTBEAT_SECONDS = 60


def heartbeat_path() -> Path:
    """``/tmp/worker.heartbeat`` (the system temporary directory)."""
    return Path(tempfile.gettempdir()) / HEARTBEAT_NAME


class Command(BaseCommand):
    help = "Run the housekeeping loop (stub: only keeps the heartbeat file fresh)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--once", action="store_true", help="Touch the heartbeat once and exit")

    def handle(self, *args: Any, **options: Any) -> None:
        stop = threading.Event()

        def request_stop(signum: int, frame: FrameType | None) -> None:
            stop.set()

        previous = {
            number: signal.signal(number, request_stop)
            for number in (signal.SIGTERM, signal.SIGINT)
        }
        path = heartbeat_path()
        try:
            while True:
                path.touch()
                if options["once"] or stop.wait(HEARTBEAT_SECONDS):
                    return
        finally:
            for number, handler in previous.items():
                signal.signal(number, handler if handler is not None else signal.SIG_DFL)
