# Befund Issue #54 – Raumobjekte verschwinden beim Oeffnen des Inventars

Lane C, Branch `fix/lane-c54a`, Basis `origin/main` = `343f6083`.
Auftrag: Urteil je genanntem Objekt (Raum 22 Fass, Raum 26 Oel, Raum 14 Plaque):
verschwindet es beim Inventaroeffnen auch im 8-Bit-Original (Vorlagenverhalten)
oder nur im HD-Komposit (Engine-Fehler)? Dazu Sichtseite `reports/sicht/54/`.

## Ausgangslage (aus dem Auftrag, nicht neu gemessen)

- #53af (seit 14:29 auf main): Raum 14, Plaque `fortbase-elaine-plaque`
  (HD-Objekt 383) wird beim Oeffnen auch im 8-Bit-Bild zu 93,7 % ersetzt
  (`same=6,3 % chg=93,7 % mean_abs=83,49`). Das Brett liegt dort also im
  Original davor. Rohdaten im Lane-Baum:
  `reports/konform/issue53/af/before/dumps/r00069.ppm` (geschlossen),
  `r00084.ppm` (offen), `h00084.ppm` (HD, offen), Kamera `sdX=262`,
  Zaehlskript `reports/konform/issue53/af/analyse_53af.py`.
- #47i (seit 14:32 auf main): Raum 26 = `bchclub`, Kamera x=0. Savegame-Slot 16
  liegt unter `reports/konform/issue47i/saves/comi.s16` und laedt direkt in
  Raum 26. Dort werden in Frames 14..119 nur die Kostueme `0002`/`0154` und die
  Oel-IDs `669`/`678` gezeichnet; die Huetten sind Hintergrund. Beleg:
  `reports/konform/issue47i/zaehlung_room26.csv`, `BEFUND_47i.md`.
- Dass 8-Bit-Vorlage und HD-Komposit in den Huettenflaechen praktisch gleich
  sind, ist in `reports/konform/issue47i/pixel_region_47i.txt` gemessen.

## Ergebnis

_wird nach der Messung eingesetzt._

## Zaehlbefehl

_wird nach der Messung eingesetzt._

## Grenzen

_wird nach der Messung eingesetzt._
