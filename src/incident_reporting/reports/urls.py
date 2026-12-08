"""The ``reports`` app has no routes of its own; its data is served through other apps."""

from django.urls import URLPattern, URLResolver

app_name = "reports"

urlpatterns: list[URLPattern | URLResolver] = []
