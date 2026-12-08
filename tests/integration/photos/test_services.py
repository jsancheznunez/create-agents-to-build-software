"""Photo services: staging, attaching on commit, decisions, deletion and sweeps."""

from __future__ import annotations

import os
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from django.db import transaction

from incident_reporting.photos import services, storage
from incident_reporting.photos.errors import (
    PhotoLimitReached,
    PhotoNotFound,
    PhotoTooLarge,
    PhotoTypeNotAllowed,
    StagingFull,
)
from incident_reporting.photos.models import Photo, PhotoDecision
from incident_reporting.reports.domain.rules import PHOTO_MAX_BYTES
from tests.factories import make_report
from tests.integration.photos.conftest import CaptureCallbacks
from tests.support import images

pytestmark = pytest.mark.django_db
NOW = datetime(2026, 12, 8, 15, 0, 0, tzinfo=UTC)


def stage(name: str = "one.jpg") -> services.StagedPhoto:
    return services.process_image_bytes(images.jpeg_bytes(), name)


def test_story_008_ac3_a_valid_upload_is_staged_without_metadata(media_dir: Path) -> None:
    staged = services.process_upload(images.upload(images.jpeg_bytes(), "IMG_0042.jpg"))
    assert staged.original_name == "IMG_0042.jpg"
    assert (staged.width, staged.height) == (64, 48)
    full, thumb = storage.staged_paths(staged.token)
    assert images.metadata_found(full.read_bytes()) == []
    assert images.metadata_found(thumb.read_bytes()) == []
    assert services.staged_thumbnail_path(staged.token) == thumb


def test_story_008_ac3_a_file_over_10_mib_is_refused_with_its_name(media_dir: Path) -> None:
    with pytest.raises(PhotoTooLarge) as caught:
        services.process_upload(images.upload(b"x" * (PHOTO_MAX_BYTES + 1), "huge.jpg"))
    assert caught.value.file_name == "huge.jpg"
    assert not any(storage.staged_files())


def test_story_008_ac3_a_renamed_pdf_is_refused_with_its_name(media_dir: Path) -> None:
    pdf = images.not_an_image_samples()["pdf"]
    with pytest.raises(PhotoTypeNotAllowed) as caught:
        services.process_upload(images.upload(pdf, "report.jpg", "image/jpeg"))
    assert caught.value.file_name == "report.jpg"
    assert not any(storage.staged_files())


def test_the_displayed_file_name_has_no_folders_or_control_characters() -> None:
    assert services.display_name("../../etc/passwd") == "passwd"
    assert services.display_name("C:\\Users\\me\\pic.jpg") == "pic.jpg"
    assert services.display_name("a\x00b\nc.jpg") == "abc.jpg"
    assert services.display_name("") == "photo"
    assert len(services.display_name("n" * 500)) == 100


def test_sr095_a_full_staging_area_refuses_new_photos(settings: object, media_dir: Path) -> None:
    settings.STAGING_MAX_BYTES = 10  # type: ignore[attr-defined]
    first = stage()  # the quota is checked before a photo is added: this one fits
    assert first.byte_size > 10
    with pytest.raises(StagingFull):
        stage("two.jpg")
    assert sum(1 for p in storage.staged_files() if not p.name.endswith("_t.jpg")) == 1


def test_attached_files_move_only_when_the_transaction_commits(
    media_dir: Path, django_capture_on_commit_callbacks: CaptureCallbacks
) -> None:
    report = make_report()
    staged = stage()
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        services.attach_staged(report.pk, [staged])
    photo = Photo.objects.get(report=report)
    assert photo.decision == PhotoDecision.PENDING
    assert photo.position == 1
    assert len(photo.public_id) == 22
    assert services.staged_exists(staged.token)  # still in staging
    assert not storage.path_for_key(photo.storage_key).exists()
    for callback in callbacks:
        callback()
    assert storage.path_for_key(photo.storage_key).is_file()
    assert storage.path_for_key(photo.thumb_key).is_file()
    assert not services.staged_exists(staged.token)


def test_a_rolled_back_transaction_moves_nothing(
    media_dir: Path, django_capture_on_commit_callbacks: CaptureCallbacks
) -> None:
    report = make_report()
    staged = stage()

    def failing_submit() -> None:
        with transaction.atomic():
            services.attach_staged(report.pk, [staged])
            raise RuntimeError("the submit failed")

    with django_capture_on_commit_callbacks(execute=True) as callbacks, pytest.raises(RuntimeError):
        failing_submit()
    assert callbacks == []
    assert Photo.objects.count() == 0
    assert services.staged_exists(staged.token)
    assert list(storage.stored_files()) == []


