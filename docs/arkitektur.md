# Arkitektur och plan

## Princip

Vanlig kod sköter geometrin (karta, löpbarhet, rutter, mått). Reglerna ligger i läsbara filer. En AI-modell kan användas för att resonera om kvalitet, förklara förslag och tolka nya regeldokument, men varje regel som går att mäta kontrolleras med kod.

## Delar

1. **Kartläsare** – OCAD (.ocd) nu, OpenOrienteering Mapper (.omap/.xmap) senare. Ut: symboler, objekt, georeferens, skala.
2. **Terrängmodell** – löpbarhetsrutnät, hinder, stignät (graf), kontrollkandidater, uppfångare. Beräknas en gång per karta och sparas.
3. **Regelmotor** – läser `regler/*.yaml`, kontrollerar en bana sträcka för sträcka och ger varningar.
4. **Sökning** – tar nivå, längd, start och mål och ger N förslag med poäng.
5. **Export** – IOF XML 3.0 (Purple Pen, OCAD), PDF.
6. **API** – t.ex. FastAPI: ladda upp karta, hämta kartbilder, lägg banor, kontrollera en ändrad bana, exportera.
7. **Webbgränssnitt** – karta med zoom, klicka ut start och mål, jämför förslag, dra kontroller och få regelvarningar direkt.

## Nästa steg

1. ~~Gör prototypen till ett paket utan hårdkodade fönster och sökvägar.~~ Klart i 0.1.
2. ~~Läs reglerna från `regler/*.yaml`.~~ Klart i 0.1.
2b. Snabba upp avståndsberäkningen för terrängnivåer (orange tar 5–8 min).
3. Räkna stigning från höjdkurvorna och använd den i löpbarheten.
4. Vikta vägval tyngre för orange och svårare nivåer.
5. Lägg till gul, violett, blå och svart nivå.
6. API och första versionen av webbgränssnittet.
