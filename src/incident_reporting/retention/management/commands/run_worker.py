"""``run_worker``: the housekeeping loop (contract 13, ADR-013).

Runs one cycle at start-up and then one every ``HOUSEKEEPING_INTERVAL_SECONDS``. The heartbeat file
``/tmp/worker.heartbeat`` is touched after each cycle and every 60 seconds while sleeping, so the
compose healthcheck can tell a live worker from a stuck one. SIGTERM and SIGINT are honoured between
tasks. ``--once`` runs a single cycle and exits.
"""

from __future__ import annotations

import logging
import signal
import tempfile
import threading
from pathlib import Path
from types import FrameType
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandParser

from incident_reporting.retention.services import housekeeping

logger = logging.getLogger(__name__)

HEARTBEAT_NAME = "worker.heartbeat"
HEARTBEAT_SECONDS = 60


def heartbeat_path() -> Path:
    """``/tmp/worker.heartbeat`` (the system temporary directory)."""
    return Path(tempfile.gettempdir()) / HEARTBEAT_NAME


def sleep_with_heartbeat(stop: threading.Event, seconds: float, path: Path) -> None:
    """Wait ``seconds`` (or until ``stop``), touching the heartbeat every 60 seconds."""
    remaining = seconds
    while remaining > 0 and not stop.is_set():
        step = min(HEARTBEAT_SECONDS, remaining)
        if stop.wait(step):
            return
        remaining -= step
        path.touch()


class Command(BaseCommand):
    help = "Run the housekeeping loop (retention, expiries, WAL checkpoint)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--once", action="store_true", help="Run one cycle and exit")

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
                try:
                    housekeeping(should_stop=stop.is_set)
                except Exception:  # a failed cycle must not kill the worker
                    logger.exception("housekeeping_failed", extra={"event": "housekeeping_failed"})
                path.touch()
                if options["once"] or stop.is_set():
                    return
                sleep_with_heartbeat(stop, settings.HOUSEKEEPING_INTERVAL_SECONDS, path)
                if stop.is_set():
                    return
        finally:
            for number, handler in previous.items():
                signal.signal(number, handler if handler is not None else signal.SIG_DFL)
