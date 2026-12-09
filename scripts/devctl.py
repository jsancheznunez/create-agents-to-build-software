#!/usr/bin/env python3
"""Developer control script for the incident reporting prototype (WP-004).

Pure standard library, so it runs on Linux, macOS and Windows with any Python 3.9+.

Docker path (needs Docker Engine or Desktop with Compose v2.24+):
    init  up  down  reset  logs  credentials  retention  smoke

No-Docker path (host Python 3.12+, dependencies installed from requirements.lock):
    local     migrate, seed demo data and run the dev server on 127.0.0.1

Checks:
    ci        ruff, format check, mypy, pytest, .env.example check, pip-audit when available

Run `python3 scripts/devctl.py <command> --help` for options.
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
ENV_FILE = ROOT / ".env"
ENV_EXAMPLE = ROOT / ".env.example"
SMOKE_PROJECT = "incident-smoke"
NO_DOCKER_EXIT = 3


# ---------------------------------------------------------------- helpers
def say(message: str = "") -> None:
    print(message, flush=True)


def fail(message: str, code: int = 1) -> int:
    print(f"ERROR: {message}", file=sys.stderr, flush=True)
    return code


def run(cmd: Sequence[str], *, env: dict[str, str] | None = None, check: bool = True) -> int:
    """Run a command in the repository root and stream its output."""
    say("$ " + " ".join(cmd))
    merged = {**os.environ, **(env or {})}
    result = subprocess.run(list(cmd), cwd=ROOT, env=merged, check=False)  # noqa: S603
    if check and result.returncode != 0:
        raise SystemExit(result.returncode)
    return result.returncode


def have_docker() -> bool:
    if shutil.which("docker") is None:
        return False
    probe = subprocess.run(  # noqa: S603
        ["docker", "compose", "version"],  # noqa: S607
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    return probe.returncode == 0


def require_docker() -> int | None:
    if have_docker():
        return None
    say("SKIPPED (no docker): Docker with the Compose v2 plugin was not found.")
    say("No Docker? Run the app with:  python3 scripts/devctl.py local")
    return NO_DOCKER_EXIT


def compose(*args: str, project: str | None = None, env: dict[str, str] | None = None) -> int:
    cmd = ["docker", "compose"]
    if project:
        cmd += ["-p", project]
    return run([*cmd, *args], env=env, check=False)


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def fetch(url: str, timeout: float = 5.0) -> tuple[int, str, dict[str, str]]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:  # noqa: S310
            body = response.read().decode("utf-8", "replace")
            return response.status, body, dict(response.headers.items())
    except urllib.error.HTTPError as error:
        return error.code, "", dict(error.headers.items())


def wait_ready(base_url: str, seconds: int) -> bool:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            if fetch(f"{base_url}/readyz")[0] == 200:
                return True
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(2)
    return False


# ---------------------------------------------------------------- docker commands
def cmd_init(args: argparse.Namespace) -> int:
    """Copy .env.example to .env (never overwrites). It generates no secrets: the first start does."""
    if ENV_FILE.exists():
        say(".env already exists, left unchanged.")
        return 0
    shutil.copyfile(ENV_EXAMPLE, ENV_FILE)
    say("Created .env from .env.example (placeholders only; secrets are generated on first start).")
    return 0


def cmd_up(args: argparse.Namespace) -> int:
    if (code := require_docker()) is not None:
        return code
    rc = compose("up", "--build", "-d", "--wait", "--wait-timeout", str(args.timeout))
    if rc != 0:
        return fail("compose up failed. See: docker compose logs web worker", rc)
    port = os.environ.get("WEB_PORT", "8000")
    say(f"\nUp. Open http://localhost:{port}")
    say("Staff logins: python3 scripts/devctl.py credentials")
    return 0


def cmd_down(args: argparse.Namespace) -> int:
    if (code := require_docker()) is not None:
        return code
    return compose("down")


def cmd_logs(args: argparse.Namespace) -> int:
    if (code := require_docker()) is not None:
        return code
    return compose("logs", "-f", "--tail", "100", "web", "worker")


def cmd_credentials(args: argparse.Namespace) -> int:
    if (code := require_docker()) is not None:
        return code
    return compose(
        "exec", "-T", "web", "python", "-m", "incident_reporting", "show_demo_credentials"
    )


def cmd_retention(args: argparse.Namespace) -> int:
    if (code := require_docker()) is not None:
        return code
    return compose("exec", "worker", "python", "-m", "incident_reporting", "run_retention")


def cmd_reset(args: argparse.Namespace) -> int:
    """Delete the data volume and start again with fresh demo data."""
    if (code := require_docker()) is not None:
        return code
    if not args.yes:
        answer = input(
            "This DELETES all data in the incident-reporting Docker volume (reports, photos, "
            "accounts). Type 'yes' to continue: "
        )
        if answer.strip().lower() != "yes":
            say("Cancelled.")
            return 1
    if compose("down", "-v") != 0:
        return fail("compose down -v failed")
    return cmd_up(args)


def smoke_checks(base_url: str) -> list[str]:
    """Return a list of problems found on a running instance (empty means pass)."""
    problems: list[str] = []
    status, _, _ = fetch(f"{base_url}/readyz")
    if status != 200:
        problems.append(f"/readyz returned {status}")
    status, body, headers = fetch(f"{base_url}/")
    if status != 200:
        problems.append(f"/ returned {status}")
    if "911" not in body:
        problems.append("home page has no 911 emergency banner")
    if "fictional demo data" not in body.lower():
        problems.append("home page has no demo label (is DEMO_MODE true?)")
    lowered = {key.lower() for key in headers}
    if "content-security-policy" not in lowered:
        problems.append("no Content-Security-Policy header")
    return problems


def cmd_smoke(args: argparse.Namespace) -> int:
    """Check a running instance (--url), or bring up a throwaway Compose project and check it."""
    if args.url:
        problems = smoke_checks(args.url.rstrip("/"))
        return report_smoke(problems)
    if (code := require_docker()) is not None:
        return code
    port = free_port()
    env = {"WEB_PORT": str(port), "WEB_BIND": "127.0.0.1", "COMPOSE_PROFILES": ""}
    base_url = f"http://127.0.0.1:{port}"
    say(f"Smoke test: project {SMOKE_PROJECT}, port {port}. Your own stack is not touched.")
    problems: list[str] = []
    try:
        rc = compose(
            "up", "--build", "-d", "--wait", "--wait-timeout", "300", project=SMOKE_PROJECT, env=env
        )
        if rc != 0:
            problems.append("compose up --wait failed")
        elif not wait_ready(base_url, 60):
            problems.append("/readyz never became ready")
        else:
            problems += smoke_checks(base_url)
            problems += check_logs_clean(env)
    finally:
        compose("down", "-v", project=SMOKE_PROJECT, env=env)
    return report_smoke(problems)


def check_logs_clean(env: dict[str, str]) -> list[str]:
    """No generated demo password may appear in the container logs (SR-022)."""
    creds = subprocess.run(  # noqa: S603
        [
            "docker",
            "compose",
            "-p",
            SMOKE_PROJECT,
            "exec",
            "-T",
            "web",
            "cat",
            "/data/demo-credentials.txt",
        ],  # noqa: S607
        cwd=ROOT,
        env={**os.environ, **env},
        capture_output=True,
        text=True,
        check=False,
    )
    logs = subprocess.run(  # noqa: S603
        ["docker", "compose", "-p", SMOKE_PROJECT, "logs", "--no-color"],  # noqa: S607
        cwd=ROOT,
        env={**os.environ, **env},
        capture_output=True,
        text=True,
        check=False,
    )
    passwords = [
        line.split()[2]
        for line in creds.stdout.splitlines()
        if line and not line.startswith("#") and len(line.split()) == 3
    ]
    if not passwords:
        return ["could not read the generated demo credentials to check the logs"]
    if any(password in logs.stdout + logs.stderr for password in passwords):
        return ["a generated demo password appears in the container logs"]
    return []


def report_smoke(problems: list[str]) -> int:
    if problems:
        for problem in problems:
            say(f"SMOKE FAIL: {problem}")
        return 1
    say("SMOKE OK")
    return 0


# ---------------------------------------------------------------- no-Docker path
LOCAL_DEFAULTS = {
    "DEBUG": "false",
    "COOKIE_SECURE": "false",
    "DEMO_MODE": "true",
    "ALLOWED_HOSTS": "localhost,127.0.0.1",
    "DJANGO_SETTINGS_MODULE": "incident_reporting.config.settings",
}


def local_env(port: int, data_dir: Path) -> dict[str, str]:
    """Environment for host runs. The process environment wins over these defaults.

    `.env` is not read here: it is written for Docker (DATA_DIR=/data) and would not fit the host.
    """
    env = dict(LOCAL_DEFAULTS)
    env["DATA_DIR"] = str(data_dir)
    env["SITE_BASE_URL"] = f"http://127.0.0.1:{port}"
    env["PYTHONPATH"] = str(SRC) + os.pathsep + os.environ.get("PYTHONPATH", "")
    return {k: v for k, v in env.items() if k == "PYTHONPATH" or k not in os.environ}


def cmd_local(args: argparse.Namespace) -> int:
    """Run the app on the host: migrate, seed demo data, serve on 127.0.0.1 (no Docker)."""
    if sys.version_info < (3, 12):
        return fail(f"Python 3.12+ is required, found {sys.version.split()[0]}.")
    missing = [
        m for m in ("django", "PIL", "argon2", "whitenoise") if importlib.util.find_spec(m) is None
    ]
    if missing:
        return fail(
            f"missing Python packages ({', '.join(missing)}). Install them with:\n"
            f"  {sys.executable} -m pip install -r requirements.lock\n"
            "(a virtual environment is recommended: python3 -m venv .venv)"
        )
    data_dir = Path(os.environ.get("DATA_DIR") or ROOT / "data").resolve()
    if args.reset and data_dir.exists():
        if (
            not args.yes
            and input(f"Delete {data_dir} (all local data)? Type 'yes': ").strip().lower() != "yes"
        ):
            say("Cancelled.")
            return 1
        shutil.rmtree(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "media").mkdir(exist_ok=True)

    env = local_env(args.port, data_dir)
    manage = [sys.executable, "manage.py"]
    run([sys.executable, "-m", "incident_reporting.bootstrap"], env=env)
    run([*manage, "compile_catalogues"], env=env)
    if run([*manage, "collectstatic", "--noinput", "-v", "0"], env=env, check=False) != 0:
        return fail(
            "collectstatic failed. Known cause (TASK-004 hand-off): the vendored leaflet.js ends with "
            "'//# sourceMappingURL=leaflet.js.map' but the .map file is not vendored. Fix: delete "
            "that one line in src/incident_reporting/core/static/core/vendor/leaflet-1.9.4/leaflet.js"
        )
    run([*manage, "migrate", "--noinput", "-v", "0"], env=env)
    demo = {**os.environ, **env}.get("DEMO_MODE", "true").lower() in ("1", "true", "yes", "on")
    if demo:
        run([*manage, "seed_demo", "--if-empty"], env=env)
        run([*manage, "show_demo_credentials"], env=env, check=False)
    if args.no_run:
        say(f"Prepared. Start with: python3 scripts/devctl.py local --port {args.port}")
        return 0
    say(f"\nServing on http://127.0.0.1:{args.port} (Ctrl+C to stop). Data: {data_dir}")
    try:
        return run(
            [*manage, "runserver", f"127.0.0.1:{args.port}", "--noreload"], env=env, check=False
        )
    except KeyboardInterrupt:
        return 0


# ---------------------------------------------------------------- CI
def check_python_version(strict: bool) -> str | None:
    expected = (ROOT / ".python-version").read_text(encoding="utf-8").strip()
    actual = f"{sys.version_info.major}.{sys.version_info.minor}"
    if actual == expected:
        return None
    message = f"Python {actual} is running but the project targets {expected} (.python-version)."
    if strict:
        return message
    say(f"WARNING: {message} Results on a different version are not conclusive.")
    return None


def check_env_example() -> str | None:
    """.env.example must hold placeholders only and list every variable the app reads."""
    text = ENV_EXAMPLE.read_text(encoding="utf-8")
    listed = set(re.findall(r"^#?\s*([A-Z][A-Z0-9_]+)=", text, flags=re.MULTILINE))
    source = (SRC / "incident_reporting" / "config" / "env.py").read_text(encoding="utf-8")
    read = set(re.findall(r'reader\.\w+\(\s*"([A-Z][A-Z0-9_]+)"', source))
    read |= set(re.findall(r'\.(?:secret|demo_email)\(\s*"([A-Z][A-Z0-9_]+)"', source))
    problems = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#") or "=" not in stripped:
            continue
        key, _, value = stripped.partition("=")
        if re.search(r"(PASSWORD|SECRET|TOKEN|KEY)$", key) and value.strip():
            problems.append(f"{key} has a value in .env.example")
    if absent := sorted(read - listed):
        problems.append("read by the app but missing from .env.example: " + ", ".join(absent))
    return "; ".join(problems) or None


def cmd_ci(args: argparse.Namespace) -> int:
    """Run the local checks in order and stop at the first failure."""
    py = sys.executable
    if message := check_python_version(args.strict_python):
        return fail(message)
    needed = {"ruff": "ruff", "mypy": "mypy", "pytest": "pytest"}
    absent = [name for name, module in needed.items() if importlib.util.find_spec(module) is None]
    if absent:
        return fail(
            f"missing dev tools ({', '.join(absent)}). Install with:\n  {py} -m pip install -r requirements-dev.lock"
        )
    steps: list[tuple[str, list[str]]] = [
        ("lint", [py, "-m", "ruff", "check", "."]),
        ("format", [py, "-m", "ruff", "format", "--check", "."]),
        ("types", [py, "-m", "mypy", "src"]),
        ("tests", [py, "-m", "pytest", "-q"]),
    ]
    for name, cmd in steps:
        say(f"\n== {name} ==")
        if run(cmd, check=False) != 0:
            return fail(f"step '{name}' failed. Command: {' '.join(cmd)}")
    say("\n== env-example ==")
    if message := check_env_example():
        return fail(f"step 'env-example' failed: {message}")
    say("ok")
    say("\n== audit ==")
    audit = shutil.which("pip-audit")
    if audit is None and importlib.util.find_spec("pip_audit") is not None:
        audit_cmd = [py, "-m", "pip_audit", "-r", "requirements.lock"]
    elif audit is not None:
        audit_cmd = [audit, "-r", "requirements.lock"]
    else:
        say("SKIPPED: pip-audit is not installed (it is in requirements-dev.lock).")
        audit_cmd = []
    if audit_cmd and run(audit_cmd, check=False) != 0:
        say(
            "WARNING: pip-audit reported a problem (findings, or no network). Review the output above."
        )
        if args.strict_audit:
            return fail("step 'audit' failed (--strict-audit)")
    say("\nCI OK (Docker image build and smoke are separate: devctl smoke)")
    return 0


# ---------------------------------------------------------------- CLI
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="devctl", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="copy .env.example to .env (optional)").set_defaults(func=cmd_init)
    up = sub.add_parser("up", help="build and start web + worker with Docker Compose")
    up.add_argument(
        "--timeout", type=int, default=300, help="seconds to wait for healthy (default 300)"
    )
    up.set_defaults(func=cmd_up)
    sub.add_parser("down", help="stop the stack, keep the data").set_defaults(func=cmd_down)
    reset = sub.add_parser("reset", help="DELETE the data volume and start with fresh demo data")
    reset.add_argument("--yes", action="store_true", help="do not ask for confirmation")
    reset.add_argument("--timeout", type=int, default=300)
    reset.set_defaults(func=cmd_reset)
    sub.add_parser("logs", help="follow web and worker logs").set_defaults(func=cmd_logs)
    sub.add_parser("credentials", help="print the generated demo staff logins").set_defaults(
        func=cmd_credentials
    )
    sub.add_parser("retention", help="run retention now in the worker container").set_defaults(
        func=cmd_retention
    )
    smoke = sub.add_parser(
        "smoke", help="throwaway Compose stack check, or --url for a running app"
    )
    smoke.add_argument(
        "--url", help="check an already running instance instead, e.g. http://127.0.0.1:8000"
    )
    smoke.set_defaults(func=cmd_smoke)
    local = sub.add_parser(
        "local", help="NO DOCKER: migrate, seed and run the dev server on 127.0.0.1"
    )
    local.add_argument("--port", type=int, default=8000)
    local.add_argument("--no-run", action="store_true", help="prepare the database only")
    local.add_argument("--reset", action="store_true", help="delete ./data first (asks to confirm)")
    local.add_argument("--yes", action="store_true")
    local.set_defaults(func=cmd_local)
    ci = sub.add_parser("ci", help="ruff, format, mypy, pytest, .env.example check, pip-audit")
    ci.add_argument(
        "--strict-python", action="store_true", help="fail when Python differs from .python-version"
    )
    ci.add_argument(
        "--strict-audit", action="store_true", help="fail when pip-audit fails (default: warn)"
    )
    ci.set_defaults(func=cmd_ci)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
