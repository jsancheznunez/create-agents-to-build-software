# Run guide

Run the prototype on your own computer. Run every command from the repository root. Data is fictional demo data.

| Path | Verified? |
|---|---|
| A. Without Docker (`devctl local`) | Yes, on Python 3.13 (hand-offs TASK-004 and TASK-015, QA round 1) |
| B. Docker Compose | **No.** Never run: no Docker daemon was available. Treat as untested |

## A. Without Docker

Prerequisites:

| Requirement | Check with |
|---|---|
| Python 3.12 or later (verified on 3.13; **3.12 itself is unverified**) | `python3 --version` |
| Internet for the first `pip install`, and for map tiles in the browser | |

1. Install dependencies (a virtual environment is recommended):

   ```bash
   python3 -m venv .venv
   . .venv/bin/activate
   python3 -m pip install -r requirements.lock
   ```

   On Windows use `py -m venv .venv`, then `.venv\Scripts\activate`.

2. Start the app:

   ```bash
   python3 scripts/devctl.py local
   ```

   It creates secrets and demo logins, compiles translations, collects static files, migrates the database, seeds 40 demo reports and 3 staff accounts (first run only), prints the demo logins, and serves on http://127.0.0.1:8000. Press Ctrl+C to stop.

3. Open http://127.0.0.1:8000.

Options:

| Command | Effect |
|---|---|
| `python3 scripts/devctl.py local --port 8100` | Another port |
| `python3 scripts/devctl.py local --no-run` | Prepare the database only |
| `python3 scripts/devctl.py local --reset` | Delete `./data` first (asks to confirm; `--yes` skips) |
| `python3 scripts/devctl.py smoke --url http://127.0.0.1:8000` | Check a running instance from a second terminal |

Notes:

- Data lives in `./data` (ignored by git). `local` does not read `.env`; set variables in your shell instead (see [technical.md](technical.md#configuration)).
- Error "missing Python packages": do step 1. Error "Python 3.12+ is required": use a newer Python.

## Demo staff sign-in

Staff sign in at http://127.0.0.1:8000/staff/sign-in. There is one admin and two moderators (emails `admin@example.org`, `moderator1@example.org`, `moderator2@example.org`). **Passwords are generated per installation; there is no fixed password.**

- No Docker: `local` prints the logins on start. They are also in the file `data/demo-credentials.txt`.
- Docker: `python3 scripts/devctl.py credentials`. This command works only with Docker. Run here without a Docker daemon it fails with a connection error.

Sign-in locks after 5 wrong passwords for 15 minutes. Staff sessions end after 30 minutes idle.

## B. Docker Compose (unverified)

Prerequisites: Docker Engine or Desktop with Compose v2.24 or later; internet for the first build. No `.env` file is needed.

| Step | Command |
|---|---|
| Start (build, detach, wait until healthy) | `python3 scripts/devctl.py up` (or `make up`, or `docker compose up --build`) |
| Show demo logins | `python3 scripts/devctl.py credentials` |
| Follow logs | `python3 scripts/devctl.py logs` |
| Stop, keep data | `python3 scripts/devctl.py down` |
| **Reset: delete all data, restart with fresh demo data** | `python3 scripts/devctl.py reset` (asks first; `--yes` skips) |
| Run retention now | `python3 scripts/devctl.py retention` |
| Throwaway smoke test | `python3 scripts/devctl.py smoke` |

Ports: the app listens on `127.0.0.1:8000`. Change it with `WEB_PORT` and `WEB_BIND` in `.env`. An optional Mailpit mailbox (profile `email`, UI on `127.0.0.1:8025`) is only useful for email updates, which are not built.

Optional `.env`: `python3 scripts/devctl.py init` copies `.env.example` to `.env`.

`compose.lan.yaml` (LAN exposure with the staff area off) exists but is unverified. Do not expose the prototype to a network.

## Not verified

- Everything in section B: image build, healthchecks, read-only root filesystem, volume permissions, `smoke`, worker heartbeat.
- Python 3.12 (the Docker image uses it; tests ran on 3.13).
- `compose.lan.yaml` and the Mailpit image tag.
- In this documentation task only `python3 scripts/devctl.py --help`, `local --help` and `credentials` were run (the last failed: no Docker daemon). The `local` run is verified by the TASK-004 and QA round 1 hand-offs, not re-run here.
