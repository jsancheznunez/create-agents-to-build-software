"""First-start bootstrap: generate missing secrets and demo passwords (ADR-004, SR-021).

Run as ``python -m incident_reporting.bootstrap`` before the web server starts. This module uses
only the standard library and imports no Django, so it can run before settings are valid.

Files, both created with mode 0600 and never printed:

* ``DATA_DIR/.secrets.env``: ``NAME=value`` lines for the secrets the environment did not supply.
* ``DATA_DIR/demo-credentials.txt``: one ``ROLE email password`` line per demo account, only when
  ``DEMO_MODE`` is true. Created once and never overwritten.
"""

from __future__ import annotations

import json
import os
import secrets
import sys
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

SECRETS_FILE_NAME = ".secrets.env"
CREDENTIALS_FILE_NAME = "demo-credentials.txt"
DEFAULT_DATA_DIR = "/data"
FILE_MODE = 0o600
PLACEHOLDER_PREFIX = "change-me"

# Secret name -> number of random bytes for token_urlsafe (64 and 48 characters).
GENERATED_SECRETS: Mapping[str, int] = {"SECRET_KEY": 48, "THROTTLE_HMAC_KEY": 36}
DEMO_PASSWORD_BYTES = 16
DEMO_ACCOUNTS: tuple[tuple[str, str, str], ...] = (
    ("ADMIN", "DEMO_ADMIN_EMAIL", "admin@example.org"),
    ("MODERATOR", "DEMO_MODERATOR1_EMAIL", "moderator1@example.org"),
    ("MODERATOR", "DEMO_MODERATOR2_EMAIL", "moderator2@example.org"),
)
_TRUE_VALUES = frozenset({"1", "true", "yes", "on"})


@dataclass(frozen=True, slots=True)
class DemoCredential:
    """One generated demo login."""

    role: str
    email: str
    password: str


def read_env_file(path: Path) -> dict[str, str]:
    """Parse ``NAME=value`` lines. A missing file gives an empty mapping."""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    values: dict[str, str] = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        name, _, value = stripped.partition("=")
        values[name.strip()] = value.strip()
    return values


def read_demo_credentials(data_dir: Path) -> list[DemoCredential]:
    """Return the generated demo logins, or an empty list when the file does not exist."""
    try:
        text = (data_dir / CREDENTIALS_FILE_NAME).read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    credentials: list[DemoCredential] = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 3 and not line.startswith("#"):
            credentials.append(DemoCredential(role=parts[0], email=parts[1], password=parts[2]))
    return credentials


def _write_private_file(path: Path, content: str, *, replace: bool) -> bool:
    """Write ``content`` with mode 0600. Without ``replace`` an existing file is left alone."""
    if not replace:
        try:
            descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, FILE_MODE)
        except FileExistsError:
            return False
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(content)
        path.chmod(FILE_MODE)
        return True
    descriptor, temp_name = tempfile.mkstemp(dir=path.parent, prefix=".tmp-secrets-")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(content)
        Path(temp_name).chmod(FILE_MODE)
        os.replace(temp_name, path)
    except BaseException:
        Path(temp_name).unlink(missing_ok=True)
        raise
    return True


def ensure_secrets(data_dir: Path, environ: Mapping[str, str]) -> list[str]:
    """Generate every secret that neither the environment nor the secrets file supplies.

    Returns the names that were generated (never the values).
    """
    path = data_dir / SECRETS_FILE_NAME
    existing = read_env_file(path)
    missing = [
        name
        for name in GENERATED_SECRETS
        if not environ.get(name, "").strip() and not existing.get(name, "").strip()
    ]
    if not missing:
        return []
    merged = dict(existing)
    for name in missing:
        merged[name] = secrets.token_urlsafe(GENERATED_SECRETS[name])
    content = "".join(f"{name}={value}\n" for name, value in merged.items())
    _write_private_file(path, content, replace=True)
    return missing


def ensure_demo_credentials(data_dir: Path, environ: Mapping[str, str]) -> bool:
    """Create the demo credentials file once. Returns True when it was created now."""
    lines = ["# Demo staff logins generated for this install. Keep private.\n"]
    for role, variable, default_email in DEMO_ACCOUNTS:
        email = environ.get(variable, "").strip() or default_email
        lines.append(f"{role} {email} {secrets.token_urlsafe(DEMO_PASSWORD_BYTES)}\n")
    return _write_private_file(data_dir / CREDENTIALS_FILE_NAME, "".join(lines), replace=False)


def main(argv: list[str] | None = None, environ: Mapping[str, str] | None = None) -> int:
    """Entry point. Prints one JSON line naming what was generated, never a value."""
    del argv
    env = os.environ if environ is None else environ
    data_dir = Path(env.get("DATA_DIR", "").strip() or DEFAULT_DATA_DIR)
    data_dir.mkdir(parents=True, exist_ok=True)
    generated = ensure_secrets(data_dir, env)
    if env.get("DEMO_MODE", "true").strip().lower() in _TRUE_VALUES and ensure_demo_credentials(
        data_dir, env
    ):
        generated.append("demo_credentials")
    if generated:
        sys.stdout.write(json.dumps({"event": "secrets_generated", "names": generated}) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
