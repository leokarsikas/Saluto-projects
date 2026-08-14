"""Läser in mikrovanor-benchmarken (50 testfall) från CSV.

Kalkylbladet exporteras som semikolonseparerad UTF-8 med svenska decimalkomman
och två headerrader (grupprad + kolumnrad).
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path

AREAS = ("kost", "fysisk_aktivitet", "aterhamtning")

AREA_LABELS = {
    "kost": "Kost",
    "fysisk_aktivitet": "Fysisk aktivitet",
    "aterhamtning": "Återhämtning",
}

# Underfaktorer per huvudområde, i kalkylbladets kolumnordning.
# Uppgift 2 kommer att utöka listorna (t.ex. protein under kost) — de bor här.
UNDERFAKTORER: dict[str, tuple[str, ...]] = {
    "kost": (
        "Frukt",
        "Grönsaker",
        "Andra fibrer",
        "Sockersötad dryck",
        "Godis",
        "Snacks",
        "Ultraprocessat",
        "Alkohol total",
        "Alkohol max",
    ),
    "fysisk_aktivitet": (
        "Steg",
        "Stillasittande",
        "Kondition lågintensiv",
        "Kondition intensiv",
        "Styrketräning",
        "Mobilitetsträning",
    ),
    "aterhamtning": (
        "Regelbundenhet",
        "Sovmiljö",
        "Skärmfritt",
        "Dagsljus",
        "Nedvarvning",
        "Kaffe & alkohol",
        "Återhämtning",
    ),
}

# Kolumnrubriker för vald underfaktor / rekommendation per område.
_VAL_COLS = {
    "kost": ("Vald underfaktor – Kost", "Rekommendation – Kost"),
    "fysisk_aktivitet": (
        "Vald underfaktor – Fysisk aktivitet",
        "Rekommendation – Fysisk aktivitet",
    ),
    "aterhamtning": (
        "Vald underfaktor – Återhämtning",
        "Rekommendation – Återhämtning",
    ),
}

_BEDOMNING_PREFIX = (
    "Individualisering",
    "Prioritering",
    "Tydlighet",
    "Genomförbarhet",
    "Icke-medicinsk",
    "Bedömningskommentar",
)


@dataclass(frozen=True)
class Halsoprofil:
    """Metabol profil och faktorbidrag för ett testfall."""

    metabol_profil: str
    metabol_poang: float
    kroppsmatt: float
    blodsocker: float
    blodfetter: float

    def as_rows(self) -> list[tuple[str, str]]:
        """Etikett/värde-par för promptrendering."""
        return [
            ("Metabol profil", self.metabol_profil),
            ("Beräknad metabol poäng", f"{self.metabol_poang:.2f}"),
            ("Faktorbidrag Kroppsmått", f"{self.kroppsmatt:+.2f}"),
            ("Faktorbidrag Blodsocker", f"{self.blodsocker:+.2f}"),
            ("Faktorbidrag Blodfetter", f"{self.blodfetter:+.2f}"),
        ]


@dataclass(frozen=True)
class Mikrovana:
    """En vald underfaktor med tillhörande rekommendationstext."""

    omrade: str
    underfaktor: str
    rekommendation: str

    @property
    def is_ovrigt(self) -> bool:
        """True när generatorn gick utanför de definierade underfaktorerna."""
        return self.underfaktor.startswith("Övrigt")


@dataclass(frozen=True)
class Testfall:
    """Ett av benchmarkens testfall."""

    nummer: int
    testgrupp: str
    halsoprofil: Halsoprofil
    zoner: dict[str, int]  # underfaktor -> zon 1-5
    mikrovanor: dict[str, Mikrovana]  # område -> mikrovana
    bedomning: dict[str, str] = field(default_factory=dict)

    def zoner_for(self, omrade: str) -> dict[str, int]:
        """Zonerna för ett områdes underfaktorer, i kalkylbladets ordning."""
        return {f: self.zoner[f] for f in UNDERFAKTORER[omrade] if f in self.zoner}

    @property
    def has_bedomning(self) -> bool:
        return any(v.strip() for v in self.bedomning.values())


def _num(raw: str) -> float:
    """Tolkar ett svenskt decimaltal ('-0,38' -> -0.38)."""
    return float(raw.strip().replace(",", "."))


def load_benchmark(path: str | Path | None = None) -> list[Testfall]:
    """Läser den populerade benchmark-CSV:n till Testfall-objekt."""
    path = Path(path) if path is not None else default_benchmark_path()
    with path.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh, delimiter=";"))

    # Rad 0 är gruppbannern (TESTFALL / HÄLSOPROFIL / ...), rad 1 är den
    # riktiga headern, data börjar på rad 2.
    header = [h.strip() for h in rows[1]]
    idx = {name: i for i, name in enumerate(header)}

    saknade = [
        col
        for col in ("Testfall", "Testgrupp", "Metabol profil")
        if col not in idx
    ]
    if saknade:
        raise ValueError(f"{path.name}: saknar kolumnerna {saknade}")

    def cell(row: list[str], name: str) -> str:
        i = idx[name]
        return row[i].strip() if i < len(row) else ""

    testfall: list[Testfall] = []
    for row in rows[2:]:
        if not row or not row[0].strip():
            continue

        halsoprofil = Halsoprofil(
            metabol_profil=cell(row, "Metabol profil"),
            metabol_poang=_num(cell(row, "Beräknad metabol poäng")),
            kroppsmatt=_num(cell(row, "Faktorbidrag Kroppsmått")),
            blodsocker=_num(cell(row, "Faktorbidrag Blodsocker")),
            blodfetter=_num(cell(row, "Faktorbidrag Blodfetter")),
        )

        zoner = {
            faktor: int(cell(row, faktor))
            for faktorer in UNDERFAKTORER.values()
            for faktor in faktorer
        }

        mikrovanor = {
            omrade: Mikrovana(
                omrade=omrade,
                underfaktor=cell(row, val_col),
                rekommendation=cell(row, rek_col),
            )
            for omrade, (val_col, rek_col) in _VAL_COLS.items()
        }

        bedomning = {
            col: cell(row, col)
            for col in header
            if col.startswith(_BEDOMNING_PREFIX)
        }

        testfall.append(
            Testfall(
                nummer=int(cell(row, "Testfall")),
                testgrupp=cell(row, "Testgrupp"),
                halsoprofil=halsoprofil,
                zoner=zoner,
                mikrovanor=mikrovanor,
                bedomning=bedomning,
            )
        )

    return testfall


def default_benchmark_path() -> Path:
    """Hittar benchmark-CSV:n i repot."""
    repo_root = Path(__file__).resolve().parents[2]
    return (
        repo_root
        / "Summer26"
        / "Saluto_Mikrovanor_Benchmark_50_Testfall_Populerad.csv"
    )


def parse_urval(spec: str, tillgangliga: list[Testfall]) -> list[Testfall]:
    """Tolkar ett urval som '1-5', '3', '1,4,7-9' eller 'alla'."""
    if spec.strip().lower() in ("alla", "all", "*"):
        return list(tillgangliga)

    valda: set[int] = set()
    for del_ in spec.split(","):
        del_ = del_.strip()
        if not del_:
            continue
        if "-" in del_:
            start, _, slut = del_.partition("-")
            valda.update(range(int(start), int(slut) + 1))
        else:
            valda.add(int(del_))

    resultat = [t for t in tillgangliga if t.nummer in valda]
    saknade = valda - {t.nummer for t in resultat}
    if saknade:
        raise ValueError(f"Testfall finns inte i benchmarken: {sorted(saknade)}")
    return resultat
