"""Unsubscribe route (contract section 2.1, WP-016)."""

from django.urls import path

from incident_reporting.notifications import views

app_name = "notifications"

urlpatterns = [
    path("unsubscribe/<token:token>", views.unsubscribe, name="unsubscribe"),
]
