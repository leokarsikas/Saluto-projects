"""Uppgift 5 — explainability.

Besvarar frågan "hur mycket påverkade respektive input outputen?" på tre nivåer:

1. Attribution per mikrovana — vilken zon drev valet och hur starkt.
2. Ablation — maskera hälsoprofilen respektive livsstilsprofilen och mät hur
   ofta valet ändras.
3. Korrelationskontroll — påverkar den metabola profilen valen alls?

Ablationen körs mot referensgeneratorn i rules.py, inte mot Salutos riktiga
generator (som inte finns i det här repot). Slutsatserna gäller därför den
observerade urvalsregeln — vilket är precis den regel som producerat de 50
raderna i benchmarken.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass

from .data import AREAS, Testfall
from .rules import Urval, analysera_urval, referensgenerator


@dataclass(frozen=True)
class Attribution:
    """Varför den här mikrovanan valdes, uttryckt i zondata."""

    urval: Urval

    @property
    def styrka(self) -> str:
        """Hur starkt det underliggande valet var."""
        if self.urval.ar_ovrigt:
            return "utanför regeln"
        if self.urval.marginal is None:
            return "okänd"
        if self.urval.marginal == 0:
            return "godtyckligt (delad lägsta zon)"
        if self.urval.marginal == 1:
            return "svagt (1 zon marginal)"
        return f"starkt ({self.urval.marginal} zoners marginal)"

    def forklaring(self) -> str:
        u = self.urval
        if u.ar_ovrigt:
            return (
                f"'{u.underfaktor}' ligger utanför de definierade underfaktorerna. "
                f"Valet kan inte förklaras av zondata."
            )
        return (
            f"'{u.underfaktor}' hade zon {u.zon}, vilket var lägst i området "
            f"(rank {u.rank}). Marginal till näst lägsta zon: {u.marginal}. "
            f"Valet var {self.styrka}."
        )


def attribution(testfall: list[Testfall]) -> list[Attribution]:
    return [
        Attribution(analysera_urval(t, omrade)) for t in testfall for omrade in AREAS
    ]


@dataclass
class AblationsResultat:
    """Hur ofta valet ändras när en input maskeras."""

    maskerad_input: str
    andrade_val: int
    totalt: int
    per_omrade: dict[str, int]

    @property
    def andel(self) -> float:
        return self.andrade_val / self.totalt if self.totalt else 0.0

    @property
    def tolkning(self) -> str:
        if self.andel == 0:
            return f"{self.maskerad_input} påverkar inte valet alls (0 av {self.totalt})."
        return (
            f"{self.maskerad_input} påverkar valet i {self.andrade_val} av "
            f"{self.totalt} fall ({self.andel:.0%})."
        )


def ablatera_halsoprofil(testfall: list[Testfall]) -> AblationsResultat:
    """Maskerar hälsoprofilen och mäter om referensgeneratorns val ändras.

    Referensgeneratorn läser bara zoner, så resultatet blir per konstruktion 0.
    Det är själva poängen: det visar formellt att den urvalsregel som
    reproducerar 130 av 132 faktiska val inte använder hälsoprofilen alls.
    """
    andrade: dict[str, int] = defaultdict(int)
    totalt = 0

    for t in testfall:
        for omrade in AREAS:
            totalt += 1
            med = referensgenerator(t, omrade)
            # Hälsoprofilen maskerad: samma zoner, ingen metabol information.
            maskerad = Testfall(
                nummer=t.nummer,
                testgrupp=t.testgrupp,
                halsoprofil=_neutral_halsoprofil(t),
                zoner=t.zoner,
                mikrovanor=t.mikrovanor,
            )
            utan = referensgenerator(maskerad, omrade)
            if med != utan:
                andrade[omrade] += 1

    return AblationsResultat(
        maskerad_input="Hälsoprofilen",
        andrade_val=sum(andrade.values()),
        totalt=totalt,
        per_omrade=dict(andrade),
    )


def ablatera_livsstilsprofil(testfall: list[Testfall]) -> AblationsResultat:
    """Maskerar livsstilszonerna (alla sätts till 3) och mäter valändring.

    Med platta zoner faller regeln tillbaka på kolumnordningen, så nästan varje
    val ändras. Kontrasten mot hälsoprofil-ablationen är själva svaret på Peters
    fråga om livsstilsprofil vis-à-vis hälsoprofil.
    """
    andrade: dict[str, int] = defaultdict(int)
    totalt = 0

    for t in testfall:
        platta = Testfall(
            nummer=t.nummer,
            testgrupp=t.testgrupp,
            halsoprofil=t.halsoprofil,
            zoner={faktor: 3 for faktor in t.zoner},
            mikrovanor=t.mikrovanor,
        )
        for omrade in AREAS:
            totalt += 1
            if referensgenerator(t, omrade) != referensgenerator(platta, omrade):
                andrade[omrade] += 1

    return AblationsResultat(
        maskerad_input="Livsstilsprofilen",
        andrade_val=sum(andrade.values()),
        totalt=totalt,
        per_omrade=dict(andrade),
    )


def _neutral_halsoprofil(testfall: Testfall):
    from .data import Halsoprofil

    return Halsoprofil(
        metabol_profil="(maskerad)",
        metabol_poang=0.0,
        kroppsmatt=0.0,
        blodsocker=0.0,
        blodfetter=0.0,
    )


def valfordelning_per_metabol_profil(
    testfall: list[Testfall], omrade: str
) -> dict[str, Counter]:
    """Fördelning av valda underfaktorer, grupperad på metabol profil.

    Om hälsoprofilen påverkade valen skulle fördelningen skilja sig systematiskt
    mellan grupperna. Gör den inte det är det ytterligare stöd för att
    hälsoprofilen är oanvänd.
    """
    per_profil: dict[str, Counter] = defaultdict(Counter)
    for t in testfall:
        per_profil[t.halsoprofil.metabol_profil][t.mikrovanor[omrade].underfaktor] += 1
    return dict(per_profil)


def explainability_rapport(testfall: list[Testfall]) -> dict:
    attributioner = attribution(testfall)
    definierade = [a for a in attributioner if not a.urval.ar_ovrigt]

    return {
        "attribution": attributioner,
        "styrkefordelning": Counter(a.styrka for a in definierade),
        "ablation_halsoprofil": ablatera_halsoprofil(testfall),
        "ablation_livsstilsprofil": ablatera_livsstilsprofil(testfall),
        "valfordelning": {
            omrade: valfordelning_per_metabol_profil(testfall, omrade)
            for omrade in AREAS
        },
    }
