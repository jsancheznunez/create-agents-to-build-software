"""Append-only triggers on ``report_events`` and ``report_internal_notes`` (SR-142)."""

from django.db import migrations

from incident_reporting.core.triggers import create_append_only, drop_append_only

TABLES = ("report_events", "report_internal_notes")


def create(apps, schema_editor):  # type: ignore[no-untyped-def]
    for table in TABLES:
        create_append_only(schema_editor, table)


def drop(apps, schema_editor):  # type: ignore[no-untyped-def]
    for table in TABLES:
        drop_append_only(schema_editor, table)


class Migration(migrations.Migration):
    dependencies = [("reports", "0001_initial")]

    operations = [migrations.RunPython(create, drop)]
