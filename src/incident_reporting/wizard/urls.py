"""Report wizard routes (contract section 2.1)."""

from django.urls import path

from incident_reporting.wizard import views_details, views_review, views_start, views_where

app_name = "wizard"

urlpatterns = [
    path("report", views_start.start, name="start"),
    path("report/check", views_start.check, name="check"),
    path("report/call-911", views_start.call_911, name="call_911"),
    path("report/where", views_where.where, name="where"),
    path("report/cancel", views_start.cancel, name="cancel"),
    path("report/details", views_details.details, name="details"),
    path("report/review", views_review.review, name="review"),
    path("report/submit", views_review.submit, name="submit"),
    path("report/done", views_review.done, name="done"),
    path("report/photos/<token:token>", views_details.draft_thumbnail, name="draft_thumb"),
]
