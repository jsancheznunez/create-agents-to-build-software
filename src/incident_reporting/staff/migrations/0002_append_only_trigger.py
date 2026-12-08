"""Append-only trigger on ``staff_account_events`` (SR-142, DBREV correction 1)."""

from django.db import migrations

from incident_reporting.core.triggers import create_append_only, drop_append_only

TABLE = "staff_account_events"


def create(apps, schema_editor):  # type: ignore[no-untyped-def]
    create_append_only(schema_editor, TABLE)


def drop(apps, schema_editor):  # type: ignore[no-untyped-def]
    drop_append_only(schema_editor, TABLE)


class Migration(migrations.Migration):
    dependencies = [("staff", "0001_initial")]

    operations = [migrations.RunPython(create, drop)]
