# Befund #47i – Doppelte Cabana im Melder-Savegame: Engine-Doppelzeichen oder Spielinhalt?

Stand 2026-12-06, Lane `comi-b`, Branch `fix/lane-b47i`, Basis `origin/main` =
`8448a512`. Reine Messung, kein Fix, kein Eingriff in Zeichenweg oder Assets.

## Kurzantwort

Die doppelte Cabana ist **kein Doppelzeichen derselben ID** im HD-Pfad. Sie ist
**Spielinhalt**: die Huetten liegen in dem einen Hintergrundbild
`hd/backgrounds/0026_bchclub.png`. Der Screenshot „double cabana“ ist Raum 26
(`bchclub`, Kamerax=0). In Raum 26 werden weder ein Cabana-Kostuem noch ein
Cabana-Raumobjekt gezeichnet; gezeichnet werden nur die Akteure Guybrush/Elaine
und die zwei Oel-Flaschen-IDs `669`/`678`. **Der Code bleibt unveraendert.**

## 1. Anhaenge und Savegame

Angehaengte Dateien aus Issue #47 (Kommentar 2026-12-06T12:04:41Z) liegen unter
`reports/konform/issue47i/`:

- `comi.zip` -> `comi_zip/comi.s16` (Savegame, Slot 16)
- `hd_state.zip` -> `hd_state_zip/hd_state.log` (Statusfenster, 231 Laeufe)
- `ScummVM.Status.Window.double.cabana.txt` (Konsolenausgabe)

Das Savegame wurde fuer den eigenen Lauf nach
`reports/konform/issue47i/saves/comi.s16` (Lauf: `run_room26/saves/comi.s16`)
kopiert. Produktionspack und `release/linux/saves` blieben unberuehrt.

## 2. Screenshot gehoert zu Raum 26

Der Screenshot `double cabana` (2580x1929, Anhang
`f2afa3b9-1e2e-4a39-a9f0-852e4e6fda2a`) wurde unabhaengig gegen alle
HD-Hintergruende gematcht:

```
python3 reports/konform/issue47i/match_screenshot_47i.py
```

```
14.681  0026_bchclub.png   x=0
14.681  bg_0026.png        x=0
46.649  0065_gestroom.png  x=0   (naechster anderer Raum)
```

Bester Treffer ist Raum 26 bei Kamerax=0, Abstand zum naechsten Raum 31.97
(`reports/konform/issue47i/screenshot_match_47i.txt`).

## 3. Angehaengtes Statusfenster (ohne Spielstart)

`hd_state.log` ist sitzungsbewusst ausgewertet (F springt bei jedem der 231
Laeufe auf 0 zurueck):

```
python3 reports/konform/issue47i/analysiere_trace_47i.py \
  --state reports/konform/issue47i/hd_state_zip/hd_state.log --room 26
```

Ergebnis fuer den Melder-Lauf (letzte Sitzung, Raum 26 ab `F=26901`, HIT-Frames
`26910..29910`):

- 101 HIT-Frames, nur `actor=1 costume=0002` (201 Zeilen) und
  `actor=2 costume=0154` (293 Zeilen).
- **Kein Cabana-Kostuem** in Raum 26.
- `(Frame,Akteur,Kostuem)`-Paare mit mehr als einer Zeile: 148, aber
  **gleiche Cel an mehreren Positionen: 0** und **exakt gleiche Cel+Position
  mehrfach: 0**. Die Mehrfachzeilen sind also verschiedene Glieder/Cels einer
  Figur, keine Doppelung.
- Alle 12 Sitzungen mit Raum 26 zeigen dasselbe Bild: nur `0002`/`0154`
  (in einigen Laeufen zusaetzlich `actor=50 costume=0001`), nie eine Cabana.

Vollstaendige Ausgabe: `reports/konform/issue47i/trace_room26_summary.txt`.

Grenze dieser Spur: sie hat keine `DRAW raumobj`-Zeilen und schreibt
`costume HIT` nur alle 30 Frames. Deshalb der eigene Lauf.

## 4. Eigener Lauf mit voller Zeichenspur

```
bash reports/konform/issue47i/run_room26.sh
```

Lauf: `HD_LOAD_SLOT=16`, `HD_TRACE_DRAW=1`, `HD_TRACE_ACTORS=1`,
`HD_CAPTURE_ROOM=26`, `HD_DUMP_SEQ=1`, `HD_DUMP_REF=1`, `HD_EXIT_AFTER=120`.
Das Savegame laedt direkt in Raum 26. 36 HD- und 36 8-Bit-Dumps
(`cam.txt`: `ref=640x480`) wurden geschrieben.

Zaehlung (N = DRAW-Zeilen, M = verschiedene Boxen, K = Eigentuemer):

```
python3 reports/konform/issue47i/analyze_47i.py \
  --state reports/konform/issue47i/run_room26/hd_state.log --room 26 \
  --csv reports/konform/issue47i/zaehlung_room26.csv \
  --summary reports/konform/issue47i/zusammenfassung_room26.txt
```

Raum 26, Frames mit Draw `14..119` (106 Frames):

