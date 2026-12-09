"""The fictional demo dataset as pure data (WP-015, STORY-035).

Nothing here touches the database. Every text is invented, every point is a public landmark or
neighbourhood centre inside Miami-Dade County (never a real home address), and every reporter email
is on the reserved ``example.org`` domain. The plan is built from a fixed random seed, so two runs
produce the same content. References and public ids are not part of it: the services draw them from
``secrets``.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal

from incident_reporting.reports.domain.enums import (
    ClosureReason,
    RejectionReason,
    ReportStatus,
)

CONTENT_SEED = 20261208
REPORT_COUNT = 40
RECENT_MAX_AGE_DAYS = 240
OLD_REPORT_OFFSET = timedelta(days=10)  # cutoff + 10 days: about 11 months 20 days (DBREV S-1)
EXPIRED_EXTRA_DAYS = (15, 45, 90)  # --include-expired: this many days older than the cutoff
JITTER_DEGREES = 0.0004  # about 40 m: the points stay on the landmark's street block
TOKEN_PREFIX = "seed-demo"  # noqa: S105 - an idempotency key prefix, not a password

# (name, latitude, longitude). Public landmarks and neighbourhood centres, all inside the county.
LANDMARKS: tuple[tuple[str, str, str], ...] = (
    ("Downtown Miami", "25.7617", "-80.1918"),
    ("Bayfront Park", "25.7745", "-80.1860"),
    ("Wynwood", "25.8005", "-80.1994"),
    ("Little Havana", "25.7650", "-80.2190"),
    ("Coral Gables", "25.7215", "-80.2684"),
    ("Coconut Grove", "25.7270", "-80.2430"),
    ("Lincoln Road, Miami Beach", "25.7907", "-80.1396"),
    ("Hialeah", "25.8576", "-80.2781"),
    ("Homestead", "25.4687", "-80.4776"),
    ("Kendall", "25.6793", "-80.3173"),
    ("Doral", "25.8195", "-80.3553"),
    ("Aventura", "25.9565", "-80.1392"),
    ("Key Biscayne", "25.6932", "-80.1627"),
    ("Little River", "25.8330", "-80.1900"),
    ("Miami Gardens", "25.9420", "-80.2456"),
    ("Cutler Bay", "25.5808", "-80.3468"),
    ("Pinecrest", "25.6667", "-80.3081"),
    ("North Miami", "25.8901", "-80.1867"),
)

# category code -> (English description, Spanish description). Order follows the 12 categories.
DESCRIPTIONS: dict[str, tuple[str, str]] = {
    "pothole": (
        "A deep pothole in the right lane is damaging tires. It has grown since last week.",
        "Hay un bache profundo en el carril derecho que daña los neumáticos. Ha crecido desde la "
        "semana pasada.",
    ),
    "streetlight": (
        "The streetlight at the corner has been dark for several nights and the crossing feels "
        "unsafe.",
        "El alumbrado de la esquina lleva varias noches apagado y el cruce se siente inseguro.",
    ),
    "sidewalk": (
        "A raised sidewalk slab is a trip hazard for people with strollers and wheelchairs.",
        "Una losa elevada de la acera es un peligro de tropiezo para cochecitos y sillas de "
        "ruedas.",
    ),
    "flooding": (
        "The storm drain is blocked and water stays on the street for hours after every rain.",
        "El desagüe pluvial está bloqueado y el agua se queda en la calle durante horas después "
        "de llover.",
    ),
    "dumping": (
        "Bags of trash and an old mattress were left next to the fence beside the empty lot.",
        "Dejaron bolsas de basura y un colchón viejo junto a la cerca del terreno vacío.",
    ),
    "missed_pickup": (
        "The bulky waste pile has been at the curb for two weeks and nobody has collected it.",
        "El montón de desechos voluminosos lleva dos semanas en la acera y nadie lo ha recogido.",
    ),
    "fallen_tree": (
        "A large branch fell across the sidewalk after the wind and is partly blocking the path.",
        "Una rama grande cayó sobre la acera con el viento y bloquea parte del camino.",
    ),
    "abandoned_vehicle": (
        "A car with flat tires and no plates has been parked on this street for many weeks.",
        "Un auto con las llantas ponchadas y sin placas lleva muchas semanas estacionado en esta "
        "calle.",
    ),
    "overgrown_lot": (
        "The grass on this empty property is higher than the fence and is hiding trash.",
        "La hierba de esta propiedad vacía es más alta que la cerca y esconde basura.",
    ),
    "mosquitoes": (
        "Green standing water has collected in an old pool and there are many mosquitoes at dusk.",
        "Se ha acumulado agua verde y estancada en una piscina vieja y hay muchos mosquitos al "
        "atardecer.",
    ),
    "animal": (
        "A pack of stray dogs keeps gathering near the park entrance in the early morning.",
        "Una jauría de perros callejeros se reúne cada madrugada cerca de la entrada del parque.",
    ),
    "other": (
        "The bench at the bus stop is broken and the shelter roof is missing a panel.",
        "La banca de la parada de autobús está rota y al techo del refugio le falta un panel.",
    ),
}


@dataclass(frozen=True, slots=True)
class PlannedReport:
    """One fictional report and where it should end up."""

    key: str
    category_code: str
    description: str
    location_text: str
    lat: Decimal
    lng: Decimal
    language: str
    age: timedelta  # how long before ``now`` it was submitted (unless a cutoff offset is set)
    target: ReportStatus
    photo_count: int
    reporter_email: str | None = None
    rejection_reason: RejectionReason | None = None
    closure_reason: ClosureReason | None = None
    duplicate_of_key: str | None = None
    public_note: str | None = None
    at_cutoff: timedelta | None = None  # when set: submitted at ``cutoff + at_cutoff``
    older_than_cutoff: timedelta | None = None  # when set: submitted at ``cutoff - this``

    @property
    def token(self) -> str:
        return f"{TOKEN_PREFIX}-{self.key}"


S = ReportStatus
# The status each of the 40 slots ends in, with the rejection or closure reason where one applies.
_STATUS_PLAN: tuple[tuple[ReportStatus, RejectionReason | ClosureReason | None], ...] = (
    *[(S.SUBMITTED, None)] * 8,
    (S.REJECTED, RejectionReason.SPAM),
    (S.REJECTED, RejectionReason.PRIVATE_MATTER),
    *[(S.APPROVED, None)] * 13,
    (S.REJECTED, RejectionReason.DUPLICATE),
    # the duplicate comes after the approved ones, so it can point at a published original
    *[(S.IN_PROGRESS, None)] * 6,
    *[(S.RESOLVED, None)] * 6,
    (S.CLOSED, ClosureReason.USE_OFFICIAL_CHANNEL),
    (S.CLOSED, ClosureReason.USE_OFFICIAL_CHANNEL),
    (S.CLOSED, ClosureReason.NOT_VERIFIED),
    (S.CLOSED, ClosureReason.NO_LONGER_RELEVANT),
)
_OFFICIAL_NOTE = "Please report this to the County through 311 so it reaches the right crew."


def _point(rng: random.Random, landmark: tuple[str, str, str]) -> tuple[Decimal, Decimal]:
    lat = Decimal(landmark[1]) + Decimal(str(round(rng.uniform(-1, 1) * JITTER_DEGREES, 6)))
    lng = Decimal(landmark[2]) + Decimal(str(round(rng.uniform(-1, 1) * JITTER_DEGREES, 6)))
    return lat.quantize(Decimal("0.000001")), lng.quantize(Decimal("0.000001"))


def build_plan(
    *, include_expired: bool = False, email_updates: bool = False
) -> list[PlannedReport]:
    """The ordered list of reports to create. Pure and deterministic."""
    rng = random.Random(CONTENT_SEED)  # noqa: S311 - demo content, not a secret
    codes = list(DESCRIPTIONS)
    plan: list[PlannedReport] = []
    original_key = ""
    for index, (target, reason) in enumerate(_STATUS_PLAN):
        landmark = LANDMARKS[(index * 7) % len(LANDMARKS)]
        category = codes[index % len(codes)]
        english, spanish = DESCRIPTIONS[category]
        language = "es" if index % 3 == 2 else "en"
        lat, lng = _point(rng, landmark)
        key = f"{index + 1:03d}"
        duplicate = reason == RejectionReason.DUPLICATE
        if target == S.APPROVED and not original_key:
            original_key = key
        plan.append(
            PlannedReport(
                key=key,
                category_code=category,
                description=spanish if language == "es" else english,
                location_text=f"Near {landmark[0]}",
                lat=lat,
                lng=lng,
                language=language,
                age=timedelta(days=rng.randint(2, RECENT_MAX_AGE_DAYS), hours=rng.randint(0, 23)),
                target=target,
                photo_count=rng.choice((0, 0, 1, 1, 2, 3)) if target != S.REJECTED else 0,
                reporter_email=(
                    f"demo.reporter{index + 1}@example.org"
                    if email_updates and index % 5 == 0
                    else None
                ),
                rejection_reason=reason if isinstance(reason, RejectionReason) else None,
                closure_reason=reason if isinstance(reason, ClosureReason) else None,
                duplicate_of_key=original_key if duplicate else None,
                public_note=_OFFICIAL_NOTE
                if reason == ClosureReason.USE_OFFICIAL_CHANNEL
                else None,
            )
        )
    plan = _pin_old_reports(plan)
    if include_expired:
        plan.extend(_expired_reports(rng))
    return plan


def _pin_old_reports(plan: list[PlannedReport]) -> list[PlannedReport]:
    """Make two published reports (one open, one resolved) about 11 months 20 days old."""
    pinned = {S.APPROVED: False, S.RESOLVED: False}
    result: list[PlannedReport] = []
    for item in plan:
        if item.target in pinned and not pinned[item.target]:
            pinned[item.target] = True
            item = replace(item, at_cutoff=OLD_REPORT_OFFSET)
        result.append(item)
    return result


def _expired_reports(rng: random.Random) -> list[PlannedReport]:
    targets = (S.SUBMITTED, S.REJECTED, S.RESOLVED)
    result: list[PlannedReport] = []
    for number, (days, target) in enumerate(zip(EXPIRED_EXTRA_DAYS, targets, strict=True), 1):
        landmark = LANDMARKS[(number * 5) % len(LANDMARKS)]
        category = list(DESCRIPTIONS)[(number * 5) % len(DESCRIPTIONS)]
        lat, lng = _point(rng, landmark)
        result.append(
            PlannedReport(
                key=f"expired-{number}",
                category_code=category,
                description=DESCRIPTIONS[category][0],
                location_text=f"Near {landmark[0]}",
                lat=lat,
                lng=lng,
                language="en",
                age=timedelta(0),
                target=target,
                photo_count=1 if target == S.RESOLVED else 0,
                rejection_reason=RejectionReason.SPAM if target == S.REJECTED else None,
                older_than_cutoff=timedelta(days=days),
            )
        )
    return result


def perf_report(number: int, rng: random.Random) -> PlannedReport:
    """One more published report for ``--perf`` (no photos, so it runs in seconds)."""
    landmark = LANDMARKS[number % len(LANDMARKS)]
    category = list(DESCRIPTIONS)[number % len(DESCRIPTIONS)]
    lat, lng = _point(rng, landmark)
    return PlannedReport(
        key=f"perf-{number}",
        category_code=category,
        description=DESCRIPTIONS[category][0],
        location_text=f"Near {landmark[0]}",
        lat=lat,
        lng=lng,
        language="en",
        age=timedelta(days=rng.randint(2, RECENT_MAX_AGE_DAYS), hours=rng.randint(0, 23)),
        target=S.APPROVED,
        photo_count=0,
    )
