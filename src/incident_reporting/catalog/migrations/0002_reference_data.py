"""Reference data: 12 categories (EN/ES), default site texts, the settings row (data-model 7).

Idempotent by natural key, so a re-run never overwrites an administrator's edit. The reverse
function deletes by natural key so ``migrate`` to zero works.
"""

from django.db import migrations

from incident_reporting.catalog import reference_data


def load(apps, schema_editor):  # type: ignore[no-untyped-def]
    reference_data.apply(
        apps.get_model("catalog", "Category"),
        apps.get_model("catalog", "CategoryTranslation"),
        apps.get_model("catalog", "SiteTextEntry"),
        apps.get_model("catalog", "AppSettings"),
    )


def unload(apps, schema_editor):  # type: ignore[no-untyped-def]
    reference_data.remove(
        apps.get_model("catalog", "Category"),
        apps.get_model("catalog", "CategoryTranslation"),
        apps.get_model("catalog", "SiteTextEntry"),
        apps.get_model("catalog", "AppSettings"),
    )


class Migration(migrations.Migration):
    dependencies = [("catalog", "0001_initial")]

    operations = [migrations.RunPython(load, unload)]