| Typ | ID | N pro Frame | M HD-Boxen | M 8-Bit-Boxen | K | exakte Doppelung |
|---|---|---|---|---|---|---|
| Kostuem | 0002 (actor=1) | 2 | 2 | 2 | 1 | 0 |
| Kostuem | 0154 (actor=2) | 1 (70x) / 4 (36x) | = N | = N | 1 | 0 |
| Raumobjekt | 669 | 1 | 1 | 1 | 1 | 0 |
| Raumobjekt | 678 | 1 | 1 | 1 | 1 | 0 |

- **Kein Cabana-Kostuem und kein Cabana-Raumobjekt** unter den Draws.
- `M(HD) == M(8-Bit)` in allen 424 Zeilen; die 8-Bit-Boxen wurden also
  identisch mit den HD-Boxen gezaehlt.
- `N > K` erscheint nur bei den mehrgliedrigen Akteuren `0002`/`0154`; deren
  Zeilen haben aber verschiedene Cels und verschiedene HD-Boxen
  (`exakte Doppelung = 0`), sind also keine Doppelzeichnung.
- Die beiden Raumobjekte `669`/`678` (Tanning-Oil plus nicht-anfassbare Kopie)
  sind **zwei verschiedene IDs** an derselben Box — Spielinhalt, keine
  Doppelung derselben ID.

## 5. Huetten sind Hintergrund in beiden Ebenen

```
python3 reports/konform/issue47i/pixel_region_47i.py
```

Summe |RGB| auf `h00000.ppm` (HD) gegen `r00000.ppm` (8 Bit) sowie gegen
`hd/backgrounds/0026_bchclub.png`:

| Region | HD vs 8 Bit | BG-Asset vs 8 Bit | BG-Asset vs HD |
|---|---:|---:|---:|
| rechts-oben (Huetten) | 11.48 | 11.44 | **0.27** (max 3, 0 Px > 60) |
| rechts-unten (Huetten) | 10.44 | 10.53 | **0.46** (max 3, 0 Px > 60) |
| global | 16.51 | 24.33 | 12.38 |

In den Huettenflaechen ist der HD-Dump praktisch pixelgleich mit dem einen
Hintergrund-Asset, und das 8-Bit-Bild zeigt dieselben Flaechen. Die Huetten
kommen also aus dem **einen** Hintergrundbild, nicht aus einem zusaetzlichen
HD-Draw.

## Urteil

- Fuer Raum 26 gibt es **keine Cabana-ID** unter den HD-Zeichenaufrufen. Damit
  gibt es fuer die Cabana auch kein `N > K` und keine Doppelung derselben ID.
- Die sichtbaren zwei Huetten sind Bestandteil des einzelnen Hintergrundbildes
  `0026_bchclub.png` (Spielinhalt/Asset), das einmal gezeichnet wird. Das
  8-Bit-Bild enthaelt dieselben Huetten.
- Die einzigen gleichen Boxen mit zwei Eintraegen sind `669`/`678`, zwei
  **verschiedene** Objekt-IDs (Oel-Flasche plus untouchable-Kopie). Das ist der
  vorgesehene Spielinhalt, nicht der Cabana-Fall.

**Ergebnis: Spielinhalt, kein Engine-Doppelzeichen im HD-Pfad. Der Code bleibt
unveraendert; es gibt aus dieser Messung keinen Fix.**

## Grenzen

- Das angehaengte Statusfenster enthaelt keine `DRAW raumobj`-Zeilen und tastet
  `costume HIT` nur alle 30 Frames ab; der eigene Lauf deckt 106 Frames ab.
- Ob das Hintergrund-Asset inhaltlich genau zwei Huetten zeigen soll, ist eine
  Asset-/Inhaltsfrage und ohne Asset-Tausch nicht entschieden. Belegt ist nur:
  beide Huetten stecken in der einen Hintergrundebene, nicht in einem zweiten
  HD-Draw.
- Der Screenshot-Match arbeitet auf Grauwerten bei 1/8-Aufloesung; er ordnet den
  Screenshot dem Raum zu, beurteilt aber nicht die Zeichenabsicht.

## Rohdaten / Nachrechnen

- Skripte: `reports/konform/issue47i/analyze_47i.py`,
  `analysiere_trace_47i.py`, `match_screenshot_47i.py`, `pixel_region_47i.py`,
  `run_room26.sh`
- Zaehlung: `reports/konform/issue47i/zaehlung_room26.csv`,
  `zusammenfassung_room26.txt`
- Statusfenster: `reports/konform/issue47i/trace_room26_summary.txt`
- Screenshot-Match: `reports/konform/issue47i/screenshot_match_47i.txt`
- Pixelvergleich: `reports/konform/issue47i/pixel_region_47i.txt`,
  `cabana_region_hd_bg_vs_hd_vs_8bit.png`
- Eigener Lauf: `reports/konform/issue47i/run_room26/hd_state.log`,
  `run.log`, `dumps/frames.txt`, `dumps/cam.txt`,
  `dumps/h00000.ppm`, `dumps/r00000.ppm`
- Savegame: `reports/konform/issue47i/saves/comi.s16`
