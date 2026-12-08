"""Photo decisions through the staff pages (STORY-022 AC1-AC5, SR-072, SR-110)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
from django.test import Client

from incident_reporting.photos import services
from incident_reporting.photos.models import Photo, PhotoDecision
from incident_reporting.reports.domain.enums import ReportEventType, ReportStatus
from incident_reporting.reports.models import Report, ReportEvent
from incident_reporting.staff.models import StaffUser
from tests.factories import make_photo, make_report
from tests.integration.moderation.support import post
from tests.support import images

pytestmark = pytest.mark.django_db


def decide(client: Client, report: Report, photo: Photo, decision: str) -> object:
    path = f"/staff/reports/{report.pk}/photos/{photo.pk}/decision"
    return post(client, path, {"decision": decision})


def stored_photo(report: Report, commit: Callable[..., object], decision: PhotoDecision) -> Photo:
    staged = services.process_image_bytes(images.jpeg_bytes(), "x.jpg")
    with commit(execute=True):
        services.attach_staged(report.pk, [staged])
    photo = Photo.objects.filter(report=report).order_by("-position").first()
    assert photo is not None
    Photo.objects.filter(pk=photo.pk).update(decision=decision)
    photo.refresh_from_db()
    return photo


def test_story_022_ac1_a_moderator_approves_and_hides_photos(
    staff_client: Client, moderator: StaffUser
) -> None:
    report = make_report()
    first, second = make_photo(report, 1), make_photo(report, 2)
    ok = decide(staff_client, report, first, "APPROVED")
    assert ok.status_code == 303  # type: ignore[attr-defined]
    assert ok["Location"] == f"/staff/reports/{report.pk}"  # type: ignore[index]
    decide(staff_client, report, second, "HIDDEN")
    first.refresh_from_db()
    second.refresh_from_db()
    assert (first.decision, second.decision) == ("APPROVED", "HIDDEN")
    kinds = list(
        ReportEvent.objects.filter(report=report)
        .order_by("id")
        .values_list("event_type", "actor_id")
    )
    assert kinds == [
        (ReportEventType.PHOTO_APPROVED, moderator.pk),
        (ReportEventType.PHOTO_HIDDEN, moderator.pk),
    ]


def test_story_022_ac3_hiding_a_photo_on_a_published_report_removes_it_from_the_public_url_at_once(
    staff_client: Client, django_capture_on_commit_callbacks: Callable[..., object]
) -> None:
    report = make_report(status=ReportStatus.APPROVED)
    photo = stored_photo(report, django_capture_on_commit_callbacks, PhotoDecision.APPROVED)
    public = Client()
    assert public.get(f"/photos/{photo.public_id}").status_code == 200
    decide(staff_client, report, photo, "HIDDEN")
    assert public.get(f"/photos/{photo.public_id}").status_code == 404
    assert public.get(f"/photos/{photo.public_id}/thumb").status_code == 404
    decide(staff_client, report, photo, "APPROVED")  # a decision can be changed again
    assert public.get(f"/photos/{photo.public_id}").status_code == 200


def test_staff_can_see_a_photo_whatever_its_decision(
    staff_client: Client, django_capture_on_commit_callbacks: Callable[..., object]
) -> None:
    report = make_report()
    photo = stored_photo(report, django_capture_on_commit_callbacks, PhotoDecision.PENDING)
    assert staff_client.get(f"/staff/photos/{photo.pk}").status_code == 200
    detail = staff_client.get(f"/staff/reports/{report.pk}").content.decode()
    assert f'src="/staff/photos/{photo.pk}"' in detail


def test_sr072_a_photo_of_another_report_gets_404_and_nothing_changes(
    staff_client: Client,
) -> None:
    mine, other = make_report(), make_report()
    foreign = make_photo(other, 1)
    response = decide(staff_client, mine, foreign, "APPROVED")
    assert response.status_code == 404  # type: ignore[attr-defined]
    foreign.refresh_from_db()
    assert foreign.decision == PhotoDecision.PENDING
    assert not ReportEvent.objects.exists()


def test_an_unknown_report_gets_404(staff_client: Client) -> None:
    photo = make_photo(make_report(), 1)
    response = post(
        staff_client, f"/staff/reports/987654/photos/{photo.pk}/decision", {"decision": "HIDDEN"}
    )
    assert response.status_code == 404


@pytest.mark.parametrize("decision", ["PENDING", "DELETE", ""])
def test_only_approve_and_hide_are_accepted(staff_client: Client, decision: str) -> None:
    report = make_report()
    photo = make_photo(report, 1)
    response = decide(staff_client, report, photo, decision)
    assert response.status_code == 400  # type: ignore[attr-defined]
    photo.refresh_from_db()
    assert photo.decision == PhotoDecision.PENDING


def test_sr073_extra_fields_are_ignored(staff_client: Client, moderator: StaffUser) -> None:
    report = make_report()
    photo = make_photo(report, 1)
    path = f"/staff/reports/{report.pk}/photos/{photo.pk}/decision"
    post(
        staff_client,
        path,
        {"decision": "APPROVED", "status": "RESOLVED", "actor": "999", "decided_by": "999"},
    )
    photo.refresh_from_db()
    report.refresh_from_db()
    assert photo.decided_by_id == moderator.pk
    assert report.status == ReportStatus.SUBMITTED


def test_a_photo_decision_needs_a_session_and_a_csrf_token(
    staff_client: Client, tmp_path: Path
) -> None:
    report = make_report()
    photo = make_photo(report, 1)
    path = f"/staff/reports/{report.pk}/photos/{photo.pk}/decision"
    assert Client().post(path, {"decision": "APPROVED"}).status_code == 302
    assert staff_client.post(path, {"decision": "APPROVED"}).status_code == 403
    photo.refresh_from_db()
    assert photo.decision == PhotoDecision.PENDING


def test_a_decision_cannot_be_made_with_get(staff_client: Client) -> None:
    report = make_report()
    photo = make_photo(report, 1)
    response = staff_client.get(f"/staff/reports/{report.pk}/photos/{photo.pk}/decision")
    assert response.status_code == 405
