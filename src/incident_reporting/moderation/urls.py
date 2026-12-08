"""Moderation routes (contract section 2.2)."""

from django.urls import path

from incident_reporting.moderation import (
    views_detail,
    views_edit,
    views_export,
    views_queue,
    views_review,
    views_search,
    views_status,
    views_teamwork,
)

app_name = "moderation"

urlpatterns = [
    path("staff/queue", views_queue.queue, name="queue"),
    path("staff/reports", views_search.all_reports, name="all_reports"),
    path("staff/reports/<int:id>", views_detail.report_detail, name="report"),
    path("staff/reports/<int:id>/approve", views_review.approve, name="approve"),
    path("staff/reports/<int:id>/reject", views_review.reject, name="reject"),
    path(
        "staff/reports/<int:id>/photos/<int:photo_id>/decision",
        views_review.photo_decision,
        name="photo_decision",
    ),
    path(
        "staff/reports/<int:id>/description", views_edit.edit_description, name="edit_description"
    ),
    path(
        "staff/reports/<int:id>/location-text",
        views_edit.edit_location_text,
        name="edit_location_text",
    ),
    path("staff/reports/<int:id>/category", views_edit.change_category, name="change_category"),
    path("staff/reports/<int:id>/location", views_edit.set_location, name="set_location"),
    path("staff/reports/<int:id>/status", views_status.change_status, name="change_status"),
    path("staff/reports/<int:id>/assign", views_teamwork.assign, name="assign"),
    path("staff/reports/<int:id>/notes", views_teamwork.add_note, name="add_note"),
    path("staff/reports/<int:id>/reopen", views_teamwork.reopen, name="reopen"),
    path(
        "staff/reports/<int:id>/reverse-rejection",
        views_teamwork.reverse_rejection,
        name="reverse_rejection",
    ),
    path("staff/export.csv", views_export.export_csv, name="export_csv"),
]
