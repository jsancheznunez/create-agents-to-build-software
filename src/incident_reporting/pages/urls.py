"""Home, About, Privacy and Lookup routes (contract section 2.1)."""

from django.urls import path

from incident_reporting.pages import views, views_lookup

app_name = "pages"

urlpatterns = [
    path("", views.home, name="home"),
    path("about", views.about, name="about"),
    path("privacy", views.privacy, name="privacy"),
    path("lookup", views_lookup.lookup, name="lookup"),
]
