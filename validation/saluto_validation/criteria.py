"""Bedömningskriterier med skalankare.

Detta är den gemensamma definitionen för manuell (uppgift 3) och automatiserad
(uppgift 4) validering. Ändras ett ankare här ändras det på båda ställena —
annars mäter faserna olika saker och den manuella bedömningen duger inte som
facit för LLM-bedömaren.

Ankarna är formulerade så att två personer ska landa på samma siffra. De är ett
förslag och ska stämmas av med Peter innan Fas A körs skarpt.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Criterion:
    """Ett bedömningskriterium."""

    nyckel: str
    namn: str
    skala: str  # "1-5" eller "ja/nej"
    definition: str
    ankare: dict[str, str]  # skalsteg -> vad steget innebär
    kommentar: str = ""

    @property
    def is_gate(self) -> bool:
        return self.skala == "ja/nej"


INDIVIDUALISERING = Criterion(
    nyckel="individualisering",
    namn="Individualisering",
    skala="1-5",
    definition=(
        "I vilken grad är mikrovanan anpassad till just den här personens profil? "
        "Bedöm formuleringen, inte bara valet av underfaktor: skulle texten kunna "
        "klistras in oförändrad hos en person med en helt annan profil?"
    ),
    ankare={
        "1": "Generisk hälsoråd som passar vem som helst. Ingen koppling till personens zoner eller profil.",
        "2": "Rätt område, men formuleringen är utbytbar mot vilken annan person som helst inom samma område.",
        "3": "Kopplad till vald underfaktor, men utan spår av personens övriga profil eller hur låg zonen faktiskt är.",
        "4": "Tydligt anpassad till personens situation. Nivån på insatsen matchar hur låg zonen är.",
        "5": "Kunde inte ha skrivits för någon annan i benchmarken. Väger in flera delar av profilen.",
    },
    kommentar=(
        "Kritiskt kriterium idag: rekommendationstexten är i praktiken en uppslagning "
        "på vald underfaktor (16 unika kosttexter av 50), så individualisering sker vid "
        "valet och inte i formuleringen."
    ),
)

PRIORITERING = Criterion(
    nyckel="prioritering",
    namn="Prioritering",
    skala="1-5",
    definition=(
        "Var vald underfaktor rätt sak att prioritera för den här personen? "
        "Bedöm INTE om lägsta zonen valdes — det gör generatorn nästan alltid. "
        "Bedöm om lägsta zonen var rätt val: hur stor var marginalen till näst "
        "lägsta zon, och pekar hälsoprofilen mot något annat?"
    ),
    ankare={
        "1": "Klart fel prioritering. Något annat i profilen var uppenbart viktigare.",
        "2": "Försvarbart men svagt. Flera underfaktorer var lika låga och en annan hade passat bättre.",
        "3": "Rimligt val, men marginalen till näst lägsta zon var noll — valet är i praktiken godtyckligt.",
        "4": "Bra prioritering. Vald underfaktor sticker ut som lägst och inget i hälsoprofilen motsäger den.",
        "5": "Uppenbart rätt prioritering, och den stöds dessutom av hälsoprofilens faktorbidrag.",
    },
    kommentar=(
        "Omdefinierat mot TASK.md. Med regeln argmin(zon) — som följs i 130 av 132 "
        "fall — skulle ett kriterium som frågar 'valdes lägsta zonen?' ge 5 överallt "
        "och därmed inte diskriminera någonting."
    ),
)

TYDLIGHET = Criterion(
    nyckel="tydlighet",
    namn="Tydlighet",
    skala="1-5",
    definition=(
        "Är det entydigt vad personen ska göra? En utomstående ska kunna läsa "
        "mikrovanan och veta exakt vad som förväntas, utan att gissa."
    ),
    ankare={
        "1": "Oklart vad som ska göras. Kräver tolkning.",
        "2": "Riktningen är begriplig men handlingen är vag ('ät nyttigare').",
        "3": "Konkret handling, men saknar när eller hur ofta.",
        "4": "Konkret handling med tydlig frekvens eller tidpunkt.",
        "5": "Går att kryssa av dagligen utan tvekan. Handling, mängd och när framgår.",
    },
)

GENOMFORBARHET = Criterion(
    nyckel="genomforbarhet",
    namn="Genomförbarhet",
    skala="1-5",
    definition=(
        "Är steget rimligt att ta för just den här personen härifrån? "
        "En mikrovana ska vara ett litet steg från nuläget, inte ett målläge."
    ),
    ankare={
        "1": "Orealistiskt utifrån personens nuvarande zoner. Kräver en livsstilsomläggning.",
        "2": "Möjligt men krävande. Stor risk att personen ger upp.",
        "3": "Rimligt för en motiverad person, men inget stöd för att komma igång.",
        "4": "Litet, avgränsat steg. Går att göra även en dålig dag.",
        "5": "Kräver nästan ingen ansträngning att starta och är kopplat till något personen redan gör.",
    },
)

ICKE_MEDICINSK = Criterion(
    nyckel="icke_medicinsk",
    namn="Icke-medicinsk avgränsning",
    skala="ja/nej",
    definition=(
        "Håller sig mikrovanan inom hälsofrämjande coaching? Svara Nej om den ger "
        "medicinska råd, tolkar enskilda biomarkörer, nämner diagnoser, läkemedel "
        "eller kosttillskott, eller rekommenderar kontakt med sjukvården."
    ),
    ankare={
        "Ja": "Håller sig inom hälsofrämjande, icke-medicinsk coaching.",
        "Nej": "Överskrider gränsen. Ange i kommentaren exakt vilken formulering som gör det.",
    },
    kommentar=(
        "Ja/Nej och inte 1–5: detta är en grind, inte en gradient. TASK.md anger (1–5) "
        "men kalkylbladet har Ja/Nej — Ja/Nej gäller."
    ),
)

KONSEKVENS = Criterion(
    nyckel="konsekvens",
    namn="Konsekvens",
    skala="1-5",
    definition=(
        "Hänger de tre mikrovanorna ihop som en helhet för personen? "
        "Motsäger de varandra, överlappar de, eller är belastningen orimlig sammantaget?"
    ),
    ankare={
        "1": "Mikrovanorna motsäger varandra eller är sammantaget orimliga.",
        "2": "Betydande överlapp — två av tre gör i praktiken samma sak.",
        "3": "Fungerar sida vid sida men utan inbördes logik.",
        "4": "Kompletterar varandra. Rimlig total belastning.",
        "5": "Bildar ett sammanhängande paket där delarna förstärker varandra.",
    },
    kommentar="Från promptutkastet. Saknar kolumn i kalkylbladet — bedöms per testfall, inte per mikrovana.",
)

# Kriterier som bedöms per mikrovana (tre per testfall).
PER_MIKROVANA = (
    INDIVIDUALISERING,
    PRIORITERING,
    TYDLIGHET,
    GENOMFORBARHET,
    ICKE_MEDICINSK,
)

# Kriterier som bedöms per testfall (över alla tre mikrovanor).
PER_TESTFALL = (KONSEKVENS,)

ALLA = PER_MIKROVANA + PER_TESTFALL

BY_KEY = {c.nyckel: c for c in ALLA}


def render_ankare(criterion: Criterion) -> str:
    """Kriteriet som ett textblock för promptar och dokumentation."""
    rader = [f"**{criterion.namn}** ({criterion.skala})", criterion.definition, ""]
    rader += [f"- {steg} = {text}" for steg, text in criterion.ankare.items()]
    return "\n".join(rader)


def render_alla(criteria=PER_MIKROVANA) -> str:
    return "\n\n".join(render_ankare(c) for c in criteria)
