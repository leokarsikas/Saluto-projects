# Arbetslogg — 2026-08-13

Sammanfattning av arbetssessionen: vad som gjordes, vad som upptäcktes i datan,
vilka beslut som fattades och varför, samt vad som är kvar.

---

## 1. Utgångsläge

Mappen `Information från Peter` (numera `Summer26/`) innehöll fyra filer:

| Fil | Innehåll |
| --- | --- |
| `TASK.md` | Fem punkter från mötet, som löpande text |
| `Promptutkast_AI_Mikrovanor_Benchmark_v0.1.docx` | Syfte, input, önskat AI-resonemang, experimentarkitektur |
| `Saluto_Mikrovanor_Benchmark_50_Testfall_Populerad.xlsx` | 50 testfall |
| `questframework.pdf` | Ramverk — **skannad bild-PDF, gick inte att extrahera text ur** |

### TASK.md skrevs om

Originalet var fem rader löpande text där ägaren stod som parentes på slutet och
kriterierna separerades av en blandning av komma och en förlupen tabb (så att
"Tydlighet (1–5)	Genomförbarhet (1–5)" lästes som en enda punkt).

Omskrivet till: kontextavsnitt, en rubrik per uppgift med explicit **Ägare** och
**Klart när**, och kriterierna i tabellform. `Klart när`-raderna är förslag, inte
något som sades på mötet.

### Filformat

- CSV-exporten av kalkylbladet är utmärkt — 50 rader × 42 kolumner, semikolon,
  UTF-8, parsas rent.
- `.txt`-exporten av promptutkastet blev **sämre än `.docx`**: Word för Mac sparade
  med CR-radbrytningar (47 CR, 0 LF) och icke-UTF-8-teckenkodning, så hela
  dokumentet blev en enda rad med trasiga å/ä/ö. Rekommendation: behåll `.docx`
  eller välj UTF-8 vid export.

---

## 2. Vad datan visade (före någon kodning)

Tre observationer ur CSV:n som styrde allt efterföljande arbete:

1. **Alla 50 bedömningsrader var tomma.** Noll testfall poängsatta. Det gör
   uppgift 4 till kritisk väg, inte ett parallellt spår.
2. **Urvalsregeln är `argmin(zon)`** — lägsta zonen inom varje område valdes i
   130 av 132 fall (Kost 42/43, FA 44/45, Återhämtning 44/44).
3. **Rekommendationstexten är en uppslagning på vald underfaktor** — 16 unika
   kosttexter av 50, 11 för fysisk aktivitet, 9 för återhämtning.

Konsekvenser som togs upp direkt:

- **Prioritering (1–5) kan inte diskriminera.** Med en deterministisk regel får
  varje fall 5.
- **Individualisering och Prioritering mätte samma sak.** När texten är låst till
  underfaktorn blir "individualisering" bara en omgradering av valet.
- **Hälsoprofilen ser oanvänd ut.** Det är i praktiken svaret på uppgift 5, och
  värt att veta innan Peter bygger mätverktyg för ett bidrag som kanske är noll.

Två inkonsekvenser att lösa: `Icke-medicinsk avgränsning` är `Ja/Nej` i
kalkylbladet men `(1–5)` i TASK.md, och `konsekvens` + `stabilitet` finns i
promptutkastet men saknar kolumner i kalkylbladet.

---

## 3. Beslut under vägen

### Uppgift 4 omdefinierades till en PoC

Ursprungsplanen var en API-pipeline. Efter förtydligande från Leo blev ramen i
stället: *duger en LLM överhuvudtaget som bedömare, och kan den dessutom föreslå
bättre mikrovanor?* Den frågan besvaras billigast i vanliga chatbotar
(Claude.ai, ChatGPT, Gemini) med klistrade prompter — ingen API-nyckel, inget
maskineri, resultat samma dag.

Arbetet delades därför i **Fas A** (manuell PoC, byggd nu) och **Fas B**
(automatisering, byggs först om PoC:en faller väl ut).

### Miljön styrde designen

