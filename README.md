# Banläggaren

Ett verktyg som föreslår orienteringsbanor utifrån en OCAD-karta, en svårighetsgrad, en banlängd och en vald start och ett valt mål. Förslagen kontrolleras mot regler som bygger på SOF:s riktlinjer för banläggning, och banläggaren granskar och justerar sedan.

> **Status:** tidig version (0.1). Fungerar från kommandoraden. Webbgränssnitt är planerat, se [docs/arkitektur.md](docs/arkitektur.md).

## Vad det kan

- Läsa OCAD 11/12-filer direkt: symboler (ISOM 2017), ytor med hål, linjer, punkter och bézierkurvor. Kartans utbredning hittas automatiskt.
- Bygga en terrängmodell (rutnät på 2,5 m): tempo per symbol, hinder (vatten, byggnader, förbjudna områden, stup, staket), stignät, uppfångare och kontrollkandidater. Modellen sparas i `.cache/` så att den bara byggs en gång per karta.
- Lägga banor från **vald start till valt mål** (eller mål vid start) för de nivåer som finns i `regler/` – just nu **vit** och **orange**.
- Ta fram flera olika förslag, förbättra dem stegvis och rangordna dem (längd, variation, terrängkontroller, vägval, inga korsande eller överlappande sträckor).
- Analysera varje sträcka: bästa väg, vägvalsalternativ, valsituationer och varningar.
- Rita banan på kartan med ISOM-mått och exportera till IOF XML 3.0 (Purple Pen, OCAD) och JSON.

## Kom igång

Kräver Python 3.10 eller senare.

```bash
pip install -r requirements.txt

# Fakta om kartan (bygger och sparar terrängmodellen första gången, ca 15 s)
python -m banlaggaren info karta.ocd

# Tre förslag på orange bana, ca 3 km, start och mål i kartmillimeter
python -m banlaggaren lagg karta.ocd --niva orange --langd 3000 \
    --start=-396.0,-403.0 --mal=-404.2,-403.3 --forslag 3 --ut resultat/
```

Start och mål anges i kartans koordinater i millimeter, samma som OCAD visar och som IOF XML använder. Utelämnas `--mal` hamnar målet vid starten.

I `resultat/` hamnar för varje förslag en bild med banan, en bild med vägval (blått = bästa väg, rött = alternativ högst 15 % långsammare) och en JSON-fil med sträckor och varningar, plus en gemensam IOF XML-fil.

**Tidsåtgång** på en vanlig dator: vit cirka 1 minut, orange 5–8 minuter (avståndsberäkningen mellan alla kontrollkandidater är det som tar tid).

## Var körs koden?

GitHub **lagrar** koden, men kör den inte som ett program. Det finns tre sätt att köra den:

1. **På din egen dator** – installera Python, ladda ner repot och kör kommandona ovan. Enklast för att testa.
2. **I GitHub Codespaces** – en dator i molnet som öppnas direkt i webbläsaren från repot (knappen *Code → Codespaces*). Gratiskonton får ett antal timmar per månad.
3. **På en server** – när webbgränssnittet finns körs det som en webbtjänst hos en molnleverantör (t.ex. Render, Fly.io eller en egen server), och då når man det från vilken webbläsare som helst.

## Regler

Reglerna per nivå ligger i `regler/` som läsbara YAML-filer och läses vid varje körning. Ändra ett värde (t.ex. `max_valsituationer_per_stracka`) och kör igen. En ny nivå läggs till genom att skapa en ny fil med samma nycklar; `typ: ledstang` ger kontroller längs stigar, `typ: terrang` tillåter kontroller på terrängföremål med krav på uppfångare och inläsningspunkt.

## Kodens delar

| Fil | Gör |
| --- | --- |
| `banlaggaren/ocad.py` | läser OCAD-filen |
| `banlaggaren/symbols.py` | ISOM-symboler grupperade efter betydelse och tempo |
| `banlaggaren/terrain.py` | terrängmodell och cache |
| `banlaggaren/rules.py` | läser `regler/*.yaml` |
| `banlaggaren/planner.py` | söker och förbättrar banor |
| `banlaggaren/analysis.py` | bästa väg, vägval, varningar |
| `banlaggaren/render.py` | kartbild med bana |
| `banlaggaren/export.py` | IOF XML och JSON |
| `banlaggaren/__main__.py` | kommandoraden |

## Kända begränsningar

- Höjd och stigning används inte än.
- Kontrollbeskrivningarna är grova (t.ex. "Stigkorsning") och saknar IOF-symboler.
- Kartor med ISOM 2000-numrering kan tolkas fel.
- Ingen kontroll i terrängen – banläggaren måste alltid se kontrollplatserna själv.

## Kartfiler

Lägg **inte** upp kartfiler (`.ocd`, `.omap`) eller bilder av kartan i det här repot. Kartor ägs normalt av klubben och repot är publikt. `.gitignore` utesluter dem.
