"""Domain signals. Services send them with ``transaction.on_commit`` so listeners (email,
ADR-014) never see a change that was rolled back.

``report_submitted`` kwargs: ``report_id``.
``report_status_changed`` kwargs: ``report_id``, ``from_status``, ``to_status``, ``public_note``.
"""

from __future__ import annotations

from django.dispatch import Signal

report_submitted = Signal()
report_status_changed = Signal()
