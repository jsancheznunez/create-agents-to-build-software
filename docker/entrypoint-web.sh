#!/bin/sh
# Web container entry point (ADR-004). Order matters:
#   1. bootstrap: create missing secrets and demo logins in /data (stdlib only, no Django).
#   2. migrate: only the web service migrates.
#   3. check_translations: warn only, so a missing string never stops the server.
#   4. seed_demo --if-empty when DEMO_MODE is true (the default).
#   5. gunicorn, no access log (REQ-156), errors to stderr.
set -eu

python -m incident_reporting.bootstrap
python -m incident_reporting migrate --noinput

python -m incident_reporting check_translations || echo "warning: check_translations reported problems" >&2

case "$(printf '%s' "${DEMO_MODE:-true}" | tr '[:upper:]' '[:lower:]')" in
  1|true|yes|on) python -m incident_reporting seed_demo --if-empty ;;
esac

exec gunicorn incident_reporting.config.wsgi:application \
  --bind 0.0.0.0:8000 \
  --workers 3 --threads 4 --timeout 120 \
  --worker-tmp-dir /dev/shm \
  --log-level warning --error-logfile - \
  --limit-request-line 4094 --limit-request-field_size 8190
