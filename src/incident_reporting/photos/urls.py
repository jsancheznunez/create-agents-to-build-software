"""Public and staff photo routes (contract sections 2.1, 2.2 and 7.2)."""

from django.urls import path

from incident_reporting.photos import views

app_name = "photos"

urlpatterns = [
    path("photos/<photo_public_id:photo_public_id>", views.public_photo, name="public"),
    path("photos/<photo_public_id:photo_public_id>/thumb", views.public_thumb, name="public_thumb"),
    path("staff/photos/<int:photo_id>", views.staff_photo, name="staff"),
    path("staff/photos/<int:photo_id>/thumb", views.staff_thumb, name="staff_thumb"),
]
