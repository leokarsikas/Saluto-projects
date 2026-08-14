"""Skriver rapporter och inklistringsformulär."""

from __future__ import annotations

import csv
from pathlib import Path

from . import criteria
from .data import AREA_LABELS, AREAS, Testfall
from .explain import Attribution
from .rules import OmradesStatistik


def _procent(del_: int, av: int) -> str:
    return f"{del_}/{av} ({del_ / av:.0%})" if av else "–"


def regelrapport_markdown(rapport: dict) -> str:
    rader = ["# Regelchecks — mikrovanor benchmark", ""]

    rader += [
        f"- Testfall: **{rapport['antal_testfall']}**",
        f"- Mikrovanor: **{rapport['antal_mikrovanor']}** (3 per testfall)",
        f"- Testfall med ifylld bedömning: **{rapport['bedomda_testfall']}**",
        "",
        "## Testgrupper",
        "",
    ]
    rader += [f"- {grupp}: {antal}" for grupp, antal in rapport["testgrupper"].most_common()]

    rader += ["", "## Urvalsregel", ""]
    argmin_del, argmin_av = rapport["argmin_totalt"]
    rader += [
        f"Vald underfaktor = lägsta zonen i **{_procent(argmin_del, argmin_av)}** av de",
        "val som ligger inom de definierade underfaktorerna.",
        "",
        "| Område | Vald = lägsta zon | Noll marginal | Övrigt-val | Unika texter |",
        "| --- | --- | --- | --- | --- |",
    ]
    for omrade in AREAS:
        stat: OmradesStatistik = rapport["per_omrade"][omrade]
        rader.append(
            f"| {AREA_LABELS[omrade]} "
            f"| {_procent(stat.antal_argmin, stat.antal_definierade)} "
            f"| {_procent(stat.antal_noll_marginal, stat.antal_definierade)} "
            f"| {stat.antal_ovrigt} "
            f"| {stat.unika_texter} av {stat.antal_texter} |"
        )

    noll_del, noll_av = rapport["noll_marginal_totalt"]
    repro = rapport["reproducerbarhet"]
    rader += [
        "",
        f"**Noll marginal** betyder att minst en annan underfaktor hade samma zon — "
        f"valet var då i praktiken godtyckligt. Det gäller {_procent(noll_del, noll_av)} "
        "av valen.",
        "",
        "### Går valet att förutsäga?",
        "",
        "| Situation | Referensregeln träffar rätt |",
        "| --- | --- |",
        f"| Unik lägsta zon | {_procent(*repro['unik_lagsta_zon'])} |",
        f"| Delad lägsta zon | {_procent(*repro['delad_lagsta_zon'])} |",
        f"| Övrigt-val | {_procent(*repro['ovrigt'])} |",
        "",
        "Regeln `argmin(zon)` förutsäger valet **perfekt när lägsta zonen är unik**.",
        "Vid delad lägsta zon ligger träffsäkerheten nära slumpen — vilken av de",
        "likvärdiga underfaktorerna som väljs styrs av något som inte finns i zondatan.",
        "Det är en öppen fråga till Peter: är tie-break slumpmässig, eller finns det en",
        "regel vi inte ser?",
        "",
        "## Formuleringar",
        "",
    ]
    for omrade in AREAS:
        stat = rapport["per_omrade"][omrade]
        rader.append(f"**{AREA_LABELS[omrade]}** — {stat.unika_texter} unika av {stat.antal_texter}")
        if stat.vanligaste_text:
            text, antal = stat.vanligaste_text
            rader.append(f"- Vanligast ({antal}×): {text}")
        rader.append("")

    rader += [
        "Rekommendationstexten är i praktiken en uppslagning på vald underfaktor.",
        "Det innebär att individualisering idag sker vid **valet**, inte i formuleringen —",
        "vilket är precis vad en LLM-bedömare ska testas på om den upptäcker.",
    ]
    return "\n".join(rader)


