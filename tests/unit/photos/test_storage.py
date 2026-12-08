"""Photo storage: tokens, paths and file modes (SR-096, SR-106)."""

from __future__ import annotations

import stat
from pathlib import Path

import pytest

from incident_reporting.photos import services, storage

VALID = "0123456789abcdef0123456789abcdef"


@pytest.fixture(autouse=True)
def media_dir(tmp_path: Path, settings: object) -> Path:
    settings.MEDIA_ROOT = tmp_path  # type: ignore[attr-defined]
    return tmp_path


@pytest.mark.parametrize(
    "token",
    [
        "../x",
        "..%2Fx",
        "/etc/passwd",
        "0123456789ABCDEF0123456789ABCDEF",  # upper case
        VALID + "0",
        VALID[:-1],
        VALID + "\n",
        "",
        "../" + VALID[3:],
    ],
)
def test_sr096_a_bad_token_builds_no_path_and_touches_no_file(token: str, media_dir: Path) -> None:
    assert storage.is_valid_token(token) is False
    assert services.is_valid_token(token) is False
    with pytest.raises(ValueError, match="invalid photo token"):
        storage.staged_paths(token)
    services.discard_staged(token)  # a no-op, no error
    assert services.staged_thumbnail_path(token) is None
    assert list(media_dir.rglob("*")) == []


def test_a_valid_token_gives_paths_inside_the_staging_folder(media_dir: Path) -> None:
    full, thumb = storage.staged_paths(VALID)
    assert full == media_dir / "staging" / f"{VALID}.jpg"
    assert thumb == media_dir / "staging" / f"{VALID}_t.jpg"


@pytest.mark.parametrize(
    "key", ["../x.jpg", "photos/../x.jpg", "photos/ab/short.jpg", "/etc/passwd", "photos/AB/x.jpg"]
)
def test_a_malformed_storage_key_is_refused(key: str) -> None:
    with pytest.raises(ValueError, match="invalid storage key"):
        storage.path_for_key(key)
    storage.remove_key(key)  # touches nothing


def test_the_resolved_path_must_stay_inside_the_media_root(
    media_dir: Path, tmp_path_factory: pytest.TempPathFactory
) -> None:
    outside = tmp_path_factory.mktemp("outside")
    (media_dir / "photos").symlink_to(outside, target_is_directory=True)
    full_key, _ = storage.keys_for(VALID)
    with pytest.raises(ValueError, match="escapes the media root"):
        storage.path_for_key(full_key)


def test_sr106_files_get_mode_0640_and_random_hex_names(media_dir: Path) -> None:
    token = storage.new_token()
    assert storage.is_valid_token(token)
    storage.write_staged(token, b"full", b"thumb")
    for path in storage.staged_paths(token):
        assert stat.S_IMODE(path.stat().st_mode) == 0o640
    final_token = storage.new_token()
    full_key, thumb_key = storage.promote(token, final_token)
    assert full_key == f"photos/{final_token[:2]}/{final_token}.jpg"
    assert stat.S_IMODE(storage.path_for_key(full_key).stat().st_mode) == 0o640
    assert storage.path_for_key(thumb_key).read_bytes() == b"thumb"
    assert not any(storage.staged_files())
