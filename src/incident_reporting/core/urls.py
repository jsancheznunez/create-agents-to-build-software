"""System routes: health checks and the language switch (contract sections 2.1 and 2.3)."""

from django.urls import path
from django.views.i18n import set_language

from incident_reporting.core import views

urlpatterns = [
    path("healthz", views.healthz, name="healthz"),
    path("readyz", views.readyz, name="readyz"),
    path("i18n/setlang", set_language, name="set_language"),
]
