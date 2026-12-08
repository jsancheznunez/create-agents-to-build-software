from __future__ import annotations

import logging

from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = "incident_reporting.core"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self) -> None:
        from incident_reporting.core import converters

        converters.register_all()
        # Route warnings through the scrubbing handler (SR-120).
        logging.captureWarnings(True)
