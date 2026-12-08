"""Privacy markers on the lookup, home, About and Privacy pages (SR-112, REQ-121)."""

from __future__ import annotations

import pytest
from django.test import Client

from tests.support.privacy import assert_no_private_data, make_private_report

pytestmark = pytest.mark.django_db


def test_sr112_a_published_lookup_shows_only_its_own_reference_and_public_data() -> None:
    private = make_private_report()
    response = Client().post("/lookup", {"reference": private.published.reference})
    assert response.status_code == 200
    html = response.content.decode()
    assert "Thank you, we have published this report." in html  # the public note is allowed
    assert_no_private_data(html, private, allow=private.marker_names_of(private.published))


def test_sr112_a_submitted_lookup_hides_the_description_and_other_references() -> None:
    private = make_private_report()
    response = Client().post("/lookup", {"reference": private.submitted.reference})
    assert response.status_code == 200
    assert_no_private_data(
        response.content, private, allow=private.marker_names_of(private.submitted)
    )


def test_sr112_a_rejected_lookup_hides_the_description_and_other_references() -> None:
    private = make_private_report()
    response = Client().post("/lookup", {"reference": private.rejected.reference})
    assert response.status_code == 200
    assert_no_private_data(
        response.content, private, allow=private.marker_names_of(private.rejected)
    )


def test_sr112_a_not_found_lookup_leaks_nothing() -> None:
    private = make_private_report()
    response = Client().post("/lookup", {"reference": "ABCD-EFGH-JKLM"})
    assert response.status_code == 404
    assert_no_private_data(response.content, private)


@pytest.mark.parametrize("path", ["/", "/about", "/privacy", "/lookup"])
def test_sr112_the_static_pages_carry_no_private_marker(path: str) -> None:
    private = make_private_report()
    assert_no_private_data(Client().get(path).content, private)