def test_at_most_three_photos_can_be_attached() -> None:
    report = make_report()
    with pytest.raises(PhotoLimitReached):
        services.attach_staged(report.pk, [stage() for _ in range(4)])
    assert Photo.objects.count() == 0


def test_a_missing_staged_file_cannot_be_attached() -> None:
    report = make_report()
    ghost = services.StagedPhoto("0" * 32, "ghost.jpg", 10, 10, 100)
    with pytest.raises(PhotoNotFound):
        services.attach_staged(report.pk, [ghost])


def test_the_positions_follow_the_staging_order(
    django_capture_on_commit_callbacks: CaptureCallbacks,
) -> None:
    report = make_report()
    with django_capture_on_commit_callbacks(execute=True):
        services.attach_staged(report.pk, [stage("a.jpg"), stage("b.jpg")])
    assert list(Photo.objects.filter(report=report).values_list("position", flat=True)) == [1, 2]


def test_set_decision_records_who_and_when_and_returns_the_position(moderator: object) -> None:
    report = make_report()
    photo = Photo.objects.create(
        public_id="A" * 22, report=report, position=1, storage_key="k", thumb_key="t",
        width=1, height=1, byte_size=1,
    )  # fmt: skip
    position = services.set_decision(
        report.pk,
        photo.pk,
        PhotoDecision.APPROVED,
        moderator.pk,
        NOW,  # type: ignore[attr-defined]
    )
    photo.refresh_from_db()
    assert position == 1
    assert photo.decision == PhotoDecision.APPROVED
    assert photo.decided_at == NOW
    assert photo.decided_by_id == moderator.pk  # type: ignore[attr-defined]


def test_sr072_a_photo_of_another_report_cannot_be_decided(moderator: object) -> None:
    mine, other = make_report(), make_report()
    photo = Photo.objects.create(
        public_id="B" * 22, report=other, position=1, storage_key="k", thumb_key="t",
        width=1, height=1, byte_size=1,
    )  # fmt: skip
    with pytest.raises(PhotoNotFound):
        services.set_decision(
            mine.pk,
            photo.pk,
            PhotoDecision.HIDDEN,
            moderator.pk,
            NOW,  # type: ignore[attr-defined]
        )
    photo.refresh_from_db()
    assert photo.decision == PhotoDecision.PENDING


def test_delete_for_report_removes_the_rows_now_and_the_files_after_the_commit(
    store_photo: Callable[..., Photo], django_capture_on_commit_callbacks: CaptureCallbacks
) -> None:
    report = make_report()
    photo = store_photo(report)
    paths = [storage.path_for_key(photo.storage_key), storage.path_for_key(photo.thumb_key)]
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        assert services.delete_for_report(report.pk) == 1
    assert Photo.objects.filter(report=report).count() == 0
    assert all(path.exists() for path in paths)
    for callback in callbacks:
        callback()
    assert not any(path.exists() for path in paths)


def _age(path: Path, seconds: int) -> None:
    old = NOW.timestamp() - seconds
    os.utime(path, (old, old))


def test_purge_staging_removes_only_files_older_than_the_cutoff() -> None:
    old, fresh = stage("old.jpg"), stage("fresh.jpg")
    for path in storage.staged_paths(old.token):
        _age(path, 25 * 3600)
    for path in storage.staged_paths(fresh.token):
        _age(path, 3600)
    assert services.purge_staging(NOW - timedelta(hours=24)) == 1
    assert not services.staged_exists(old.token)
    assert services.staged_exists(fresh.token)


def test_sweep_orphans_removes_unreferenced_old_files_and_keeps_stored_photos(
    store_photo: Callable[..., Photo],
) -> None:
    photo = store_photo(make_report())
    orphan = storage.path_for_key(storage.keys_for("ab" * 16)[0])
    orphan.parent.mkdir(parents=True, exist_ok=True)
    orphan.write_bytes(b"orphan")
    young = storage.path_for_key(storage.keys_for("cd" * 16)[0])
    young.parent.mkdir(parents=True, exist_ok=True)
    young.write_bytes(b"young")
    _age(orphan, 48 * 3600)
    assert services.sweep_orphans(NOW - timedelta(hours=24)) == 1
    assert not orphan.exists()
    assert young.exists()
    assert storage.path_for_key(photo.storage_key).exists()
