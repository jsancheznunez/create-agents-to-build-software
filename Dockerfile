# syntax=docker/dockerfile:1
# Multi-stage image for the incident reporting prototype (ADR-004, WP-004).
# NOT BUILT in the authoring sandbox (no Docker daemon). First build needs internet access.
#
# Base image: the minor tag is pinned. Pin an exact patch tag or a digest before any shared
# deployment (override with --build-arg PYTHON_IMAGE=python:3.12.x-slim-bookworm).
ARG PYTHON_IMAGE=python:3.12-slim-bookworm

# ---------- builder: dependencies, compiled translations, collected static files ----------
FROM ${PYTHON_IMAGE} AS builder
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN python -m venv /opt/venv
ENV PATH=/opt/venv/bin:$PATH

WORKDIR /app
COPY requirements.lock ./
RUN pip install -r requirements.lock

COPY manage.py ./
COPY src ./src

# The build-only values below are throwaway placeholders. They are not persisted in an image
# layer's environment (RUN-scoped) and the runtime never sees them.
RUN mkdir -p /tmp/build-data/media \
    && SECRET_KEY="build-only-$(python -c 'import secrets; print(secrets.token_hex(32))')" \
    THROTTLE_HMAC_KEY="build-only-$(python -c 'import secrets; print(secrets.token_hex(32))')" \
    DATA_DIR=/tmp/build-data DEMO_MODE=false \
    sh -c "python manage.py compile_catalogues && python manage.py collectstatic --noinput"

# ---------- runtime: slim, non-root, read-only code ----------
FROM ${PYTHON_IMAGE} AS runtime
LABEL org.opencontainers.image.title="incident-reporting" \
      org.opencontainers.image.description="Community incident reporting prototype (Django)" \
      org.opencontainers.image.licenses="see THIRD_PARTY.md"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    PATH=/opt/venv/bin:$PATH \
    DJANGO_SETTINGS_MODULE=incident_reporting.config.settings \
    DATA_DIR=/data

# uid 10001 owns only /data. The mount point is created here so that a fresh named volume
# inherits this ownership (web and worker must run as the same uid).
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app \
    && mkdir -p /data/media \
    && chown -R 10001:10001 /data

WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /app /app
COPY docker /app/docker

USER 10001
VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=60s --retries=3 \
    CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/healthz', timeout=3)"]

# `sh` runs the script, so the file mode and Windows checkouts do not matter.
ENTRYPOINT ["sh", "/app/docker/entrypoint-web.sh"]
