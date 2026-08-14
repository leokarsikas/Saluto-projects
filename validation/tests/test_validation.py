"""Tester mot den verkliga benchmark-CSV:n.

Siffrorna nedan är mätta ur den populerade filen. Ändras de betyder det att
benchmarken uppdaterats — då ska testerna uppdateras medvetet, inte tystas.
"""

from __future__ import annotations

import pytest

from saluto_validation import prompts, rules
from saluto_validation.criteria import ALLA, PER_MIKROVANA
from saluto_validation.data import AREAS, UNDERFAKTORER, load_benchmark, parse_urval
from saluto_validation.explain import (
    ablatera_halsoprofil,
    ablatera_livsstilsprofil,
    attribution,
)


@pytest.fixture(scope="module")
def testfall():
    return load_benchmark()


def test_laser_alla_femtio_testfall(testfall):
    assert len(testfall) == 50
    assert [t.nummer for t in testfall] == list(range(1, 51))


def test_testgrupper_stammer(testfall):
    grupper = {}
    for t in testfall:
        grupper[t.testgrupp] = grupper.get(t.testgrupp, 0) + 1
    assert grupper == {
        "Typisk": 30,
        "En dominerande faktor": 10,
        "Två tydliga faktorer": 5,
        "Extrem/gränsfall": 5,
    }


def test_svenska_decimaltal_tolkas(testfall):
    forsta = testfall[0].halsoprofil
    assert forsta.metabol_poang == pytest.approx(0.94)
    assert forsta.kroppsmatt == pytest.approx(-0.38)


def test_alla_zoner_finns_och_ligger_i_intervallet(testfall):
    antal_underfaktorer = sum(len(f) for f in UNDERFAKTORER.values())
    for t in testfall:
        assert len(t.zoner) == antal_underfaktorer
        assert all(1 <= zon <= 5 for zon in t.zoner.values())


def test_bedomningskolumnerna_ar_tomma(testfall):
    """Kärnproblemet i uppgift 4: ingen har poängsatt något ännu."""
    assert sum(1 for t in testfall if t.has_bedomning) == 0


@pytest.mark.parametrize(
    "omrade,argmin,av",
    [("kost", 42, 43), ("fysisk_aktivitet", 44, 45), ("aterhamtning", 44, 44)],
)
def test_argmin_konformitet(testfall, omrade, argmin, av):
    stat = rules.omradesstatistik(testfall, omrade)
    assert (stat.antal_argmin, stat.antal_definierade) == (argmin, av)


@pytest.mark.parametrize(
    "omrade,unika", [("kost", 16), ("fysisk_aktivitet", 11), ("aterhamtning", 9)]
)
def test_antal_unika_formuleringar(testfall, omrade, unika):
    """Texten är en uppslagning på underfaktor, inte en individanpassning."""
    stat = rules.omradesstatistik(testfall, omrade)
    assert stat.unika_texter == unika
    assert stat.antal_texter == 50


def test_ovrigt_andel_ligger_under_promptutkastets_tak(testfall):
    """Promptutkastet: ca 70-80% ska kunna kopplas till en definierad underfaktor."""
    rapport = rules.regelrapport(testfall)
    ovrigt, totalt = rapport["ovrigt_totalt"]
    assert ovrigt == 18
    assert 0.70 <= (totalt - ovrigt) / totalt


def test_marginal_noll_vid_delad_lagsta_zon(testfall):
    urval = rules.analysera_urval(testfall[0], "kost")
    # Testfall 1 har fyra kostfaktorer på zon 3 — valet är godtyckligt.
    assert urval.zon == 3
    assert urval.ar_argmin
    assert urval.marginal == 0


def test_marginal_positiv_vid_unik_lagsta_zon(testfall):
    urval = rules.analysera_urval(testfall[0], "aterhamtning")
    assert urval.underfaktor == "Kaffe & alkohol"
    assert urval.zon == 1
    assert urval.marginal == 1  # näst lägsta är Nedvarvning på 2


def test_referensgenerator_ar_exakt_vid_unik_lagsta_zon(testfall):
    """Regeln argmin(zon) förutsäger valet perfekt när lägsta zonen är unik."""
    traffar = totalt = 0
    for t in testfall:
        for omrade in AREAS:
            urval = rules.analysera_urval(t, omrade)
            if urval.ar_ovrigt or urval.marginal == 0:
                continue
            totalt += 1
            traffar += (
                rules.referensgenerator(t, omrade) == t.mikrovanor[omrade].underfaktor
            )
    assert (traffar, totalt) == (65, 65)


def test_tiebreak_ar_okand(testfall):
    """Vid delad lägsta zon förutsäger kolumnordning inte valet.

    37 av 67 träffar ligger nära slumpen — den faktiska tie-break-regeln är
    alltså inte känd, och referensgeneratorn ska inte påstå att den är det.
    """
    traffar = totalt = 0
    for t in testfall:
        for omrade in AREAS:
            urval = rules.analysera_urval(t, omrade)
            if urval.ar_ovrigt or urval.marginal != 0:
                continue
            totalt += 1
            traffar += (
                rules.referensgenerator(t, omrade) == t.mikrovanor[omrade].underfaktor
            )
    assert (traffar, totalt) == (37, 67)


def test_halsoprofilen_paverkar_inte_valet(testfall):
    """Uppgift 5:s huvudresultat — hälsoprofilen är oanvänd av urvalsregeln."""
    resultat = ablatera_halsoprofil(testfall)
    assert resultat.andrade_val == 0
    assert resultat.totalt == 150


def test_livsstilsprofilen_driver_valet(testfall):
    resultat = ablatera_livsstilsprofil(testfall)
    assert resultat.andrade_val > 100
    assert resultat.andel > 0.7


def test_attribution_taecker_alla_mikrovanor(testfall):
    attributioner = attribution(testfall)
    assert len(attributioner) == 150
    assert all(a.styrka for a in attributioner)


def test_prompten_innehaller_alla_kriterier_och_zoner(testfall):
    text = prompts.render_batch(testfall[:2])
    for criterion in PER_MIKROVANA:
        assert criterion.namn in text
        for steg in criterion.ankare:
            assert f"- {steg} = " in text
    # Alla underfaktorer för de renderade testfallen ska synas med sin zon.
    for faktor in UNDERFAKTORER["kost"]:
        assert faktor in text
    assert "Testfall 1" in text and "Testfall 2" in text
    assert "```json" in text


def test_vald_underfaktor_markeras_i_prompten(testfall):
    text = prompts.render_testfall(testfall[0])
    assert "**Kaffe & alkohol 1**" in text


def test_kriterier_har_definition_och_ankare():
    for criterion in ALLA:
        assert criterion.definition.strip()
        assert len(criterion.ankare) >= 2
    assert {c.skala for c in ALLA} == {"1-5", "ja/nej"}


def test_parse_urval():
    class Fake:
        def __init__(self, nummer):
            self.nummer = nummer

    tillgangliga = [Fake(i) for i in range(1, 11)]
    assert [t.nummer for t in parse_urval("1-3", tillgangliga)] == [1, 2, 3]
    assert [t.nummer for t in parse_urval("2,5,8-9", tillgangliga)] == [2, 5, 8, 9]
    assert len(parse_urval("alla", tillgangliga)) == 10
    with pytest.raises(ValueError):
        parse_urval("99", tillgangliga)
