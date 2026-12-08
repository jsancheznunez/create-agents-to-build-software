"""JSON logging with personal-data scrubbing (REQ-156, SR-120 to SR-123).

The formatter and ``PiiScrubFilter`` are attached to the **handler**, so every record that reaches
it is scrubbed, whichever logger produced it (root, ``django.*``, ``gunicorn.error``, warnings).
"""

from __future__ import annotations

import contextvars
import ipaddress
import json
import logging
import re
from datetime import UTC, datetime
from typing import Any

REQUEST_ID: contextvars.ContextVar[str | None] = contextvars.ContextVar("request_id", default=None)

DROPPED_KEYS = frozenset(
    {
        "email",
        "reporter_email",
        "description",
        "lat",
        "lng",
        "location_text",
        "note",
        "body",
        "public_note",
        "internal_note",
        "reason",
        "reference",
        "duplicate_reference",
        "password",
        "current_password",
        "new_password",
        "new_password_confirm",
        "password_confirm",
        "token",
        "submission_token",
        "website",
        "name",
        "csrfmiddlewaretoken",
        "sid",
        "cookie",
        "authorization",
        "next",
        "remote_addr",
        "ip",
    }
)

_EMAIL_RE = re.compile(r"[\w.+'-]+@[\w-]+(?:\.[\w-]+)+")
_REFERENCE_RE = re.compile(
    r"(?<![A-Za-z0-9])[2-9A-HJ-NP-Z]{4}-?[2-9A-HJ-NP-Z]{4}-?[2-9A-HJ-NP-Z]{4}(?![A-Za-z0-9])"
)
_COORDINATE_RE = re.compile(r"-?\d{1,3}\.\d{4,}")
_IPV4_RE = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")
_IPV6_CANDIDATE_RE = re.compile(r"(?<![\w:.])[0-9A-Fa-f:]{3,45}(?![\w:])")
_STANDARD_ATTRIBUTES = frozenset(logging.LogRecord("", 0, "", 0, "", None, None).__dict__) | {
    "message",
    "asctime",
    "taskName",
}
_UNRESOLVED_ROUTE = "unresolved"
_MAX_DEPTH = 4


def _mask_ipv6(match: re.Match[str]) -> str:
    candidate = match.group(0)
    if candidate.count(":") < 2:
        return candidate
    try:
        ipaddress.IPv6Address(candidate)
    except ValueError:
        return candidate
    return "[ip]"


def mask_text(text: str) -> str:
    """Mask emails, references, coordinates and IP addresses anywhere in ``text``."""
    text = _EMAIL_RE.sub("[email]", text)
    text = _REFERENCE_RE.sub("[reference]", text)
    text = _COORDINATE_RE.sub("[coordinates]", text)
    text = _IPV4_RE.sub("[ip]", text)
    return _IPV6_CANDIDATE_RE.sub(_mask_ipv6, text)


def _scrub_value(value: object, depth: int = 0) -> object:
    if isinstance(value, str):
        return mask_text(value)
    if depth >= _MAX_DEPTH:
        return "[truncated]"
    if isinstance(value, dict):
        return {
            str(k): _scrub_value(v, depth + 1)
            for k, v in value.items()
            if str(k).lower() not in DROPPED_KEYS
        }
    if isinstance(value, list | tuple | set | frozenset):
        return [_scrub_value(v, depth + 1) for v in value]
    if value is None or isinstance(value, bool | int | float):
        return value
    return mask_text(str(value))


def _route_name(request: object) -> str:
    match = getattr(request, "resolver_match", None)
    name = getattr(match, "view_name", None)
    return name if isinstance(name, str) and name else _UNRESOLVED_ROUTE


def _replace_request_paths(message: str, request: object, route: str) -> str:
    """Swap the raw path (and query string) for the URL name: paths can carry secrets."""
    needles: list[str] = []
    get_full_path = getattr(request, "get_full_path", None)
    if callable(get_full_path):
        needles.append(str(get_full_path()))
    path = getattr(request, "path", None)
    if isinstance(path, str):
        needles.append(path)
    for needle in sorted(set(needles), key=len, reverse=True):
        if len(needle) > 1:
            message = message.replace(needle, route)
    return message


def _exception_summary(exc: BaseException) -> dict[str, object]:
    traceback = exc.__traceback__
    module, line = "unknown", 0
    while traceback is not None:
        module = str(traceback.tb_frame.f_globals.get("__name__", "unknown"))
        line = traceback.tb_lineno
        traceback = traceback.tb_next
    kind = type(exc)
    return {
        "type": f"{kind.__module__}.{kind.__qualname__}",
        "module": module,
        "line": line,
        "message": mask_text(str(exc)),
    }


class PiiScrubFilter(logging.Filter):
    """Drop personal keys, mask personal patterns and strip tracebacks from every record."""

    def filter(self, record: logging.LogRecord) -> bool:
        request = record.__dict__.pop("request", None)
        route = _route_name(request) if request is not None else None
        try:
            message = record.getMessage()
        except (TypeError, ValueError):
            message = str(record.msg)
        if request is not None and route is not None:
            message = _replace_request_paths(message, request, route)
            record.__dict__["route"] = route
        record.msg = mask_text(message)
        record.args = None

        for key in [k for k in record.__dict__ if k not in _STANDARD_ATTRIBUTES]:
            if key.lower() in DROPPED_KEYS:
                del record.__dict__[key]
            elif key not in {"route", "exc_summary"}:
                record.__dict__[key] = _scrub_value(record.__dict__[key])

        if record.exc_info and record.exc_info[1] is not None:
            record.__dict__["exc_summary"] = _exception_summary(record.exc_info[1])
        record.exc_info = None
        record.exc_text = None
        record.stack_info = None
        return True


class JsonFormatter(logging.Formatter):
    """One JSON object per line: time, level, logger, message, request id and scrubbed extras."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "time": datetime.fromtimestamp(record.created, tz=UTC).isoformat(
                timespec="milliseconds"
            ),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        request_id = REQUEST_ID.get()
        if request_id:
            payload["request_id"] = request_id
        for key, value in record.__dict__.items():
            if key in _STANDARD_ATTRIBUTES or key in payload:
                continue
            payload["status" if key == "status_code" else key] = value
        return json.dumps(payload, default=str, ensure_ascii=False)


def build_logging_config(level: str, stream: object = "ext://sys.stdout") -> dict[str, Any]:
    """Return the ``LOGGING`` dict. ``stream`` is replaceable so tests can capture the output."""
    quiet = {"handlers": [], "level": level, "propagate": True}
    return {
        "version": 1,
        "disable_existing_loggers": False,
        "filters": {"pii_scrub": {"()": "incident_reporting.core.logging.PiiScrubFilter"}},
        "formatters": {"json": {"()": "incident_reporting.core.logging.JsonFormatter"}},
        "handlers": {
            "app_console": {
                "class": "logging.StreamHandler",
                "stream": stream,
                "formatter": "json",
                "filters": ["pii_scrub"],
            }
        },
        "root": {"handlers": ["app_console"], "level": level},
        "loggers": {
            "django": dict(quiet),
            "django.request": dict(quiet),
            "django.server": dict(quiet),
            "django.security": dict(quiet),
            "django.db.backends": {"handlers": [], "level": "WARNING", "propagate": True},
            "gunicorn.error": {"handlers": ["app_console"], "level": level, "propagate": False},
            "py.warnings": {"handlers": ["app_console"], "level": "WARNING", "propagate": False},
        },
    }
