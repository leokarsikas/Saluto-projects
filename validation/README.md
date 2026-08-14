# Validering av mikrovanor

Kod för **uppgift 4** (metodvalidering, automatiserad) och **uppgift 5**
(explainability) i `Summer26/TASK.md`.

Uppgift 4 börjar som en **PoC**: frågan är om en LLM överhuvudtaget duger som
bedömare av mikrovanor, och om den dessutom kan föreslå bättre. Det testas
billigast i en vanlig chatbot (Claude.ai, ChatGPT, Gemini) med klistrade
prompter — ingen API-nyckel, ingen infrastruktur. Först om PoC:en faller väl ut
är det värt att automatisera.

## Kom igång

```bash
cd validation
python3 -m pytest tests -q          # 23 tester mot den verkliga benchmarken
python3 -m saluto_validation rules  # regelchecks, ingen LLM
```

Inga beroenden krävs för något av ovanstående — bara Python 3.12.

## Fas A — PoC i chatbot

### 1. Rendera en prompt

```bash
python3 -m saluto_validation prompt --testfall 1-5 --output batch_01.txt
```

Klistra in hela filen som första meddelande i en ny chatt. Den innehåller
rollen, alla kriterier med skalankare, testfallens hälso- och livsstilsprofil,
och ett strikt utdataformat (tabell + JSON) så svaret går att läsa tillbaka utan
tolkning.

Fem testfall per chatt är lagom: effektivt nog, litet nog att modellen inte
tappar kriterieankarna.

### 2. Förbättringspasset

```bash
python3 -m saluto_validation forbattring
```

Klistras in **i samma chatt** efter bedömningen. Ber modellen skriva om de
mikrovanor den själv gav 3 eller lägre, med bibehållen underfaktor. Poängsätt
sedan original och omskrivning **blint** i en ny chatt — det är testet på om
LLM:n kan förbättra, inte bara kritisera.

### 3. Fånga svaren

```bash
python3 -m saluto_validation formular --testfall 1-15
```

Ger `out/bedomningsformular.csv` med kolumnerna **Bedömare** och **Körning**, så
att spridning mellan körningar (samma modell 3 gånger) och mellan modeller
(Claude/ChatGPT/Gemini) går att räkna ut direkt ur filen.

### Vad PoC:en ska besvara

| Fråga | Hur den mäts |
| --- | --- |
| Är LLM:n **konsekvent**? | Samma testfall i 3 nya chattar. Spridning per kriterium. |
| Är den **korrekt**? | Jämförs mot manuella poäng på samma delmängd (uppgift 3). |
| Kan den **förbättra**? | Blindtest av omskrivning mot original. |

Välj 10–15 testfall spridda över alla fyra testgrupper — gränsfallen är där en
bedömare faktiskt testas.

## Vad regelcheckarna redan visar

`python3 -m saluto_validation rules` mäter det som inte behöver någon LLM:

- **Urvalsregeln är `argmin(zon)`** — lägsta zonen väljs i 130 av 132 fall.
- **Regeln förutsäger valet perfekt (65/65) när lägsta zonen är unik**, men bara
  37 av 67 vid delad lägsta zon. Tie-break-regeln är okänd. *Öppen fråga till
  Peter.*
- **51 % av alla val har noll marginal** — flera underfaktorer delade lägsta zon,
  så valet var i praktiken godtyckligt.
- **Formuleringen är en uppslagning på underfaktor** — 16 unika kosttexter av 50,
  11 för fysisk aktivitet, 9 för återhämtning.

Den sista punkten är varför kriteriet *Individualisering* är omformulerat till
att uttryckligen bedöma formuleringen och inte bara valet.

## Uppgift 5 — explainability

```bash
python3 -m saluto_validation explain
```

1. **Attribution** per mikrovana: vald zon, dess rank, och marginalen till näst
   lägsta zon.
2. **Ablation**: kör om referensregeln med respektive input maskerad.
   - Hälsoprofilen maskerad → **0 av 150 val ändras**.
   - Livsstilsprofilen maskerad → **113 av 150 val ändras (75 %)**.
3. **Valfördelning** per metabol profil som korrelationskontroll.

Svaret på Peters fråga om livsstilsprofil vis-à-vis hälsoprofil är alltså, så
här långt: **livsstilsprofilen driver allt, hälsoprofilen ingenting**. Det
gäller den urvalsregel som reproducerar benchmarkens val — om Salutos riktiga
generator väger in hälsoprofilen någon annanstans syns det inte i de 50 raderna.

## Kriterier

```bash
python3 -m saluto_validation kriterier
```

Skriver `out/kriterier.md` — samma definitioner som promptarna använder. Två
avvikelser mot `TASK.md`, båda medvetna:

- **Icke-medicinsk avgränsning** är `Ja/Nej`, inte 1–5. Det är en grind, inte en
  gradient (och Ja/Nej är vad kalkylbladet har).
- **Prioritering** är omdefinierat. Med `argmin`-regeln skulle ett kriterium som
  frågar "valdes lägsta zonen?" ge 5 överallt och inte diskriminera någonting.
  Det frågar nu om lägsta zonen var *rätt* val, givet marginalen och
  hälsoprofilen.

## Struktur

```
saluto_validation/
  data.py       CSV → Testfall/Halsoprofil/Mikrovana
  criteria.py   kriteriedefinitioner + skalankare (delas av uppgift 3 och 4)
  prompts.py    bedömarprompt — samma text i Fas A och Fas B
  rules.py      regelchecks utan LLM + referensgenerator
  explain.py    attribution, ablation, korrelationskontroll (uppgift 5)
  report.py     markdownrapporter + inklistringsformulär
  cli.py        kommandoradsgränssnitt
```

`prompts.py` är avsiktligt delad mellan faserna. Om Fas A och Fas B använder
olika promptar mäter de olika saker, och Fas A:s resultat duger inte som facit.

## Fas B — automatisering

Byggs först när PoC:en visat att en LLM-bedömare är meningsfull. Då tillkommer
`critic.py` (`Critic`-protokoll med Anthropic-backend och offline-mock) och
`stability.py` (N körningar, spridningsmått). Ingen API-nyckel finns på maskinen
idag, vilket är en av anledningarna till att Fas A är designad för att klara sig
utan.

## Öppna frågor

1. **Hur producerades de 50 rekommendationerna?** LLM, script eller för hand?
   Svaret avgör om generatorns stabilitet mellan körningar går att mäta alls.
2. **Vad är tie-break-regeln** när flera underfaktorer delar lägsta zon? Den
   avgör hälften av alla val och syns inte i datan.
3. **Ska hälsoprofilen påverka valet?** Idag gör den det inte. Är det avsiktligt
   eller en lucka?
