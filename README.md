# Banläggaren

Ett verktyg som föreslår orienteringsbanor utifrån en OCAD-karta, en svårighetsgrad, en banlängd och en vald start och ett valt mål. Förslagen kontrolleras mot regler som bygger på SOF:s riktlinjer för banläggning, och banläggaren granskar och justerar sedan.

> **Status:** prototyp. Koden i `prototyp/` är skriven för att testa idén på en karta (Tumba-Tullinge, 1:15 000) och är inte ännu ett färdigt program. Se [docs/arkitektur.md](docs/arkitektur.md) för planen framåt.

## Vad prototypen kan

- Läsa OCAD 12-filer direkt: symboler (ISOM 2017), ytor, linjer, punkter och bézierkurvor.
- Göra om kartan till en löpbarhetsmodell (rutnät på 2,5 m) där varje symbol har ett tempovärde, och vatten, byggnader, förbjudna områden, stup och opasserbara staket är hinder.
- Bygga en graf av stigar och vägar.
- Lägga **vit** bana: kontroller i stigkorsningar, högst tre valsituationer per sträcka, ingen stig två gånger.
- Lägga **orange** bana: kontroller på tydliga terrängföremål med uppfångare bakom och inläsningspunkt före, plus analys av vägval.
- Ta emot start och mål som indata.
- Rita banan på kartan (ISOM-mått på kontrollringar och starttriangel) och exportera till IOF XML 3.0.

## Kom igång

```bash
pip install -r requirements.txt
export BANLAGGAREN_KARTA=/sökväg/till/karta.ocd
cd prototyp
python3 build.py          # rastrerar kartan (layers.pkl)
python3 course.py         # stignät och löpbarhet (net.pkl)
python3 search.py         # vit bana (best.pkl)
python3 render.py         # bild + analys av vit bana
python3 export.py         # IOF XML för vit bana
python3 orange_prep.py    # kontrollkandidater och kostnadsmatris för orange (tar några minuter)
python3 orange_search.py  # orange bana
python3 orange_render.py  # bild, vägvalsanalys och IOF XML för orange
```

**Kända begränsningar:** kartans utbredning (`X0,X1,Y0,Y1` i `raster.py`) och sökfönstret (`WX0..WY1` i `course.py`) är hårdkodade för testkartan. Höjd och stigning används inte än. Kontrollbeskrivningarna är grova.

## Regler

Reglerna per svårighetsgrad ligger i `regler/` som läsbara YAML-filer, så att de kan diskuteras och justeras av banläggare. I prototypen finns samma värden fortfarande i koden (`RULES` i `search.py` och `orange_search.py`); nästa steg är att läsa dem från filerna.

## Kartfiler

Lägg **inte** upp kartfiler (`.ocd`, `.omap`) eller bilder av kartan i det här repot. Kartor ägs normalt av klubben och repot är publikt. `.gitignore` utesluter dem.
