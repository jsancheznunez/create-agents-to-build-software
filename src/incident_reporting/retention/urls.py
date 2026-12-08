"""Retention settings routes (contract section 2.2)."""

from django.urls import path

from incident_reporting.retention import views

app_name = "retention"

urlpatterns = [
    path("staff/settings", views.settings_page, name="settings"),
    path("staff/settings/retention/run", views.run_now, name="run"),
]
