"""Management commands that exist at this stage (contract section 13)."""

from __future__ import annotations

from io import StringIO
from pathlib import Path
from typing import Any

import pytest
from django.core.management import CommandError, call_command

from incident_reporting import bootstrap
from incident_reporting.retention.management.commands.run_worker import heartbeat_path


def run(name: str, *args: str, **options: Any) -> str:
    out = StringIO()
    call_command(name, *args, stdout=out, **options)
    return out.getvalue()


def test_show_demo_credentials_prints_the_generated_logins(settings: Any, tmp_path: Path) -> None:
    settings.DATA_DIR = tmp_path
    bootstrap.ensure_demo_credentials(tmp_path, {})
    output = run("show_demo_credentials")
    for credential in bootstrap.read_demo_credentials(tmp_path):
        assert credential.email in output
        assert credential.password in output
    assert "/staff/sign-in" in output


def test_show_demo_credentials_fails_without_the_file(settings: Any, tmp_path: Path) -> None:
    settings.DATA_DIR = tmp_path
    with pytest.raises(CommandError, match=r"demo-credentials\.txt"):
        run("show_demo_credentials")


def test_show_demo_credentials_fails_when_demo_mode_is_off(settings: Any, tmp_path: Path) -> None:
    settings.DATA_DIR = tmp_path
    bootstrap.ensure_demo_credentials(tmp_path, {})
    settings.DEMO_MODE = False
    with pytest.raises(CommandError, match="DEMO_MODE"):
        run("show_demo_credentials")


def test_seed_demo_is_the_real_command_not_the_stub() -> None:
    from incident_reporting.demo.management.commands.seed_demo import Command

    assert "not built yet" not in Command.help
    assert "DEMO_MODE" in Command.help


@pytest.mark.django_db
def test_run_retention_prints_a_json_summary_and_exits_zero() -> None:
    output = run("run_retention")
    assert '"skipped": false' in output


@pytest.mark.django_db
def test_run_worker_touches_the_heartbeat_file() -> None:
    path = heartbeat_path()
    path.unlink(missing_ok=True)
    run("run_worker", "--once")
    assert path.exists()
    assert str(path) == "/tmp/worker.heartbeat" or path.name == "worker.heartbeat"
