# STUB from WP-001 part A. WP-004 (devops-engineer) owns this file from here on and replaces it with
# the multi-stage, read-only, non-root image of ADR-004. Not built or run by WP-001 (no Docker in
# the build sandbox).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

WORKDIR /app

COPY requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock

COPY manage.py ./
COPY src ./src

RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app \
    && mkdir -p /data/media \
    && chown -R 10001:10001 /data

USER 10001
EXPOSE 8000
VOLUME ["/data"]

# bootstrap writes any missing secret to /data/.secrets.env (no Django import), then migrate, then serve.
CMD ["sh", "-c", "python -m incident_reporting.bootstrap && python -m incident_reporting migrate && exec gunicorn incident_reporting.config.wsgi:application --bind 0.0.0.0:8000 --workers 3 --threads 4 --timeout 120 --log-level warning"]
