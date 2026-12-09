"""The retention settings page and the manual run (STORY-034 AC4, SR-070)."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.test import Client
from django.utils import timezone

from incident_reporting.reports.domain.enums import ReportStatus
from incident_reporting.reports.models import Report
from incident_reporting.retention import services
from incident_reporting.retention.models import (
    RetentionRun,
    RetentionRunStatus,
    RetentionTrigger,
)
from incident_reporting.staff.models import StaffUser
from tests.factories import make_report
from tests.integration.retention.conftest import CUTOFF

pytestmark = pytest.mark.django_db

ANCIENT_DAYS = 10 * 366  # old whatever the clock of the machine says


def signed_in(user: StaffUser) -> Client:
    client = Client(enforce_csrf_checks=True)
    client.force_login(user)
    return client


def csrf(client: Client) -> dict[str, str]:
    page = client.get("/staff/settings/retention/run")
    cookie = client.cookies["csrftoken"].value
    assert page.status_code == 200
    return {"HTTP_X_CSRFTOKEN": cookie}


def old_report(status: ReportStatus) -> Report:
    return make_report(status=status, submitted_at=timezone.now() - timedelta(days=ANCIENT_DAYS))


def test_a_moderator_gets_403_on_the_settings_page_and_the_run(moderator: StaffUser) -> None:
    client = signed_in(moderator)
    assert client.get("/staff/settings").status_code == 403
    assert client.get("/staff/settings/retention/run").status_code == 403
    assert client.post("/staff/settings/retention/run", {"confirm": "yes"}).status_code == 403
    assert RetentionRun.objects.count() == 0


def test_the_settings_page_shows_the_period_and_the_last_runs(administrator: StaffUser) -> None:
    RetentionRun.objects.create(
        trigger_kind=RetentionTrigger.MANUAL,
        triggered_by=administrator,
        status=RetentionRunStatus.OK,
        finished_at=CUTOFF,
        retention_months=12,
        cutoff=CUTOFF,
        anonymised_count=3,
        deleted_count=2,
    )
    html = signed_in(administrator).get("/staff/settings").content.decode()
    assert "Reports older than 12 months" in html
    assert "Recent retention runs" in html
    assert administrator.name in html
    assert "Run retention now" in html


def test_the_settings_page_says_so_when_nothing_has_run(administrator: StaffUser) -> None:
    html = signed_in(administrator).get("/staff/settings").content.decode()
    assert "No retention runs yet." in html


def test_story_034_ac4_the_confirm_page_shows_the_counts_and_changes_nothing(
    administrator: StaffUser,
) -> None:
    old_report(ReportStatus.APPROVED)
    old_report(ReportStatus.SUBMITTED)
    old_report(ReportStatus.REJECTED)
    response = signed_in(administrator).get("/staff/settings/retention/run")
    html = response.content.decode()
    assert response.status_code == 200
    assert "This run would anonymise 1 reports and delete 2 reports." in html
    assert Report.objects.count() == 3
    assert RetentionRun.objects.count() == 0


def test_story_034_ac4_posting_runs_it_and_reports_the_counts(administrator: StaffUser) -> None:
    old_report(ReportStatus.APPROVED)
    old_report(ReportStatus.SUBMITTED)
    client = signed_in(administrator)
    headers = csrf(client)
    response = client.post("/staff/settings/retention/run", {"confirm": "yes"}, **headers)
    assert response.status_code == 303
    assert response["Location"] == "/staff/settings"
    page = client.get("/staff/settings").content.decode()
    assert "Retention run finished: 1 reports anonymised, 1 reports deleted." in page
    run = RetentionRun.objects.get()
    assert run.trigger_kind == RetentionTrigger.MANUAL
    assert run.triggered_by_id == administrator.pk
    assert Report.objects.count() == 1


def test_a_post_without_confirmation_runs_nothing(administrator: StaffUser) -> None:
    old_report(ReportStatus.SUBMITTED)
    client = signed_in(administrator)
    headers = csrf(client)
    response = client.post("/staff/settings/retention/run", {}, **headers)
    assert response.status_code == 400
    assert Report.objects.count() == 1
    assert RetentionRun.objects.count() == 0


def test_a_run_is_refused_with_409_while_another_is_running(administrator: StaffUser) -> None:
    RetentionRun.objects.create(
        trigger_kind=RetentionTrigger.AUTO,
        status=RetentionRunStatus.RUNNING,
        retention_months=12,
        cutoff=CUTOFF,
    )
    client = signed_in(administrator)
    headers = csrf(client)
    response = client.post("/staff/settings/retention/run", {"confirm": "yes"}, **headers)
    assert response.status_code == 409
    assert "already in progress" in response.content.decode()


def test_a_failed_run_shows_the_failure_message(
    administrator: StaffUser, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(**kwargs: object) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(services, "run_retention", boom)
    client = signed_in(administrator)
    headers = csrf(client)
    response = client.post("/staff/settings/retention/run", {"confirm": "yes"}, **headers)
    assert response.status_code == 500
    body = response.content.decode()
    assert "The retention run failed" in body
    assert "Nothing was changed" not in body  # batches may already be applied (CR-02)
    assert "Run it again" in body


def test_the_run_needs_a_csrf_token(administrator: StaffUser) -> None:
    client = signed_in(administrator)
    assert client.post("/staff/settings/retention/run", {"confirm": "yes"}).status_code == 403
    assert RetentionRun.objects.count() == 0


def test_the_run_cannot_be_started_with_a_get(administrator: StaffUser) -> None:
    old_report(ReportStatus.SUBMITTED)
    signed_in(administrator).get("/staff/settings/retention/run?confirm=yes")
    assert Report.objects.count() == 1


def test_the_settings_link_is_in_the_menu_for_an_administrator(administrator: StaffUser) -> None:
    html = signed_in(administrator).get("/staff/settings").content.decode()
    assert 'href="/staff/settings"' in html
