"""QA round 2: re-test of the FIX-round-1 changes through the Django test client."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from django.conf import settings
from django.test import Client

from incident_reporting.config.env import load_config
from incident_reporting.photos import processing
from incident_reporting.reports.domain.enums import ClosureReason, RejectionReason
from incident_reporting.reports.domain.enums import ReportStatus as S
from incident_reporting.retention import services
from incident_reporting.staff.models import StaffUser
from tests.factories import make_report

pytestmark = pytest.mark.django_db

HTTP_REDIRECT = 302
HTTP_METHOD_NOT_ALLOWED = 405
HTTP_FORBIDDEN = 403
HTTP_SERVER_ERROR = 500
MP_20 = 20_000_000


def test_bug_002_staff_without_slash_redirects_to_staff_home(client: Client) -> None:
    reply = client.get("/staff")
    assert reply.status_code == HTTP_REDIRECT
    assert reply["Location"] == "/staff/"
    # and from there an anonymous visitor is sent on to sign-in, not a 404
    follow = client.get("/staff/")
    assert follow.status_code == HTTP_REDIRECT
    assert "sign-in" in follow["Location"]


def test_bug_002_signed_in_staff_reaches_the_queue_via_the_redirect(
    client: Client, moderator: StaffUser
) -> None:
    client.force_login(moderator)
    response = client.get("/staff", follow=True)
    assert response.status_code == 200
    assert response.redirect_chain[0][0] == "/staff/"


def test_cr_06_account_list_is_get_only_and_non_admin_is_refused_first(
    client: Client, moderator: StaffUser, administrator: StaffUser
) -> None:
    client.force_login(moderator)
    assert client.post("/staff/accounts").status_code == HTTP_FORBIDDEN
    client.force_login(administrator)
    assert client.get("/staff/accounts").status_code == 200
    for method in (client.post, client.put, client.patch, client.delete):
        reply = method(
            "/staff/accounts", data="x=1", content_type="application/x-www-form-urlencoded"
        )
        assert reply.status_code == HTTP_METHOD_NOT_ALLOWED, method.__name__


def test_cr_01_public_duplicates_count_ignores_unpublished_duplicates(client: Client) -> None:
    original = make_report(status=S.APPROVED)
    make_report(status=S.CLOSED, closure_reason=ClosureReason.DUPLICATE, duplicate_of=original)
    make_report(
        status=S.REJECTED, rejection_reason=RejectionReason.DUPLICATE, duplicate_of=original
    )
    html = client.get(f"/reports/{original.public_id}").content.decode()
    assert re.search(r"\b1 duplicate report\(s\) linked", html), "expected exactly 1"


def test_cr_02_retention_failure_message_is_honest_about_partial_work(
    client: Client, administrator: StaffUser, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(**kwargs: object) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(services, "run_retention", boom)
    client.force_login(administrator)
    reply = client.post("/staff/settings/retention/run", {"confirm": "yes"})
    body = reply.content.decode()
    assert reply.status_code == HTTP_SERVER_ERROR
    assert "Nothing was changed" not in body
    assert "stopped part way" in body
    assert "Run it again" in body


def test_sec_021_photo_defaults_are_one_worker_and_20_megapixels(tmp_path: Path) -> None:
    config = load_config(
        {
            "DATA_DIR": str(tmp_path),
            "SECRET_KEY": "qa-placeholder-secret-key-not-real-0123456789-abcdefghijklmnop",
            "THROTTLE_HMAC_KEY": "qa-placeholder-hmac-key-not-real-0123456789",
        },
        testing=True,
    )
    assert config.photo_concurrency == 1
    assert config.photo_max_pixels == MP_20


def test_sec_021_pixel_cap_is_applied_by_the_processing_module() -> None:
    assert processing.Image.MAX_IMAGE_PIXELS == settings.PHOTO_MAX_PIXELS
