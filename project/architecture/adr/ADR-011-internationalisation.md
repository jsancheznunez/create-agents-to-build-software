---
id: ADR-011
title: Internationalisation with gettext catalogues per app and per-language database rows
status: PROPOSED
owner: software-architect
updated: 2026-12-08
links: [ARCH-001, ADR-002, ADR-006, STORY-004, STORY-017, STORY-032, STORY-033, REQ-140, REQ-141, REQ-142, REQ-143, REQ-144, AS-09]
---
# ADR-011: Internationalisation with gettext catalogues per app and per-language database rows

Approval type: team decision within ADR-001 (no new dependency). PROPOSED with the design package.

## Context

- The public interface is complete in English and Spanish; staff pages are English only (REQ-140, AS-09).
- First visit follows the browser language; the switch is kept for later pages and visits; switching mid-report keeps the input (STORY-017 AC1-AC3).
- A missing Spanish string shows English, never a raw key, and the gap is logged (STORY-017 AC5).
- Adding Haitian Creole needs only translation files and a configuration entry (REQ-143).
- Category names, hints and configurable texts are stored per language (REQ-144).
- ui-spec section 6 identifies every string by a key (for example `shell.emergency.line1`).
- Several work packages run in parallel; they must not edit the same catalogue file at the same time.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| A Django gettext: English source strings as msgids, ui-spec key as the message context (`pgettext`), one catalogue per app; `LocaleMiddleware` with the language cookie, then `Accept-Language`; no URL prefix; DB rows per language for categories and site texts | Standard tooling (`makemessages`, `compilemessages`). Untranslated entries fall back to English automatically. Per-app catalogues avoid file clashes | Msgids repeat the English text (ui-spec keys only as context) |
| B ui-spec keys as msgids | Short ids | A missing translation would show the raw key, breaking STORY-017 AC5, unless an English catalogue is always complete too |
| C `i18n_patterns` URL prefixes (`/es/...`) | Shareable language-specific URLs | Changes every route. The switch mid-report becomes a redirect between URL trees |
| D `django-modeltranslation` for DB fields | Less code for translated models | New dependency (M3) for 2 small tables |

## Decision

We will use **option A**.

| Topic | Rule |
|---|---|
| Strings | Templates: `{% translate "Call 911" context "shell.emergency.button" %}` / `{% blocktranslate context "..." %}`. Python: `pgettext_lazy("where.outside", "This location is outside ...")`. The context is the ui-spec key, so translators and QA can trace every string |
| Catalogues | `<app>/locale/es/LC_MESSAGES/django.po` for each public-facing app (`core`, `reports`, `wizard`, `pages`, `browse`, `notifications`). `photos` raises typed errors with the file name, and `wizard` turns them into translated messages, so `photos` needs no catalogue. Staff apps have no Spanish catalogue. Spanish entries carry the translator comment `draft: needs native review` (REQ-141). They are **not** marked `fuzzy`, because fuzzy entries are not compiled and would show English |
| Language choice | `LANGUAGES` built from the `APP_LANGUAGES` env value (default `en:English,es:Español`). Unknown codes get their name from the env value through `EXTRA_LANG_INFO`, so `ht:Kreyòl ayisyen` needs no code change (REQ-143) |
| Detection | `LocaleMiddleware`: language cookie first, then `Accept-Language`, then `en`. `/staff/*` is forced to `en` (ADR-005) |
| Switch | Outside the report flow: Django's `set_language` (POST, `next` checked with `url_has_allowed_host_and_scheme`). Inside the flow: a submit button in the step form that saves the draft first (ADR-006) |
| `<html lang>` | From the active language. Reporter-written text is not marked (BR-08) |
| DB text | `category_translations` and `site_texts` rows per language. Selectors return the requested language, then `en`, then a built-in gettext default for the safety texts, so the 911 text is never empty |
| Dates and numbers | `USE_TZ=True`, stored in UTC, shown in `America/New_York` with "ET". `FORMAT_MODULE_PATH = "incident_reporting.core.formats"` with `en` ("Dec 6, 2026, 3:45 PM ET") and `es` ("6 dic 2026, 15:45 ET") per ui-spec section 5 |
| JavaScript text | Passed from templates in `data-*` attributes (already translated). No JS catalogue |
| Emails | Rendered with `translation.override(report.language)` |
| Gap logging | Management command `check_translations` (WP-001) reports every untranslated or empty msgstr for each non-English language, and exits with code 1 in CI. The `web` start-up runs it in warning mode, so gaps are logged (STORY-017 AC5). The test `tests/integration/test_i18n_coverage.py` fails on any Spanish gap in a public app |

## Consequences

- Positive: standard, well-known tooling; English fallback by construction; parallel work packages edit different catalogue files.
- Negative: changing English wording changes the msgid, so the Spanish entry must be updated too. The coverage test catches this.
- Negative: the `gettext` binaries are needed in the build stage for `compilemessages` (devops-engineer, WP-004).
- Follow-up: catalogues of the same app are edited by its work packages one after another, never in parallel (`work-packages.md` section 6).
