"""The route table of contract section 2: every route resolves to its documented view."""

from __future__ import annotations

import pytest
from django.urls import resolve, reverse

from tests.integration.core.urlwalk import iter_routes

PK = {"id": 1}
PHOTO = {"photo_public_id": "A" * 22}
TOKEN = {"token": "0123456789abcdef0123456789abcdef"}
PUBLIC = {"public_id": "23456789AB"}

# (URL name, reverse kwargs, path, dotted view)
ROUTES: list[tuple[str, dict[str, object], str, str]] = [
    ("pages:home", {}, "/", "incident_reporting.pages.views.home"),
    ("pages:about", {}, "/about", "incident_reporting.pages.views.about"),
    ("pages:privacy", {}, "/privacy", "incident_reporting.pages.views.privacy"),
    ("pages:lookup", {}, "/lookup", "incident_reporting.pages.views_lookup.lookup"),
    ("wizard:start", {}, "/report", "incident_reporting.wizard.views_start.start"),
    ("wizard:check", {}, "/report/check", "incident_reporting.wizard.views_start.check"),
    ("wizard:call_911", {}, "/report/call-911", "incident_reporting.wizard.views_start.call_911"),
    ("wizard:where", {}, "/report/where", "incident_reporting.wizard.views_where.where"),
    ("wizard:cancel", {}, "/report/cancel", "incident_reporting.wizard.views_start.cancel"),
    ("wizard:details", {}, "/report/details", "incident_reporting.wizard.views_details.details"),
    ("wizard:review", {}, "/report/review", "incident_reporting.wizard.views_review.review"),
    ("wizard:submit", {}, "/report/submit", "incident_reporting.wizard.views_review.submit"),
    ("wizard:done", {}, "/report/done", "incident_reporting.wizard.views_review.done"),
    ("wizard:draft_thumb", TOKEN, "/report/photos/" + TOKEN["token"], "incident_reporting.wizard.views_details.draft_thumbnail"),
    ("browse:list", {}, "/reports", "incident_reporting.browse.views.report_list"),
    ("browse:report", PUBLIC, "/reports/23456789AB", "incident_reporting.browse.views.report_detail"),
    ("browse:map_points", {}, "/api/v1/public/map-points", "incident_reporting.browse.api.map_points"),
    ("photos:public", PHOTO, "/photos/" + "A" * 22, "incident_reporting.photos.views.public_photo"),
    ("photos:public_thumb", PHOTO, "/photos/" + "A" * 22 + "/thumb", "incident_reporting.photos.views.public_thumb"),
    ("set_language", {}, "/i18n/setlang", "django.views.i18n.set_language"),
    ("notifications:unsubscribe", TOKEN, "/unsubscribe/" + TOKEN["token"], "incident_reporting.notifications.views.unsubscribe"),
    ("staff:home", {}, "/staff/", "incident_reporting.staff.views_auth.staff_home"),
    ("staff:sign_in", {}, "/staff/sign-in", "incident_reporting.staff.views_auth.sign_in"),
    ("staff:sign_out", {}, "/staff/sign-out", "incident_reporting.staff.views_auth.sign_out"),
    ("staff:extend", {}, "/staff/session/extend", "incident_reporting.staff.views_auth.extend_session"),
    ("staff:password", {}, "/staff/password", "incident_reporting.staff.views_accounts.change_password"),
    ("staff:accounts", {}, "/staff/accounts", "incident_reporting.staff.views_accounts.account_list"),
    ("staff:account_new", {}, "/staff/accounts/new", "incident_reporting.staff.views_accounts.account_create"),
    ("staff:account_edit", PK, "/staff/accounts/1", "incident_reporting.staff.views_accounts.account_edit"),
    ("staff:account_deactivate", PK, "/staff/accounts/1/deactivate", "incident_reporting.staff.views_accounts.account_deactivate"),
    ("staff:account_reactivate", PK, "/staff/accounts/1/reactivate", "incident_reporting.staff.views_accounts.account_reactivate"),
    ("moderation:queue", {}, "/staff/queue", "incident_reporting.moderation.views_queue.queue"),
    ("moderation:report", PK, "/staff/reports/1", "incident_reporting.moderation.views_detail.report_detail"),
    ("moderation:approve", PK, "/staff/reports/1/approve", "incident_reporting.moderation.views_review.approve"),
    ("moderation:reject", PK, "/staff/reports/1/reject", "incident_reporting.moderation.views_review.reject"),
    ("moderation:photo_decision", {"id": 1, "photo_id": 2}, "/staff/reports/1/photos/2/decision", "incident_reporting.moderation.views_review.photo_decision"),
    ("photos:staff", {"photo_id": 2}, "/staff/photos/2", "incident_reporting.photos.views.staff_photo"),
    ("photos:staff_thumb", {"photo_id": 2}, "/staff/photos/2/thumb", "incident_reporting.photos.views.staff_thumb"),
    ("moderation:edit_description", PK, "/staff/reports/1/description", "incident_reporting.moderation.views_edit.edit_description"),
    ("moderation:edit_location_text", PK, "/staff/reports/1/location-text", "incident_reporting.moderation.views_edit.edit_location_text"),
    ("moderation:change_category", PK, "/staff/reports/1/category", "incident_reporting.moderation.views_edit.change_category"),
    ("moderation:set_location", PK, "/staff/reports/1/location", "incident_reporting.moderation.views_edit.set_location"),
    ("moderation:change_status", PK, "/staff/reports/1/status", "incident_reporting.moderation.views_status.change_status"),
    ("retention:settings", {}, "/staff/settings", "incident_reporting.retention.views.settings_page"),
    ("retention:run", {}, "/staff/settings/retention/run", "incident_reporting.retention.views.run_now"),
    ("moderation:all_reports", {}, "/staff/reports", "incident_reporting.moderation.views_search.all_reports"),
    ("moderation:assign", PK, "/staff/reports/1/assign", "incident_reporting.moderation.views_teamwork.assign"),
    ("moderation:add_note", PK, "/staff/reports/1/notes", "incident_reporting.moderation.views_teamwork.add_note"),
    ("moderation:reopen", PK, "/staff/reports/1/reopen", "incident_reporting.moderation.views_teamwork.reopen"),
    ("moderation:reverse_rejection", PK, "/staff/reports/1/reverse-rejection", "incident_reporting.moderation.views_teamwork.reverse_rejection"),
    ("catalog:save_texts", {}, "/staff/settings/texts", "incident_reporting.catalog.views_settings.save_texts"),
    ("catalog:save_retention_period", {}, "/staff/settings/retention-period", "incident_reporting.catalog.views_settings.save_retention_period"),
    ("catalog:categories", {}, "/staff/categories", "incident_reporting.catalog.views_admin.category_list"),
    ("catalog:category_new", {}, "/staff/categories/new", "incident_reporting.catalog.views_admin.category_create"),
    ("catalog:category_edit", PK, "/staff/categories/1", "incident_reporting.catalog.views_admin.category_edit"),
    ("catalog:category_deactivate", PK, "/staff/categories/1/deactivate", "incident_reporting.catalog.views_admin.category_deactivate"),
    ("catalog:category_activate", PK, "/staff/categories/1/activate", "incident_reporting.catalog.views_admin.category_activate"),
    ("moderation:export_csv", {}, "/staff/export.csv", "incident_reporting.moderation.views_export.export_csv"),
    ("healthz", {}, "/healthz", "incident_reporting.core.views.healthz"),
    ("readyz", {}, "/readyz", "incident_reporting.core.views.readyz"),
]  # fmt: skip


@pytest.mark.parametrize(("name", "kwargs", "path", "view"), ROUTES, ids=[r[0] for r in ROUTES])
def test_each_documented_route_resolves_to_its_view(
    name: str, kwargs: dict[str, object], path: str, view: str
) -> None:
    assert reverse(name, kwargs=kwargs) == path
    match = resolve(path)
    assert match.view_name == name
    assert f"{match.func.__module__}.{match.func.__name__}" == view


def test_the_resolver_has_no_route_outside_the_contract() -> None:
    documented = {name for name, *_ in ROUTES}
    actual = {route.view_name for route in iter_routes()}
    assert actual == documented


def test_the_contract_has_no_duplicate_names_or_paths() -> None:
    assert len({r[0] for r in ROUTES}) == len(ROUTES)
    assert len({r[2] for r in ROUTES}) == len(ROUTES)


def test_the_route_count_matches_contract_section_2() -> None:
    # 21 public (2.1) + 37 staff (2.2) + 2 system (2.3)
    assert len(ROUTES) == 60