Ingen `ANTHROPIC_API_KEY`, ingen `anthropic`-modul, ingen `ant` CLI på maskinen.
Python 3.12 och Node 25 finns. Därför: **Fas A och alla regelchecks kräver noll
beroenden**, och Fas B:s kritiker planeras bakom ett protokoll med offline-mock
som default.

### `prompts.py` delas mellan faserna

Den prompt som klistras in för hand i Fas A är exakt den Fas B kommer att skicka
via API. Annars mäter faserna olika saker och Fas A:s poäng duger inte som facit.

---

## 4. Vad som byggdes

Allt i nya mappen `validation/`. `Summer26/` orörd som ren datamapp.

```
validation/
  README.md              hur man kör, öppna frågor
  requirements.txt       Fas A behöver inga beroenden alls
  .gitignore             out/ är regenererbart
  saluto_validation/
    data.py       CSV → Testfall/Halsoprofil/Mikrovana
    criteria.py   sju kriterier med skrivna 1–5-ankare
    prompts.py    bedömarprompt + förbättringsprompt + blindtestprompt
    rules.py      regelchecks utan LLM + referensgenerator
    explain.py    attribution, ablation, korrelationskontroll (uppgift 5)
    report.py     markdownrapporter + bedömningsformulär
    cli.py        prompt | forbattring | rules | explain | formular | kriterier
  tests/
    test_validation.py   23 tester mot den verkliga CSV:n
```

Kommandon som fungerar idag:

```bash
python3 -m pytest tests -q
python3 -m saluto_validation prompt --testfall 1-5 --output batch_01.txt
python3 -m saluto_validation forbattring
python3 -m saluto_validation formular --testfall 1-15
python3 -m saluto_validation rules
python3 -m saluto_validation explain
python3 -m saluto_validation kriterier
```

---

## 5. Resultat

### Uppgift 5 — explainability

Ablation över referensregeln, 150 mikrovanor:

| Maskerad input | Val som ändras |
| --- | --- |
| Hälsoprofilen | **0 av 150 (0 %)** |
| Livsstilsprofilen | **113 av 150 (75 %)** |

Livsstilsprofilen driver allt, hälsoprofilen ingenting. Gäller den urvalsregel
som reproducerar benchmarkens val — om Salutos riktiga generator väger in
hälsoprofilen någon annanstans syns det inte i de 50 raderna.

### Ny upptäckt: tie-break-regeln är okänd

Ett test som fallerade ärligt (i stället för att justeras) avslöjade att
referensregeln bara reproducerar 102 av 150 val exakt. Uppdelat:

| Situation | Regeln träffar rätt |
| --- | --- |
| Unik lägsta zon | **65/65 (100 %)** |
| Delad lägsta zon | 37/67 (55 %) |
| `Övrigt`-val | 0/18 |

`argmin(zon)` förutsäger valet **perfekt när lägsta zonen är unik** och nära
slumpen när den är delad. Och **51 % av alla val har noll marginal** — flera
underfaktorer delade lägsta zon. Något utanför zondatan avgör alltså hälften av
alla val.

### Kriterier

Två medvetna avvikelser från TASK.md, båda dokumenterade i `criteria.py`:

- **Icke-medicinsk avgränsning** → `Ja/Nej`, inte 1–5. Det är en grind, inte en
  gradient, och Ja/Nej är vad kalkylbladet har.
- **Prioritering** → omdefinierat till om lägsta zonen var *rätt* val, givet
  marginalen och hälsoprofilen. Den ursprungliga formuleringen hade gett 5
  överallt.

Tillagt från promptutkastet: **Konsekvens** (per testfall) och **Stabilitet**
(kräver omkörning).

---

## 6. Öppna frågor

1. **Hur producerades de 50 rekommendationerna?** LLM, script eller Peter för
   hand? Avgör om generatorns stabilitet mellan körningar går att mäta alls.
   *Blockerar stabilitetsmätning.*
2. **Vad är tie-break-regeln** vid delad lägsta zon? Avgör hälften av alla val
   och syns inte i datan.
3. **Ska hälsoprofilen påverka valet?** Idag gör den det inte. Avsiktligt eller
   en lucka?
4. **`questframework.pdf`** är en skannad bild-PDF och har inte kunnat läsas.
   Behövs OCR, eller finns en textversion?

