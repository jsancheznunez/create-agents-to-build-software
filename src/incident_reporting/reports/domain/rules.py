"""Business-rule constants shared by the services, forms and tests (contract 9.2)."""

from __future__ import annotations

from datetime import timedelta

DESCRIPTION_MIN = 10
DESCRIPTION_MAX = 2000
LOCATION_TEXT_MIN = 5
LOCATION_TEXT_MAX = 300
PUBLIC_NOTE_MAX = 500
INTERNAL_NOTE_MAX = 2000
EMAIL_MAX = 254
PHOTOS_MAX = 3
PHOTO_MAX_BYTES = 10 * 1024 * 1024
EXCERPT_CHARS = 140
LIST_PAGE_SIZE = 20
STAFF_PAGE_SIZE = 25

# 24 characters: satisfies the description (>= 10) and location text (>= 5) minimums.
REDACTED_PLACEHOLDER = "[removed by a moderator]"

# A draft older than this (from its creation, whatever the session's sliding expiry) is discarded.
DRAFT_MAX_AGE = timedelta(hours=24)
