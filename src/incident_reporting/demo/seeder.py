"""Seed the fictional demo dataset through the real services (WP-015, STORY-035, ADR-004).

Reports are submitted with ``submit_report`` and published or rejected with the moderation
services, all with an injected clock. WP-013 (status changes) is not built, so the later statuses
(IN_PROGRESS, RESOLVED, CLOSED) are set here directly through the domain layer: the transition
table is checked, the row is updated by a conditional ``UPDATE`` and one audit event is written.

Idempotent by natural key: every report carries a fixed submission token, so a second run finds the
report again and does nothing. Passwords are read from ``DATA_DIR/demo-credentials.txt`` and are
never printed or logged.
"""

from __future__ import annotations

import logging
import random
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from incident_reporting import bootstrap
from incident_reporting.catalog.selectors import retention_months
from incident_reporting.demo import dataset, images
from incident_reporting.photos.models import Photo, PhotoDecision
from incident_reporting.photos.services import StagedPhoto, process_image_bytes
from incident_reporting.reports.domain import lifecycle
from incident_reporting.reports.domain.enums import (
    ClosureReason,
    ReportEventType,
    ReportStatus,
)
from incident_reporting.reports.models import Report
from incident_reporting.reports.services.events import Actor, Expected, record_event
from incident_reporting.reports.services.moderation import (
    approve_report,
    decide_photo,
    reject_report,
)
from incident_reporting.reports.services.retention import cutoff_for
from incident_reporting.reports.services.submission import (
    SubmissionData,
    submit_report,
    token_hash,
)
from incident_reporting.staff.models import StaffRole, StaffUser
from incident_reporting.staff.services import accounts

logger = logging.getLogger(__name__)

SOURCE_TAG = "seed_demo"
FIRST_STEP_MAX = timedelta(days=2)
Say = Callable[[str], None]


class SeedError(Exception):
    """The seed cannot run (missing credentials, no moderator)."""


@dataclass
class SeedResult:
    created: int = 0
    existing: int = 0
    accounts_created: int = 0
    by_status: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class DemoStaff:
    admin: StaffUser
    moderators: tuple[StaffUser, ...]


def ensure_staff(data_dir: Path, *, now: datetime) -> tuple[DemoStaff, int]:
    """Create the demo accounts from the generated credentials. Returns them and the new count."""
    credentials = bootstrap.read_demo_credentials(data_dir)
    if not credentials:
        raise SeedError(
            f"{bootstrap.CREDENTIALS_FILE_NAME} was not found in {data_dir}. "
            "Run `python -m incident_reporting.bootstrap` first."
        )
    created = 0
    admin: StaffUser | None = None
    moderators: list[StaffUser] = []
    for number, credential in enumerate(credentials, start=1):
        role = StaffRole(credential.role)
        user = StaffUser.objects.filter(email__iexact=credential.email).first()
        if user is None:
            label = "Administrator" if role == StaffRole.ADMIN else f"Moderator {number - 1}"
            account_id = accounts.create_account(
                f"Demo {label}",
                credential.email,
                role,
                credential.password,
                None,
                now=now,
                source=SOURCE_TAG,
            )
            user = StaffUser.objects.get(pk=account_id)
            created += 1
            logger.info(
                "demo_account_created", extra={"event": "demo_account_created", "staff_id": user.pk}
            )
        if role == StaffRole.ADMIN and admin is None:
            admin = user
        elif role == StaffRole.MODERATOR:
            moderators.append(user)
    if admin is None or not moderators:
        raise SeedError("the demo credentials need one administrator and at least one moderator")
    return DemoStaff(admin, tuple(moderators)), created


def _submitted_at(item: dataset.PlannedReport, now: datetime, cutoff: datetime) -> datetime:
    if item.at_cutoff is not None:
        return cutoff + item.at_cutoff
    if item.older_than_cutoff is not None:
        return cutoff - item.older_than_cutoff
    return now - item.age


def _step_times(submitted_at: datetime, now: datetime, steps: int) -> list[datetime]:
    """``steps`` increasing moments after the submission and before ``now``."""
    gap = min((now - submitted_at) / (steps + 1), FIRST_STEP_MAX)
    return [submitted_at + gap * number for number in range(1, steps + 1)]


def _change_status(
    report_id: int,
    actor: Actor,
    from_status: ReportStatus,
    to_status: ReportStatus,
    moment: datetime,
    *,
    closure_reason: ClosureReason | None = None,
    public_note: str | None = None,
) -> None:
    """Move an APPROVED or IN_PROGRESS report on (the work of WP-013, done here directly)."""
    lifecycle.check_transition(from_status, to_status)
    with transaction.atomic():
        updated = Report.objects.filter(pk=report_id, status=from_status).update(
            status=to_status,
            closure_reason=closure_reason,
            status_changed_at=moment,
            updated_at=moment,
        )
        if not updated:
            raise SeedError("a report changed while it was being seeded")
        record_event(
            report_id,
            event_type=ReportEventType.STATUS_CHANGED,
            actor=actor,
            now=moment,
            from_status=from_status,
            to_status=to_status,
            reason_code=closure_reason.value if closure_reason else None,
            public_note=public_note,
        )


