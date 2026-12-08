"""WSGI entry point (gunicorn ``incident_reporting.config.wsgi:application``)."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "incident_reporting.config.settings")

application = get_wsgi_application()


def _run_startup_guards() -> None:
    from django.conf import settings

    from incident_reporting.staff.guards import assert_no_active_demo_accounts

    if not settings.DEMO_MODE:
        assert_no_active_demo_accounts()


_run_startup_guards()
