"""Photo responses leak nothing private (SR-110, SR-112, WP-005)."""

from __future__ import annotations

import pytest
from django.http import HttpResponse
from django.test import Client

from incident_reporting.photos import storage
from tests.support import images
from tests.support.privacy import PrivateData, assert_no_private_data, make_private_report

pytestmark = pytest.mark.django_db


@pytest.fixture
def private(tmp_path: object, settings: object) -> PrivateData:
    settings.MEDIA_ROOT = tmp_path  # type: ignore[attr-defined]
    data = make_private_report()
    for photo in (data.approved_photo, data.hidden_photo):
        for key in (photo.storage_key, photo.thumb_key):
            path = storage.path_for_key(key)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(images.jpeg_bytes(metadata=False))
    return data


def content(response: HttpResponse) -> bytes:
    return b"".join(response.streaming_content) if response.streaming else response.content  # type: ignore[attr-defined]


def test_the_approved_photo_and_its_thumbnail_carry_no_private_marker(
    private: PrivateData, client: Client
) -> None:
    for suffix in ("", "/thumb"):
        response = client.get(f"/photos/{private.approved_photo.public_id}{suffix}")
        assert response.status_code == 200
        assert_no_private_data(content(response), private)


def test_a_hidden_photo_is_a_plain_404_that_reveals_nothing_else(
    private: PrivateData, client: Client
) -> None:
    for suffix in ("", "/thumb"):
        response = client.get(f"/photos/{private.hidden_photo.public_id}{suffix}")
        assert response.status_code == 404
        # The requested id is echoed by the language switch's "next" field: the visitor typed it.
        assert_no_private_data(response.content, private, allow={"hidden_photo_public_id"})
        assert private.hidden_photo.storage_key.encode() not in response.content