def _stage_photos(item: dataset.PlannedReport) -> list[StagedPhoto]:
    return [
        process_image_bytes(images.demo_photo_bytes(int(item.key[-3:] or 0) + n), f"demo-{n}.png")
        if item.key[-3:].isdigit()
        else process_image_bytes(images.demo_photo_bytes(n), f"demo-{n}.png")
        for n in range(item.photo_count)
    ]


def _publish(report: Report, actor: Actor, moment: datetime) -> None:
    for photo_id in Photo.objects.filter(report_id=report.pk).values_list("id", flat=True):
        decide_photo(report.pk, photo_id, PhotoDecision.APPROVED, actor, now=moment)
    approve_report(
        report.pk, actor, Expected(ReportStatus.SUBMITTED, report.status_changed_at), now=moment
    )


def _advance(
    item: dataset.PlannedReport, report: Report, actor: Actor, times: list[datetime]
) -> None:
    """Take a freshly published report to its final status."""
    target = item.target
    if target == ReportStatus.IN_PROGRESS:
        _change_status(report.pk, actor, ReportStatus.APPROVED, ReportStatus.IN_PROGRESS, times[1])
    elif target == ReportStatus.RESOLVED:
        _change_status(report.pk, actor, ReportStatus.APPROVED, ReportStatus.IN_PROGRESS, times[1])
        _change_status(report.pk, actor, ReportStatus.IN_PROGRESS, ReportStatus.RESOLVED, times[2])
    elif target == ReportStatus.CLOSED:
        _change_status(
            report.pk,
            actor,
            ReportStatus.APPROVED,
            ReportStatus.CLOSED,
            times[1],
            closure_reason=item.closure_reason,
            public_note=item.public_note,
        )


def seed_report(
    item: dataset.PlannedReport,
    actor: Actor,
    *,
    now: datetime,
    cutoff: datetime,
    references: dict[str, str],
) -> bool:
    """Create one report and move it to its target status. False when it already existed."""
    existing = (
        Report.objects.filter(submission_token_hash=token_hash(item.token))
        .values_list("reference", flat=True)
        .first()
    )
    if existing:
        references[item.key] = existing
        return False
    submitted_at = _submitted_at(item, now, cutoff)
    times = _step_times(submitted_at, now, 3)
    data = SubmissionData(
        category_code=item.category_code,
        description=item.description,
        location_text=item.location_text,
        lat=item.lat,
        lng=item.lng,
        noticed_on=None,
        language=item.language,
        reporter_email=item.reporter_email,
    )
    with transaction.atomic():
        result = submit_report(data, _stage_photos(item), item.token, now=submitted_at)
        references[item.key] = result.reference
        report = Report.objects.get(reference=result.reference)
        if item.target == ReportStatus.REJECTED and item.rejection_reason is not None:
            duplicate = references.get(item.duplicate_of_key or "")
            reject_report(
                report.pk,
                actor,
                Expected(ReportStatus.SUBMITTED, report.status_changed_at),
                item.rejection_reason,
                duplicate_reference=duplicate,
                now=times[0],
            )
        elif item.target != ReportStatus.SUBMITTED:
            _publish(report, actor, times[0])
            _advance(item, report, actor, times)
    return True


def seed(
    *,
    if_empty: bool = False,
    perf: int = 0,
    include_expired: bool = False,
    now: datetime | None = None,
    say: Say = lambda _text: None,
) -> SeedResult:
    """Seed accounts and reports. A no-op with ``if_empty`` when any report exists."""
    result = SeedResult()
    if if_empty and Report.objects.exists():
        say("seed_demo: reports already exist, nothing to do")
        return result
    moment = now or timezone.now()
    staff, result.accounts_created = ensure_staff(Path(settings.DATA_DIR), now=moment)
    cutoff = cutoff_for(moment, retention_months())
    plan = dataset.build_plan(
        include_expired=include_expired, email_updates=bool(settings.FEATURE_EMAIL_UPDATES)
    )
    references: dict[str, str] = {}
    for number, item in enumerate(plan):
        actor = Actor.staff(staff.moderators[number % len(staff.moderators)])
        if seed_report(item, actor, now=moment, cutoff=cutoff, references=references):
            result.created += 1
            result.by_status[item.target.value] = result.by_status.get(item.target.value, 0) + 1
        else:
            result.existing += 1
    if perf > 0:
        _seed_perf(perf, Actor.staff(staff.moderators[0]), moment, cutoff, result)
    return result


def _seed_perf(
    count: int, actor: Actor, now: datetime, cutoff: datetime, result: SeedResult
) -> None:
    """``count`` more published reports in one outer transaction, so it finishes in seconds."""
    rng = random.Random(dataset.CONTENT_SEED + 1)  # noqa: S311 - demo content, not a secret
    references: dict[str, str] = {}
    with transaction.atomic():
        for number in range(count):
            item = dataset.perf_report(number, rng)
            if seed_report(item, actor, now=now, cutoff=cutoff, references=references):
                result.created += 1
                key = item.target.value
                result.by_status[key] = result.by_status.get(key, 0) + 1
            else:
                result.existing += 1
