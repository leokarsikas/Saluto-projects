# Uppgifter – Saluto AI Mikrovanor

Punkter från senaste mötet som behöver komma på plats. Ägare anges per uppgift.

## Kontext

Projektet bygger en AI-modell som utifrån Salutos **metabola hälsoprofil** och **livsstilsprofil**
genererar personliga, hälsofrämjande och **icke-medicinska** mikrovanor inom kost, fysisk aktivitet
och återhämtning.

Arkitekturen består av två delar:

- **AI 1 – Generator:** analyserar input, sätter prioritetspoäng per underfaktor, väljer underfaktorer och genererar mikrovanor.
- **AI 2 – Evaluator:** bedömer de genererade mikrovanorna mot uppsatta kriterier.

Referensmaterial i samma mapp:

- `Promptutkast_AI_Mikrovanor_Benchmark_v0.1.docx` – syfte, input, önskat AI-resonemang, krav på mikrovanor
- `Saluto_Mikrovanor_Benchmark_50_Testfall_Populerad.xlsx` – 50 testfall för benchmark
- `questframework.pdf` – ramverk

---

## 1. UI för resultatpresentation

**Ägare:** Peter (med input från Leo)

Ta fram hur resultatet ska presenteras för användaren.

- Bestäm antal mikrovanor: ca 1–3 **totalt**, eller 1–3 **per område** (kost / fysisk aktivitet / återhämtning)
- Visa uppföljning av compliance (följer användaren sina mikrovanor?)
- Visa motivering till varför just dessa mikrovanor prioriterades

**Klart när:** det finns ett UI-förslag som täcker presentation av mikrovanor, motivering och complianceuppföljning.

---

## 2. Uppdatering av dimensioner per område

**Ägare:** Peter

Komplettera och uppdatera underfaktorerna (dimensionerna) inom respektive huvudområde.

- Exempel: komplettera **kost** med **protein**
- Gå igenom kost, fysisk aktivitet och återhämtning och identifiera saknade dimensioner

**Klart när:** listan över underfaktorer per område är uppdaterad och kan användas som referens av generatorn.

---

## 3. Metodvalidering – manuell (okulär) validering

**Ägare:** Leo

Se över och förtydliga de utvalda bedömningskriterierna för manuell granskning. Varje kriterium
bedöms på skala **1–5**:

| Kriterium | Skala | Att förtydliga |
| --- | --- | --- |
| Individualisering | 1–5 | Vad skiljer 1 från 5? |
| Prioritering | 1–5 | Vad skiljer 1 från 5? |
| Tydlighet | 1–5 | Vad skiljer 1 från 5? |
| Genomförbarhet | 1–5 | Vad skiljer 1 från 5? |
| Icke-medicinsk avgränsning | 1–5 | Vad skiljer 1 från 5? |

**Klart när:** varje kriterium har en skriven definition och en beskrivning av vad varje steg på
skalan innebär, så att två personer kan bedöma samma mikrovana lika.

---

## 4. Metodvalidering – automatiserad validering

**Ägare:** Leo

Bygg automatiserad validering, t.ex. en **"kritiker"** som körs som en separat LLM-instans
(motsvarar AI 2 – Evaluator).

- Kritikern bedömer mot samma kriterier som den manuella valideringen (se uppgift 3)
- Bör även täcka **konsekvens** och **stabilitet mellan körningar**
- Ska kunna köras mot de 50 testfallen i benchmark-filen

**Klart när:** validering kan köras automatiskt över testfallen och ge poäng per kriterium.

---

## 5. Explainability

**Ägare:** Peter (med stöd av Leo)

Beräkna hur mycket respektive input påverkat output.

- Exempel: **livsstilsprofil** vis-à-vis **hälsoprofil** – hur stor vikt fick vardera?
- Ska göra prioriteringslogiken förståelig, testbar och förbättringsbar över tid

**Klart när:** det går att visa, per genererad mikrovana, vilka input som drev prioriteringen och hur mycket.
