"""Liveness and readiness (contract 2.3, SR-145)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from django.db import OperationalError
from django.test import Client


@pytest.mark.django_db
def test_healthz_is_ok_and_touches_no_database(
    client: Client, django_assert_num_queries: Any
) -> None:
    with django_assert_num_queries(0):
        response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response["Cache-Control"] == "no-store"


@pytest.mark.django_db
def test_readyz_is_ok_when_the_database_answers_and_media_is_writable(client: Client) -> None:
    response = client.get("/readyz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readyz_reports_a_database_failure(client: Client, monkeypatch: pytest.MonkeyPatch) -> None:
    class BrokenSessions:
        class objects:  # mimics a model manager
            @staticmethod
            def exists() -> bool:
                raise OperationalError("unable to open database file")

    monkeypatch.setattr("incident_reporting.core.views.Session", BrokenSessions)
    response = client.get("/readyz")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "checks": {"db": "fail", "media": "ok"}}
    assert "unable to open" not in response.content.decode()


@pytest.mark.django_db
def test_readyz_reports_an_unwritable_media_directory(
    client: Client, settings: Any, tmp_path: Path
) -> None:
    blocker = tmp_path / "not-a-directory"
    blocker.write_text("file")
    settings.MEDIA_ROOT = blocker
    response = client.get("/readyz")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "checks": {"db": "ok", "media": "fail"}}


@pytest.mark.django_db
def test_sr145_health_responses_reveal_nothing_more(client: Client) -> None:
    for path in ("/healthz", "/readyz"):
        response = client.get(path)
        assert set(response.json()) <= {"status", "checks"}
        assert response.headers.get("Server") is None
        assert "version" not in response.content.decode().lower()


def test_health_endpoints_are_read_only(client: Client) -> None:
    assert client.post("/healthz").status_code == 405
    assert client.head("/healthz").status_code == 200
