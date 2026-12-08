"""CSV export view. STUB from WP-001 (contract 2.2); WP-020 (COULD) replaces this module."""

from __future__ import annotations

from typing import Any

from django.http import HttpRequest, HttpResponse

from incident_reporting.core.stubs import stub_view
from incident_reporting.staff.decorators import staff_required


@staff_required
@stub_view
def export_csv(request: HttpRequest, **kwargs: Any) -> HttpResponse:
    raise NotImplementedError
