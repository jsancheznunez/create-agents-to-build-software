"""File storage for photos under ``MEDIA_ROOT`` (ADR-007, SR-096, SR-106).

Layout: ``staging/<token>.jpg`` and ``staging/<token>_t.jpg`` for photos of an open draft, and
``photos/<2 hex>/<hex>.jpg`` (+ ``_t.jpg``) once a report is stored. Names are random hex
(``uuid4().hex``). Every path is built only from validated hex, and every resolved path must stay
inside the media root, so a client-supplied name can never reach another file (SEC-006).
"""

from __future__ import annotations

import os
import re
import uuid
from collections.abc import Iterator
from pathlib import Path

from django.conf import settings

TOKEN_RE = re.compile(r"[0-9a-f]{32}")
KEY_RE = re.compile(r"photos/[0-9a-f]{2}/[0-9a-f]{32}(_t)?\.jpg")
STAGING_DIR = "staging"
PHOTOS_DIR = "photos"
FILE_MODE = 0o640
DIR_MODE = 0o750
FULL_SUFFIX = ".jpg"
THUMB_SUFFIX = "_t.jpg"


def media_root() -> Path:
    return Path(settings.MEDIA_ROOT)


def is_valid_token(token: str) -> bool:
    """Format only: 32 lower-case hex characters. Callers also check draft membership."""
    return isinstance(token, str) and TOKEN_RE.fullmatch(token) is not None


def new_token() -> str:
    return uuid.uuid4().hex


def _contained(path: Path) -> Path:
    """Return ``path`` after proving that it resolves inside the media root."""
    if not path.resolve().is_relative_to(media_root().resolve()):
        raise ValueError("path escapes the media root")
    return path


def staged_paths(token: str) -> tuple[Path, Path]:
    """The full-size and thumbnail path of a staged photo. ``ValueError`` for a bad token."""
    if not is_valid_token(token):
        raise ValueError("invalid photo token")
    base = media_root() / STAGING_DIR
    return _contained(base / f"{token}{FULL_SUFFIX}"), _contained(base / f"{token}{THUMB_SUFFIX}")


def keys_for(token: str) -> tuple[str, str]:
    """The stored keys (full, thumbnail) for a final photo with this hex name."""
    if not is_valid_token(token):
        raise ValueError("invalid photo token")
    folder = f"{PHOTOS_DIR}/{token[:2]}"
    return f"{folder}/{token}{FULL_SUFFIX}", f"{folder}/{token}{THUMB_SUFFIX}"


def path_for_key(key: str) -> Path:
    """The path of a stored key. ``ValueError`` unless the key has exactly the stored shape."""
    if KEY_RE.fullmatch(key) is None:
        raise ValueError("invalid storage key")
    return _contained(media_root() / key)


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(mode=DIR_MODE, parents=True, exist_ok=True)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, FILE_MODE)
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(data)
    path.chmod(FILE_MODE)


def write_staged(token: str, full: bytes, thumb: bytes) -> None:
    full_path, thumb_path = staged_paths(token)
    _write(full_path, full)
    _write(thumb_path, thumb)


def remove_staged(token: str) -> None:
    """Delete a staged photo. A bad token touches nothing."""
    if not is_valid_token(token):
        return
    for path in staged_paths(token):
        path.unlink(missing_ok=True)


def promote(token: str, final_token: str) -> tuple[str, str]:
    """Move a staged photo to its final place and return its keys (full, thumbnail)."""
    staged_full, staged_thumb = staged_paths(token)
    full_key, thumb_key = keys_for(final_token)
    for source, key in ((staged_full, full_key), (staged_thumb, thumb_key)):
        target = path_for_key(key)
        target.parent.mkdir(mode=DIR_MODE, parents=True, exist_ok=True)
        os.replace(source, target)
        target.chmod(FILE_MODE)
    return full_key, thumb_key


def remove_key(key: str) -> None:
    """Delete one stored file. A malformed key touches nothing."""
    if KEY_RE.fullmatch(key) is None:
        return
    path_for_key(key).unlink(missing_ok=True)


def _files(folder: Path, pattern: str) -> Iterator[Path]:
    if folder.is_dir():
        yield from (path for path in folder.glob(pattern) if path.is_file())


def staged_files() -> Iterator[Path]:
    return _files(media_root() / STAGING_DIR, "*.jpg")


def stored_files() -> Iterator[Path]:
    return _files(media_root() / PHOTOS_DIR, "*/*.jpg")


def staging_bytes() -> int:
    """Total size of the staging area, for the quota (SR-095)."""
    return sum(path.stat().st_size for path in staged_files())
