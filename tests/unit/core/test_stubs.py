"""Stub views and their detection."""

from __future__ import annotations

from django.http import HttpResponse
from django.test import RequestFactory

from incident_reporting.core.stubs import is_stub, stub_view
from incident_reporting.staff.decorators import staff_required


def real_view(request: object) -> HttpResponse:
    return HttpResponse("real")


def test_a_stub_answers_501_and_is_marked() -> None:
    @stub_view
    def sample(request: object, **kwargs: object) -> HttpResponse:
        raise NotImplementedError

    response = sample(RequestFactory().get("/"))
    assert response.status_code == 501
    assert b"Not built yet" in response.content
    assert is_stub(sample)
    assert sample.__name__ == "sample"


def test_a_real_view_is_not_a_stub() -> None:
    assert not is_stub(real_view)


def test_the_stub_mark_survives_the_staff_decorator() -> None:
    @staff_required
    @stub_view
    def sample(request: object, **kwargs: object) -> HttpResponse:
        raise NotImplementedError

    assert is_stub(sample)
    assert sample.staff_access == "staff"  # type: ignore[attr-defined]


def test_a_decorated_real_view_is_not_a_stub() -> None:
    assert not is_stub(staff_required(real_view))
