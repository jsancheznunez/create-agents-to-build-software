"""Browse routes and the public map-points API (contract sections 2.1 and 6)."""

from django.urls import path

from incident_reporting.browse import api, views

app_name = "browse"

urlpatterns = [
    path("reports", views.report_list, name="list"),
    path("reports/<public_id:public_id>", views.report_detail, name="report"),
    path("api/v1/public/map-points", api.map_points, name="map_points"),
]
