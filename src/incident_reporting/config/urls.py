"""Root URL map: every app's routes (contract section 2) and the error handlers.

There is no Django admin, no media route and no debug toolbar (SR-074).
"""

from django.urls import include, path

handler400 = "incident_reporting.core.views.bad_request"
handler403 = "incident_reporting.core.views.permission_denied"
handler404 = "incident_reporting.core.views.page_not_found"
handler500 = "incident_reporting.core.views.server_error"

urlpatterns = [
    path("", include("incident_reporting.core.urls")),
    path("", include("incident_reporting.pages.urls")),
    path("", include("incident_reporting.wizard.urls")),
    path("", include("incident_reporting.browse.urls")),
    path("", include("incident_reporting.photos.urls")),
    path("", include("incident_reporting.notifications.urls")),
    path("", include("incident_reporting.staff.urls")),
    path("", include("incident_reporting.moderation.urls")),
    path("", include("incident_reporting.retention.urls")),
    path("", include("incident_reporting.catalog.urls")),
    path("", include("incident_reporting.reports.urls")),
    path("", include("incident_reporting.demo.urls")),
]