def explain_markdown(rapport: dict) -> str:
    rader = ["# Explainability — vad drev valet av mikrovana?", ""]

    rader += ["## Hur starkt var valet?", ""]
    for styrka, antal in rapport["styrkefordelning"].most_common():
        rader.append(f"- {styrka}: {antal}")

    rader += [
        "",
        "## Ablation — inputens vikt",
        "",
        "Referensgeneratorn (`argmin(zon)`) körs om med respektive input maskerad.",
        "Ändras valet ofta var inputen viktig; ändras det aldrig var den oanvänd.",
        "",
    ]
    for nyckel in ("ablation_halsoprofil", "ablation_livsstilsprofil"):
        res = rapport[nyckel]
        rader.append(f"- **{res.maskerad_input}**: {res.tolkning}")

    rader += [
        "",
        "Slutsatsen om hälsoprofilen gäller den urvalsregel som reproducerar",
        "130 av 132 faktiska val i benchmarken. Om Salutos riktiga generator väger in",
        "hälsoprofilen någon annanstans syns det inte i de 50 raderna.",
        "",
        "## Attribution per mikrovana",
        "",
        "| Testfall | Område | Underfaktor | Zon | Rank | Marginal | Styrka |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for attr in rapport["attribution"]:
        u = attr.urval
        rader.append(
            f"| {u.testfall} | {AREA_LABELS[u.omrade]} | {u.underfaktor} "
            f"| {u.zon if u.zon is not None else '–'} "
            f"| {u.rank if u.rank is not None else '–'} "
            f"| {u.marginal if u.marginal is not None else '–'} "
            f"| {attr.styrka} |"
        )
    return "\n".join(rader)


BEDOMNINGS_KOLUMNER = [
    "Testfall",
    "Testgrupp",
    "Område",
    "Vald underfaktor",
    "Rekommendation",
    "Bedömare",
    "Körning",
    "Individualisering",
    "Prioritering",
    "Tydlighet",
    "Genomförbarhet",
    "Icke-medicinsk",
    "Konsekvens",
    "Kommentar",
]


def skriv_bedomningsformular(testfall: list[Testfall], path: Path) -> Path:
    """Tomt formulär att klistra in Fas A-svaren i.

    'Bedömare' fylls i med t.ex. Claude/ChatGPT/Gemini/Leo och 'Körning' med 1-3,
    så att spridning mellan körningar och mellan modeller går att räkna ut direkt
    ur filen.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, delimiter=";")
        writer.writerow(BEDOMNINGS_KOLUMNER)
        for t in testfall:
            for omrade in AREAS:
                mikrovana = t.mikrovanor[omrade]
                writer.writerow(
                    [
                        t.nummer,
                        t.testgrupp,
                        AREA_LABELS[omrade],
                        mikrovana.underfaktor,
                        mikrovana.rekommendation,
                        "",  # Bedömare
                        "",  # Körning
                        *[""] * 6,  # kriterier
                        "",  # Kommentar
                    ]
                )
    return path


def skriv_kriteriedokument(path: Path) -> Path:
    """Kriterierna som fristående dokument — underlag för uppgift 3."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rader = [
        "# Bedömningskriterier — mikrovanor",
        "",
        "Gemensam definition för manuell (uppgift 3) och automatiserad (uppgift 4)",
        "validering. Ändras ett ankare här ändras det på båda ställena.",
        "",
        "## Per mikrovana",
        "",
        criteria.render_alla(criteria.PER_MIKROVANA),
        "",
        "## Per testfall",
        "",
        criteria.render_alla(criteria.PER_TESTFALL),
        "",
        "## Noteringar",
        "",
    ]
    rader += [
        f"- **{c.namn}**: {c.kommentar}" for c in criteria.ALLA if c.kommentar
    ]
    path.write_text("\n".join(rader), encoding="utf-8")
    return path
