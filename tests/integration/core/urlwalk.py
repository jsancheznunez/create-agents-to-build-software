"""Build the route list from the URL resolver (never from a hand-written list).

Used by the standing tests: the route contract, deny by default and CSRF on every POST.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from django.urls import URLPattern, URLResolver, get_resolver

SAMPLE_VALUES = {
    "int": "1",
    "token": "0123456789abcdef0123456789abcdef",
    "photo_public_id": "A" * 22,
    "public_id": "23456789AB",
    "str": "sample",
}
_PARAMETER_RE = re.compile(r"<(?:(?P<converter>\w+):)?(?P<name>\w+)>")


@dataclass(frozen=True)
class RouteInfo:
    view_name: str
    path: str
    route: str
    callback: Callable[..., Any]

    @property
    def dotted_view(self) -> str:
        return f"{self.callback.__module__}.{self.callback.__name__}"


def _sample_path(route: str) -> str:
    return _PARAMETER_RE.sub(lambda m: SAMPLE_VALUES[m.group("converter") or "str"], route)


def _walk(patterns: list[Any], prefix: str, namespace: str) -> list[RouteInfo]:
    found: list[RouteInfo] = []
    for pattern in patterns:
        route = str(pattern.pattern)
        if isinstance(pattern, URLResolver):
            inner = (
                f"{namespace}:{pattern.namespace}"
                if namespace and pattern.namespace
                else (pattern.namespace or namespace)
            )
            found.extend(_walk(pattern.url_patterns, prefix + route, inner))
        elif isinstance(pattern, URLPattern):
            name = pattern.name or ""
            view_name = f"{namespace}:{name}" if namespace else name
            found.append(
                RouteInfo(
                    view_name=view_name,
                    path="/" + _sample_path(prefix + route),
                    route="/" + prefix + route,
                    callback=pattern.callback,
                )
            )
    return found


def iter_routes() -> list[RouteInfo]:
    """Every route in the root URLconf, with a sample path that resolves to it."""
    return _walk(get_resolver().url_patterns, "", "")