---

## 7. Nästa steg

- **Kör Fas A**: 10–15 testfall spridda över alla fyra testgrupper (30 Typisk,
  10 En dominerande faktor, 5 Två tydliga faktorer, 5 Extrem/gränsfall),
  3 upprepningar per modell, 3 modeller, plus förbättringspasset med blindtest.
- **Poängsätt manuellt** samma delmängd (uppgift 3) — utan facit går LLM-bedömarens
  korrekthet inte att mäta, bara dess konsekvens.
- **Utvärdera**: spridning mellan körningar, överensstämmelse mot manuella poäng,
  andel omskrivningar som slår originalet, skillnad mellan modeller.
- **Fas B** byggs först därefter: `critic.py` (protokoll + Anthropic-backend +
  offline-mock) och `stability.py`.

### Ej gjort

- Fas B — medvetet uppskjutet tills PoC:en visat att en LLM-bedömare är meningsfull.
- Inga commits gjorda. Repot har fortfarande noll commits och datafilerna ligger
  staged.
- Placering av inkomna LLM-svar var på väg att sättas upp (`fas_a/svar/` plus ett
  `importera`-kommando som läser JSON-blocket ur svaret) men hann inte byggas.

---

## 8. Tillägg: API-körning mot Bedrock

Ett första LLM-svar finns nu inkommet för hand: `chat-response/gemini3_1_pro.json`
(Gemini 3.1 Pro, bedömningar per testfall och område). Importkommandot som ska
läsa in det är fortfarande inte byggt.

### `validation/kor_sonnet.py`

Fristående skript — **inte** kopplat till `saluto_validation`. Läser en promptfil
(t.ex. `batch_01.txt`), skickar den till Claude Sonnet 5 på Amazon Bedrock och
skriver ut svaret. Flaggor: `--out`, `--max-tokens`, `--effort`, `--region`.

Detaljer som är specifika för Bedrock och lätta att missa:

- Modell-ID:t är `anthropic.claude-sonnet-5` — utan `anthropic.`-prefixet blir det 400.
- Klienten är `AnthropicBedrockMantle` (Messages-API-endpointen), inte den äldre
  `InvokeModel`-vägen. `aws_region` måste anges, det finns ingen default.
- Skriptet strömmar och hämtar svaret med `.get_final_message()` — annars slår
  långa svar i HTTP-timeout.
- Ingen `temperature`/`top_p`: Sonnet 5 avvisar dem med 400. `--effort` styr i stället.
- `stop_reason == "refusal"` kollas före `content` läses — Sonnet 5:s klassificerare
  kan avböja med HTTP 200 och tomt innehåll.

### Miljö

`validation/.venv/` med `anthropic[bedrock]` 0.122.0 och `python-dotenv`.
Nyckeln ligger i `validation/.env` (gitignorerad) som `AWS_BEARER_TOKEN_BEDROCK`
plus `AWS_REGION`; SDK:n läser variabeln själv och skickar den som
`Authorization: Bearer`. Nyckeln finns inte i någon `.py`-fil.

`.env.example` som mall är **inte** skapad än.

### Status: blockerad på modelltillgång

Autentiseringen fungerar. Två fel längs vägen, båda upplysande:

| Fel | Betydelse |
| --- | --- |
| `401 Credential should be scoped to a valid region` | Bedrock-nyckeln är regionsbunden och matchade inte den region anropet gick till. Löst genom att sätta rätt `AWS_REGION`. |
| `403 anthropic.claude-sonnet-5 is not available for this account` | Anropet nådde fram — det är alltså inte ett nyckelproblem. Modellen är inte påslagen för kontot, eller inte utrullad i den regionen. |

Nästa steg: begär modellåtkomst i AWS-konsolen (Bedrock → Model access, samma
region), eller lista vad kontot faktiskt har:

```bash
aws bedrock list-foundation-models --region <region> \
  --query "modelSummaries[?providerName=='Anthropic'].modelId" --output table
```

Om Sonnet 5 inte finns där är valet en annan region eller en annan modell.
Modell-ID:t är i dag en konstant i skriptet — en `--model`-flagga är föreslagen
men inte byggd.
