"""Plain ``AppConfig``. WP-016 is the one package that may edit this file (to connect signals)."""

from django.apps import AppConfig


class NotificationsConfig(AppConfig):
    name = "incident_reporting.notifications"
    default_auto_field = "django.db.models.BigAutoField"
