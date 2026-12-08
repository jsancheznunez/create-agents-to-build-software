"""First-start bootstrap: secrets and demo credentials (SR-021, ADR-004)."""

from __future__ import annotations

import ast
import json
import stat
from pathlib import Path

import pytest

from incident_reporting import bootstrap
from incident_reporting.config.env import load_config


def mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


def test_generates_both_secrets_with_mode_0600(tmp_path: Path) -> None:
    generated = bootstrap.ensure_secrets(tmp_path, {})
    assert generated == ["SECRET_KEY", "THROTTLE_HMAC_KEY"]
    path = tmp_path / ".secrets.env"
    assert mode(path) == 0o600
    values = bootstrap.read_env_file(path)
    assert len(values["SECRET_KEY"]) >= 50
    assert len(values["THROTTLE_HMAC_KEY"]) >= 32
    assert values["SECRET_KEY"] != values["THROTTLE_HMAC_KEY"]


def test_generated_secrets_pass_the_env_validation(tmp_path: Path) -> None:
    bootstrap.ensure_secrets(tmp_path, {})
    config = load_config({"DATA_DIR": str(tmp_path)})
    assert config.secret_key != config.throttle_hmac_key


def test_a_second_start_reuses_the_values(tmp_path: Path) -> None:
    bootstrap.ensure_secrets(tmp_path, {})
    first = bootstrap.read_env_file(tmp_path / ".secrets.env")
    assert bootstrap.ensure_secrets(tmp_path, {}) == []
    assert bootstrap.read_env_file(tmp_path / ".secrets.env") == first


def test_supplied_values_take_precedence_and_are_not_generated(tmp_path: Path) -> None:
    generated = bootstrap.ensure_secrets(tmp_path, {"SECRET_KEY": "supplied" * 10})
    assert generated == ["THROTTLE_HMAC_KEY"]
    assert "SECRET_KEY" not in bootstrap.read_env_file(tmp_path / ".secrets.env")


def test_nothing_is_written_when_everything_is_supplied(tmp_path: Path) -> None:
    env = {"SECRET_KEY": "a" * 60, "THROTTLE_HMAC_KEY": "b" * 40}
    assert bootstrap.ensure_secrets(tmp_path, env) == []
    assert not (tmp_path / ".secrets.env").exists()


def test_a_missing_secret_is_added_without_touching_the_existing_one(tmp_path: Path) -> None:
    path = tmp_path / ".secrets.env"
    path.write_text("SECRET_KEY=" + "k" * 60 + "\n")
    assert bootstrap.ensure_secrets(tmp_path, {}) == ["THROTTLE_HMAC_KEY"]
    values = bootstrap.read_env_file(path)
    assert values["SECRET_KEY"] == "k" * 60
    assert mode(path) == 0o600


def test_demo_credentials_are_created_once_with_mode_0600(tmp_path: Path) -> None:
    assert bootstrap.ensure_demo_credentials(tmp_path, {}) is True
    path = tmp_path / "demo-credentials.txt"
    assert mode(path) == 0o600
    first = bootstrap.read_demo_credentials(tmp_path)
    assert [c.role for c in first] == ["ADMIN", "MODERATOR", "MODERATOR"]
    assert [c.email for c in first] == [
        "admin@example.org",
        "moderator1@example.org",
        "moderator2@example.org",
    ]
    assert len({c.password for c in first}) == 3
    assert all(len(c.password) >= 16 for c in first)
    assert bootstrap.ensure_demo_credentials(tmp_path, {}) is False
    assert bootstrap.read_demo_credentials(tmp_path) == first


def test_demo_emails_come_from_the_environment(tmp_path: Path) -> None:
    bootstrap.ensure_demo_credentials(tmp_path, {"DEMO_ADMIN_EMAIL": "chief@example.org"})
    assert bootstrap.read_demo_credentials(tmp_path)[0].email == "chief@example.org"


def test_read_demo_credentials_without_a_file_is_empty(tmp_path: Path) -> None:
    assert bootstrap.read_demo_credentials(tmp_path) == []


def test_main_prints_names_never_values(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert bootstrap.main(environ={"DATA_DIR": str(tmp_path)}) == 0
    output = capsys.readouterr().out
    event = json.loads(output)
    assert event == {
        "event": "secrets_generated",
        "names": ["SECRET_KEY", "THROTTLE_HMAC_KEY", "demo_credentials"],
    }
    for value in bootstrap.read_env_file(tmp_path / ".secrets.env").values():
        assert value not in output
    for credential in bootstrap.read_demo_credentials(tmp_path):
        assert credential.password not in output


def test_main_is_silent_when_nothing_is_generated(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    env = {"DATA_DIR": str(tmp_path)}
    bootstrap.main(environ=env)
    capsys.readouterr()
    bootstrap.main(environ=env)
    assert capsys.readouterr().out == ""


def test_main_skips_demo_credentials_when_demo_mode_is_off(tmp_path: Path) -> None:
    bootstrap.main(environ={"DATA_DIR": str(tmp_path), "DEMO_MODE": "false"})
    assert not (tmp_path / "demo-credentials.txt").exists()
    assert (tmp_path / ".secrets.env").exists()


def test_bootstrap_imports_no_django() -> None:
    tree = ast.parse(Path(bootstrap.__file__).read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
    assert not {name for name in imported if name.split(".")[0] in {"django", "incident_reporting"}}
