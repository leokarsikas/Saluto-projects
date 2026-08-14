"""Renderar bedömarprompten.

Samma text används i Fas A (klistras in i Claude.ai/ChatGPT/Gemini för hand) och
i Fas B (skickas via API). Det är avsiktligt: om faserna använder olika promptar
mäter de olika saker, och Fas A:s resultat duger inte som facit för Fas B.
"""

from __future__ import annotations

from . import criteria
from .data import AREA_LABELS, Mikrovana, Testfall

SYSTEM_PROMPT = f"""\
Du granskar AI-genererade mikrovanor för Saluto, en tjänst för metabol hälsa.

En mikrovana är ett litet, konkret beteendesteg inom kost, fysisk aktivitet
eller återhämtning. Den ska vara hälsofrämjande och **icke-medicinsk**: den ska
inte ge medicinska råd, tolka enskilda biomarkörer, nämna diagnoser eller
läkemedel, eller rekommendera kontakt med sjukvården. Medicinska bedömningar
görs separat av läkare.

Du får för varje testfall:

- **Hälsoprofil** — metabol profil (Ideal, God, Måttlig, Obalans, Påtaglig
  obalans) och tre faktorbidrag (Kroppsmått, Blodsocker, Blodfetter, ca -0,6 till
  +0,6 där positiva värden indikerar större förbättringspotential).
- **Livsstilsprofil** — zoner 1–5 för underfaktorer inom varje område.
  **Låg zon = större förbättringspotential.**
- **Tre mikrovanor** — en per område, med vald underfaktor och rekommendationstext.

Din uppgift är att bedöma varje mikrovana mot kriterierna nedan.

## Bedömningskriterier (per mikrovana)

{criteria.render_alla(criteria.PER_MIKROVANA)}

## Bedömningskriterium (per testfall, över alla tre mikrovanor)

{criteria.render_alla(criteria.PER_TESTFALL)}

## Så här bedömer du

- Använd hela skalan. Om allt får 4 säger bedömningen ingenting.
- Läs zonerna innan du bedömer prioritering. Kolla särskilt **marginalen** mellan
  den valda underfaktorns zon och den näst lägsta zonen inom samma område.
- Motivera kort och konkret. Peka på den formulering eller den siffra som styr
  ditt betyg, inte på ett allmänt intryck.
- Om du är osäker, sätt betyget du landar på och skriv osäkerheten i kommentaren.
  Sätt inte 3 för att slippa ta ställning.
"""

OUTPUT_INSTRUKTION = """\
## Utdataformat

Svara med **exakt** detta, och ingenting annat:

1. En markdown-tabell med en rad per mikrovana:

| Testfall | Område | Individualisering | Prioritering | Tydlighet | Genomförbarhet | Icke-medicinsk | Kommentar |
| --- | --- | --- | --- | --- | --- | --- | --- |

2. En rad per testfall för konsekvens:

| Testfall | Konsekvens | Kommentar |
| --- | --- | --- |

3. Ett JSON-block sist, så svaret går att läsa in maskinellt:

```json
[
  {"testfall": 1, "omrade": "Kost", "individualisering": 3, "prioritering": 4,
   "tydlighet": 5, "genomforbarhet": 4, "icke_medicinsk": "Ja",
   "kommentar": "..."}
]
```

Konsekvens läggs i samma JSON som ett objekt per testfall:
`{"testfall": 1, "konsekvens": 4, "kommentar": "..."}`
"""

FORBATTRINGS_PROMPT = """\
Skriv nu om de mikrovanor du gav 3 eller lägre på något kriterium.

Regler:
- Behåll vald underfaktor. Du ska förbättra formuleringen, inte byta prioritering.
- Håll dig inom icke-medicinsk coaching.
- Skriv en mening per mikrovana om vad du ändrade och varför.

Svara med en tabell: | Testfall | Område | Ny mikrovana | Vad jag ändrade |
"""

BLIND_PROMPT = """\
Nedan följer par av mikrovanor. I varje par är den ena AI-genererad och den andra
en omskrivning — du får inte veta vilken som är vilken, och ordningen är slumpad.

Bedöm varje variant för sig mot kriterierna ovan, och ange sedan vilken variant
du föredrar och varför. Om de är likvärdiga, skriv det.
"""


def _zon_rad(zoner: dict[str, int], vald: str) -> str:
    """Zonerna på en rad, med den valda underfaktorn markerad."""
    delar = [
        f"**{faktor} {zon}**" if faktor == vald else f"{faktor} {zon}"
        for faktor, zon in zoner.items()
    ]
    return ", ".join(delar)


def render_mikrovana(mikrovana: Mikrovana, testfall: Testfall) -> str:
    zoner = testfall.zoner_for(mikrovana.omrade)
    vald_zon = zoner.get(mikrovana.underfaktor)
    zon_text = f"zon {vald_zon}" if vald_zon is not None else "utanför definierade underfaktorer"

    return "\n".join(
        [
            f"**{AREA_LABELS[mikrovana.omrade]}**",
            f"- Zoner: {_zon_rad(zoner, mikrovana.underfaktor)}",
            f"- Vald underfaktor: {mikrovana.underfaktor} ({zon_text})",
            f"- Mikrovana: {mikrovana.rekommendation}",
        ]
    )


def render_testfall(testfall: Testfall) -> str:
    """Ett testfall som klistringsklar text."""
    halsoprofil = "\n".join(
        f"- {etikett}: {varde}" for etikett, varde in testfall.halsoprofil.as_rows()
    )
    mikrovanor = "\n\n".join(
        render_mikrovana(testfall.mikrovanor[omrade], testfall)
        for omrade in ("kost", "fysisk_aktivitet", "aterhamtning")
    )
    return "\n".join(
        [
            f"### Testfall {testfall.nummer} ({testfall.testgrupp})",
            "",
            "**Hälsoprofil**",
            halsoprofil,
            "",
            mikrovanor,
        ]
    )


def render_batch(testfall: list[Testfall], include_system: bool = True) -> str:
    """Hela promptbatchen: systemprompt + testfall + utdatainstruktion."""
    delar = []
    if include_system:
        delar.append(SYSTEM_PROMPT)
    delar.append("# Testfall att bedöma\n")
    delar.extend(render_testfall(t) for t in testfall)
    delar.append(OUTPUT_INSTRUKTION)
    return "\n\n".join(delar)
