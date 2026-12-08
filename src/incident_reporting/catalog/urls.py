"""Admin routes for categories and settings (contract section 2.2, SHOULD packages)."""

from django.urls import path

from incident_reporting.catalog import views_admin, views_settings

app_name = "catalog"

urlpatterns = [
    path("staff/settings/texts", views_settings.save_texts, name="save_texts"),
    path(
        "staff/settings/retention-period",
        views_settings.save_retention_period,
        name="save_retention_period",
    ),
    path("staff/categories", views_admin.category_list, name="categories"),
    path("staff/categories/new", views_admin.category_create, name="category_new"),
    path("staff/categories/<int:id>", views_admin.category_edit, name="category_edit"),
    path(
        "staff/categories/<int:id>/deactivate",
        views_admin.category_deactivate,
        name="category_deactivate",
    ),
    path(
        "staff/categories/<int:id>/activate",
        views_admin.category_activate,
        name="category_activate",
    ),
]
