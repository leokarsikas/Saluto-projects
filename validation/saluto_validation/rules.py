"""Regelbaserade checks som inte behöver någon LLM.

Detta är den billigaste delen av valideringen och den som ska köras först:
den mäter sådant som är objektivt sant om benchmarken, utan modellanrop och
utan tolkning. En LLM-kritiker ska bara behöva bedöma det som faktiskt kräver
språkförståelse (tydlighet, genomförbarhet, medicinsk gräns).
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from .data import AREAS, UNDERFAKTORER, Testfall


@dataclass(frozen=True)
class Urval:
    """Hur en enskild mikrovanas underfaktor förhåller sig till zonerna."""

    testfall: int
    omrade: str
    underfaktor: str
    zon: int | None
    lagsta_zon: int
    rank: int | None  # 1 = lägst zon i området
    marginal: int | None  # avstånd till näst lägsta zon; 0 = oavgjort
    ar_argmin: bool
    ar_ovrigt: bool


def analysera_urval(testfall: Testfall, omrade: str) -> Urval:
    """Placerar den valda underfaktorn i områdets zonrangordning."""
    zoner = testfall.zoner_for(omrade)
    mikrovana = testfall.mikrovanor[omrade]
    sorterade = sorted(zoner.values())
    lagsta = sorterade[0]

    if mikrovana.underfaktor not in zoner:
        # 'Övrigt – ...' ligger utanför de definierade underfaktorerna.
        return Urval(
            testfall=testfall.nummer,
            omrade=omrade,
            underfaktor=mikrovana.underfaktor,
            zon=None,
            lagsta_zon=lagsta,
            rank=None,
            marginal=None,
            ar_argmin=False,
            ar_ovrigt=True,
        )

    zon = zoner[mikrovana.underfaktor]
    rank = sorted(zoner, key=lambda f: (zoner[f], f)).index(mikrovana.underfaktor) + 1

    # Marginal: hur mycket lägre är vald zon än den närmast högre zonen?
    # 0 betyder att minst en annan underfaktor har samma zon — valet är då
    # i praktiken godtyckligt mellan dem.
    hogre = [z for z in sorterade if z > zon]
    samma = sum(1 for z in sorterade if z == zon)
    marginal = 0 if samma > 1 else (hogre[0] - zon if hogre else 0)

    return Urval(
        testfall=testfall.nummer,
        omrade=omrade,
        underfaktor=mikrovana.underfaktor,
        zon=zon,
        lagsta_zon=lagsta,
        rank=rank,
        marginal=marginal,
        ar_argmin=zon == lagsta,
        ar_ovrigt=False,
    )


def alla_urval(testfall: list[Testfall]) -> list[Urval]:
    return [analysera_urval(t, omrade) for t in testfall for omrade in AREAS]


@dataclass
class OmradesStatistik:
    omrade: str
    antal_definierade: int
    antal_argmin: int
    antal_ovrigt: int
    antal_noll_marginal: int
    unika_texter: int
    antal_texter: int
    vanligaste_text: tuple[str, int] | None

    @property
    def argmin_andel(self) -> float:
        return self.antal_argmin / self.antal_definierade if self.antal_definierade else 0.0

    @property
    def unik_andel(self) -> float:
        return self.unika_texter / self.antal_texter if self.antal_texter else 0.0


def omradesstatistik(testfall: list[Testfall], omrade: str) -> OmradesStatistik:
    urval = [analysera_urval(t, omrade) for t in testfall]
    definierade = [u for u in urval if not u.ar_ovrigt]
    texter = [t.mikrovanor[omrade].rekommendation for t in testfall]
    rakning = Counter(texter)

    return OmradesStatistik(
        omrade=omrade,
        antal_definierade=len(definierade),
        antal_argmin=sum(1 for u in definierade if u.ar_argmin),
        antal_ovrigt=sum(1 for u in urval if u.ar_ovrigt),
        antal_noll_marginal=sum(1 for u in definierade if u.marginal == 0),
        unika_texter=len(rakning),
        antal_texter=len(texter),
        vanligaste_text=rakning.most_common(1)[0] if rakning else None,
    )


def referensgenerator(testfall: Testfall, omrade: str) -> str:
    """Rekonstruktion av den observerade urvalsregeln: argmin(zon).

    Detta är INTE Salutos riktiga generator, och den är exakt bara delvis:

    - När lägsta zonen är **unik** förutsäger regeln det faktiska valet i 65 av
      65 fall.
    - När flera underfaktorer delar lägsta zon träffar den 37 av 67 — nära
      slumpen. Den faktiska tie-break-regeln är alltså okänd; kolumnordningen
      nedan är ett godtyckligt antagande för att funktionen ska vara
      deterministisk, inte en modell av generatorn.

    Funktionen finns här för att uppgift 5 ska ha något att ablatera.
    """
    zoner = testfall.zoner_for(omrade)
    ordning = {f: i for i, f in enumerate(UNDERFAKTORER[omrade])}
    return min(zoner, key=lambda f: (zoner[f], ordning[f]))


def reproducerbarhet(testfall: list[Testfall]) -> dict[str, tuple[int, int]]:
    """Hur väl referensgeneratorn förutsäger de faktiska valen, per kategori.

    Delar upp på unik lägsta zon, delad lägsta zon och Övrigt-val, eftersom en
    samlad siffra döljer att regeln är exakt i det första fallet och gissar i
    det andra.
    """
    resultat = {"unik_lagsta_zon": [0, 0], "delad_lagsta_zon": [0, 0], "ovrigt": [0, 0]}
    for t in testfall:
        for omrade in AREAS:
            u = analysera_urval(t, omrade)
            nyckel = (
                "ovrigt"
                if u.ar_ovrigt
                else ("delad_lagsta_zon" if u.marginal == 0 else "unik_lagsta_zon")
            )
            resultat[nyckel][1] += 1
            resultat[nyckel][0] += (
                referensgenerator(t, omrade) == t.mikrovanor[omrade].underfaktor
            )
    return {k: (v[0], v[1]) for k, v in resultat.items()}


def regelrapport(testfall: list[Testfall]) -> dict:
    """Sammanställer regelcheckarna för hela benchmarken."""
    stat = {omrade: omradesstatistik(testfall, omrade) for omrade in AREAS}
    urval = alla_urval(testfall)
    definierade = [u for u in urval if not u.ar_ovrigt]

    return {
        "antal_testfall": len(testfall),
        "antal_mikrovanor": len(urval),
        "testgrupper": Counter(t.testgrupp for t in testfall),
        "metabola_profiler": Counter(t.halsoprofil.metabol_profil for t in testfall),
        "per_omrade": stat,
        "argmin_totalt": (
            sum(1 for u in definierade if u.ar_argmin),
            len(definierade),
        ),
        "ovrigt_totalt": (sum(1 for u in urval if u.ar_ovrigt), len(urval)),
        "noll_marginal_totalt": (
            sum(1 for u in definierade if u.marginal == 0),
            len(definierade),
        ),
        "bedomda_testfall": sum(1 for t in testfall if t.has_bedomning),
        "reproducerbarhet": reproducerbarhet(testfall),
    }
