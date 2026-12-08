"""Reference data (PRD 7.2, ui-spec 6.1 and 6.4): 12 categories, four site texts, the settings row.

Used by the data migration (with historical models) and by ``tests.factories`` (with the real
models), so both write exactly the same rows. ``apply`` is idempotent: it creates what is missing
and never overwrites an administrator's edit (``get_or_create`` by natural key). The retention
period is the constant 12: migrations never read the environment (data-model 4.3).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

RETENTION_MONTHS_SEED = 12
FALLBACK_CODE = "other"
CATEGORY_COUNT = 12


@dataclass(frozen=True, slots=True)
class Translation:
    name: str
    description: str
    hint: str | None


@dataclass(frozen=True, slots=True)
class SeedCategory:
    code: str
    sort_order: int
    en: Translation
    es: Translation


CATEGORIES: tuple[SeedCategory, ...] = (
    SeedCategory(
        "pothole",
        10,
        Translation(
            "Pothole or road damage",
            "Holes, cracks, sunken pavement on a public road",
            "If the damage has just caused a crash or someone is hurt, call 911.",
        ),
        Translation(
            "Bache o daño en la calzada",
            "Huecos, grietas o pavimento hundido en una vía pública",
            "Si el daño acaba de causar un choque o hay alguien herido, llame al 911.",
        ),
    ),
    SeedCategory(
        "streetlight",
        20,
        Translation(
            "Streetlight or traffic signal",
            "Light out or flickering, signal fault",
            "If a traffic signal is out and the intersection is dangerous now, call 911.",
        ),
        Translation(
            "Alumbrado público o semáforo",
            "Luz apagada o parpadeante, falla de semáforo",
            "Si un semáforo no funciona y la intersección es peligrosa ahora mismo, llame al 911.",
        ),
    ),
    SeedCategory(
        "sidewalk",
        30,
        Translation(
            "Sidewalk or curb damage",
            "Broken, raised or blocked sidewalk, trip hazard",
            None,
        ),
        Translation(
            "Acera o bordillo dañado",
            "Acera rota, levantada o bloqueada, riesgo de tropiezo",
            None,
        ),
    ),
    SeedCategory(
        "flooding",
        40,
        Translation(
            "Flooding or drainage",
            "Standing water on a street, blocked storm drain",
            "If water is entering a home or a vehicle is trapped, call 911.",
        ),
        Translation(
            "Inundación o drenaje",
            "Agua acumulada en la calle, desagüe pluvial bloqueado",
            "Si entra agua a una vivienda o hay un vehículo atrapado, llame al 911.",
        ),
    ),
    SeedCategory(
        "dumping",
        50,
        Translation(
            "Illegal dumping or litter",
            "Dumped waste, trash piles in public places",
            "If you see dumping happening right now, call 911.",
        ),
        Translation(
            "Basura tirada ilegalmente",
            "Desechos arrojados, montones de basura en lugares públicos",
            "Si el vertido está ocurriendo ahora mismo, llame al 911.",
        ),
    ),
    SeedCategory(
        "missed_pickup",
        60,
        Translation(
            "Missed pickup or bulky waste",
            "Missed garbage, recycling or bulky-waste pickup",
            None,
        ),
        Translation(
            "Recogida omitida o desechos voluminosos",
            "Recogida omitida de basura, reciclaje o desechos voluminosos",
            None,
        ),
    ),
    SeedCategory(
        "fallen_tree",
        70,
        Translation(
            "Fallen tree or debris",
            "A tree, branch or debris on a road or sidewalk",
            "If power lines are down or the road is blocked dangerously, stay away and call 911.",
        ),
        Translation(
            "Árbol caído o escombros",
            "Un árbol, rama o escombros en una calle o acera",
            "Si hay cables eléctricos caídos o la vía está bloqueada de forma peligrosa, "
            "manténgase alejado/a y llame al 911.",
        ),
    ),
    SeedCategory(
        "abandoned_vehicle",
        80,
        Translation(
            "Abandoned vehicle",
            "A vehicle that appears abandoned on a public street",
            None,
        ),
        Translation(
            "Vehículo abandonado",
            "Un vehículo que parece abandonado en una calle pública",
            None,
        ),
    ),
    SeedCategory(
        "overgrown_lot",
        90,
        Translation(
            "Overgrown lot or property condition",
            "Overgrown vacant lot, derelict property",
            None,
        ),
        Translation(
            "Terreno con maleza o propiedad en mal estado",
            "Terreno baldío con maleza, propiedad abandonada",
            None,
        ),
    ),
    SeedCategory(
        "mosquitoes",
        100,
        Translation(
            "Mosquitoes or standing water",
            "Breeding sites such as standing water in containers or pools",
            None,
        ),
        Translation(
            "Mosquitos o agua estancada",
            "Criaderos como agua estancada en recipientes o piscinas",
            None,
        ),
    ),
    SeedCategory(
        "animal",
        110,
        Translation(
            "Animal concern",
            "Stray or dead animal",
            "If an animal is injured, dangerous or attacking, call 911.",
        ),
        Translation(
            "Problema con animales",
            "Animal callejero o muerto",
            "Si un animal está herido, es peligroso o está atacando, llame al 911.",
        ),
    ),
    SeedCategory(
        FALLBACK_CODE,
        900,
        Translation(
            "Other non-emergency issue",
            "Anything else that is not an emergency",
            "If anyone is in danger, call 911.",
        ),
        Translation(
            "Otro problema que no es una emergencia",
            "Cualquier otra cosa que no sea una emergencia",
            "Si alguien está en peligro, llame al 911.",
        ),
    ),
)

# Default site texts (ui-spec 6.1). ``last_verified_on`` stays NULL until an administrator verifies.
SITE_TEXTS: dict[str, dict[str, str]] = {
    "emergency_line1": {
        "en": "Emergency, or a crime or fire in progress? Call 911.",
        "es": "¿Emergencia, o un delito o incendio en curso? Llame al 911.",
    },
    "emergency_line2": {
        "en": "If you cannot speak safely, you can text 911. "
        "This app is not monitored for emergencies.",
        "es": "Si no puede hablar con seguridad, puede enviar un mensaje de texto al 911. "
        "Esta aplicación no se monitorea para emergencias.",
    },
    "official_channel": {
        "en": "This is an independent community tool. It is not an official Miami-Dade County "
        "service and does not send your report to the County. To request County service, call "
        "311 (or 305-468-5900) or visit miamidade.gov/311. Some cities, such as Miami Beach, "
        "have their own channels.",
        "es": "Esta es una herramienta comunitaria independiente. No es un servicio oficial del "
        "Condado de Miami-Dade y no envía su reporte al Condado. Para solicitar un servicio del "
        "Condado, llame al 311 (o al 305-468-5900) o visite miamidade.gov/311. Algunas "
        "ciudades, como Miami Beach, tienen sus propios canales.",
    },
    "hours_311": {
        "en": "311 hours: Mon-Fri 7am-7pm, Sat 8am-5pm (may change).",
        "es": "Horario del 311: lunes a viernes de 7 a. m. a 7 p. m., sábados de 8 a. m. "
        "a 5 p. m. (puede cambiar).",
    },
}

LANGUAGES = ("en", "es")


def apply(
    category_model: Any, translation_model: Any, text_model: Any, settings_model: Any
) -> None:
    """Create the missing reference rows. Existing rows (and admin edits) are left alone."""
    for seed in CATEGORIES:
        category, _ = category_model.objects.get_or_create(
            code=seed.code,
            defaults={"sort_order": seed.sort_order, "is_fallback": seed.code == FALLBACK_CODE},
        )
        for lang in LANGUAGES:
            text: Translation = getattr(seed, lang)
            translation_model.objects.get_or_create(
                category=category,
                lang=lang,
                defaults={
                    "name": text.name,
                    "description": text.description,
                    "emergency_hint": text.hint,
                },
            )
    for key, values in SITE_TEXTS.items():
        for lang, value in values.items():
            text_model.objects.get_or_create(key=key, lang=lang, defaults={"value": value})
    settings_model.objects.get_or_create(id=1, defaults={"retention_months": RETENTION_MONTHS_SEED})


def remove(
    category_model: Any, translation_model: Any, text_model: Any, settings_model: Any
) -> None:
    """Delete the reference rows by natural key (reverse of ``apply``, for ``migrate`` to zero)."""
    codes = [seed.code for seed in CATEGORIES]
    translation_model.objects.filter(category__code__in=codes).delete()
    category_model.objects.filter(code__in=codes).delete()
    text_model.objects.filter(key__in=list(SITE_TEXTS)).delete()
    settings_model.objects.filter(id=1).delete()
