from django.apps import AppConfig


class StaffConfig(AppConfig):
    name = "incident_reporting.staff"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self) -> None:
        # Connects the receiver that stamps every staff session with its two clocks (SR-053).
        from incident_reporting.staff.services import auth  # noqa: F401
