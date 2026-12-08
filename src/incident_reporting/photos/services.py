"""Photo services (contract 9.4): stage an upload, attach it to a report, decide, delete, sweep.

A photo is processed when it is uploaded and kept in ``media/staging`` until the report is stored.
``attach_staged`` writes the rows inside the caller's transaction and moves the files only after
that transaction commits, so a rolled-back submit leaves no file under ``media/photos``.
"""

from __future__ import annotations

import logging
import secrets
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path, PurePath
from typing import Any

from django.conf import settings
from django.core.files.uploadedfile import UploadedFile
from django.db import transaction

from incident_reporting.photos import storage
from incident_reporting.photos.errors import (
    PhotoLimitReached,
    PhotoNotFound,
    PhotoTooLarge,
    StagingFull,
)
from incident_reporting.photos.models import Photo, PhotoDecision
from incident_reporting.photos.processing import process_bytes
from incident_reporting.reports.domain.rules import PHOTO_MAX_BYTES, PHOTOS_MAX

logger = logging.getLogger(__name__)

TOKEN_RE = storage.TOKEN_RE
NAME_MAX_CHARS = 100
PUBLIC_ID_BYTES = 16  # token_urlsafe(16) is 22 characters (photos.public_id)


@dataclass(frozen=True, slots=True)
class StagedPhoto:
    """A processed photo waiting in staging. ``original_name`` is for the draft thumbnail only."""

    token: str
    original_name: str
    width: int
    height: int
    byte_size: int


def is_valid_token(token: str) -> bool:
    """Format only. Callers also check that the token belongs to the session's draft."""
    return storage.is_valid_token(token)


def display_name(raw: str | None) -> str:
    """A safe file name for messages: no folders, no control characters, at most 100 characters."""
    base = PurePath((raw or "").replace("\\", "/")).name
    cleaned = "".join(char for char in base if char.isprintable())
    return (cleaned or "photo")[:NAME_MAX_CHARS]


def process_image_bytes(data: bytes, name: str) -> StagedPhoto:
    """Run the full pipeline on raw bytes and stage the result. Also used by ``seed_demo``."""
    name = display_name(name)
    if len(data) > PHOTO_MAX_BYTES:
        raise PhotoTooLarge(name)
    if storage.staging_bytes() > settings.STAGING_MAX_BYTES:
        raise StagingFull
    processed = process_bytes(data, name)
    token = storage.new_token()
    storage.write_staged(token, processed.full, processed.thumb)
    return StagedPhoto(token, name, processed.width, processed.height, len(processed.full))


def process_upload(file: UploadedFile[Any]) -> StagedPhoto:
    """Stage one uploaded file. The browser's file name and content type are ignored."""
    name = display_name(file.name)
    if file.size is not None and file.size > PHOTO_MAX_BYTES:
        raise PhotoTooLarge(name)
    return process_image_bytes(file.read(), name)


def discard_staged(token: str) -> None:
    """Delete a staged photo. A malformed token is a no-op and builds no path."""
    storage.remove_staged(token)


def staged_thumbnail_path(token: str) -> Path | None:
    """The thumbnail file of a staged photo, or ``None`` when the token is bad or the file gone."""
    if not storage.is_valid_token(token):
        return None
    _, thumb = storage.staged_paths(token)
    return thumb if thumb.is_file() else None


def staged_exists(token: str) -> bool:
    return staged_thumbnail_path(token) is not None


def _promote_all(moves: Sequence[tuple[str, str]]) -> None:
    for token, final_token in moves:
        try:
            storage.promote(token, final_token)
        except OSError:
            logger.error("photo_move_failed", extra={"event": "photo_move_failed"})


def attach_staged(report_id: int, staged: Sequence[StagedPhoto]) -> None:
    """Create the photo rows (decision PENDING) and move the files after the commit."""
    if len(staged) > PHOTOS_MAX:
        raise PhotoLimitReached
    moves: list[tuple[str, str]] = []
    for position, item in enumerate(staged, start=1):
        if not storage.is_valid_token(item.token) or not staged_exists(item.token):
            raise PhotoNotFound
        final_token = storage.new_token()
        full_key, thumb_key = storage.keys_for(final_token)
        Photo.objects.create(
            public_id=secrets.token_urlsafe(PUBLIC_ID_BYTES),
            report_id=report_id,
            position=position,
            storage_key=full_key,
            thumb_key=thumb_key,
            width=item.width,
            height=item.height,
            byte_size=item.byte_size,
            decision=PhotoDecision.PENDING,
        )
        moves.append((item.token, final_token))
    if moves:
        transaction.on_commit(lambda: _promote_all(moves))


def set_decision(
    report_id: int, photo_id: int, decision: PhotoDecision, actor_id: int, now: datetime
) -> int:
    """Record a moderator's decision and return the photo's position (SR-072).

    Raises ``PhotoNotFound`` when the photo does not belong to the report.
    """
    updated = Photo.objects.filter(pk=photo_id, report_id=report_id).update(
        decision=decision, decided_at=now, decided_by_id=actor_id
    )
    if not updated:
        raise PhotoNotFound
    return int(Photo.objects.values_list("position", flat=True).get(pk=photo_id))


def delete_for_report(report_id: int) -> int:
    """Delete the photo rows now and their files after the commit. Returns the row count."""
    rows = list(Photo.objects.filter(report_id=report_id).values_list("storage_key", "thumb_key"))
    Photo.objects.filter(report_id=report_id).delete()
    keys = [key for pair in rows for key in pair]

    def remove_files() -> None:
        for key in keys:
            storage.remove_key(key)

    transaction.on_commit(remove_files)
    return len(rows)


def purge_staging(older_than: datetime) -> int:
    """Delete staged files not modified since ``older_than``. Returns the photos removed."""
    cutoff = older_than.timestamp()
    removed = 0
    for path in list(storage.staged_files()):
        if path.stat().st_mtime < cutoff:
            path.unlink(missing_ok=True)
            if not path.name.endswith(storage.THUMB_SUFFIX):
                removed += 1
    return removed


def sweep_orphans(older_than: datetime) -> int:
    """Delete stored files that no photo row points at and that are older than ``older_than``."""
    known = {key for pair in Photo.objects.values_list("storage_key", "thumb_key") for key in pair}
    cutoff = older_than.timestamp()
    removed = 0
    for path in list(storage.stored_files()):
        key = path.relative_to(storage.media_root()).as_posix()
        if key not in known and path.stat().st_mtime < cutoff:
            path.unlink(missing_ok=True)
            removed += 1
    return removed
