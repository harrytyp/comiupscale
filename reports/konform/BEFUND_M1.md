# Befund M1: Messung aus dem Zeichenweg (HD_DEBUG-Maske)

Branch `m1-messpfad` von `origin/main` (`264ac83a`, nach `git fetch` nachgezogen),
Lane `/opt/data/worktrees/comi-b`. Kein Push, kein Merge. Grundlage:
`docs/MASKEN-MODELL.md` Etappe 1, `docs/RENDER-RULES.md` unveraendert befolgt
(Regel 1/2 im Code nicht angefasst).

## Zaehhlung vorher / nachher (`scummvm/fork/engines/scumm/gfx.cpp`)

- Vorher (beim Start erneut gezaehlt): `grep -c getenv` = **83 Zeilen**,
  `grep -o getenv | wc -l` = **92**, davon 63 verschiedene Literal-Namen
  plus die `getenv(name)`-Stellen im einmaligen `actorFlags`-Fueller.
- Nachher: **31 Zeilen / 31 Treffer** (Ziel hoechstens 45 erreicht).
  Rest: Masken-Builder 2 (`HD_DEBUG` + Schleife ueber die Namenstabelle),
  Werte-Builder 25 (ein `getenv` je Wert-Schalter), 4 Kommentare.
  Die restlichen Aufrufe laufen nur einmal je Init (Builder) - keiner mehr
  pro Pixel, Objekt, Opcode oder Frame.

## Umbau

Einzige Code-Datei: `scummvm/fork/engines/scumm/gfx.cpp`.

- `HD_DEBUG`-Bitmaske (uint64, Bitnummer je Boolean-Name in einer Tabelle):
  einmal beim ersten Zugriff als `static const` gebaut. Die Einzelvariablen
  (z. B. `HD_TRACE_INVBOARD=1`) setzen weiter ihr Bit, die Sichtlaeufe bleiben
  unveraendert; `HD_DEBUG=<zahl>` (dezimal/hex) setzt dieselben Bits direkt.
  52 Boolean-Namen, Bit 0..51.
- Wert-Schalter (Pfade/Zahlen: `HD_DUMP_DIR`, `HD_MOUSE_AT`, `HD_PF_SET`,
  `HD_SUPPRESS_OBJ`, `HD_CAPTURE_*`, `HD_SPAN_MARGIN` u. a., 25 Namen) einmalig
  im `static const HdEnvValues`-Cache mit denselben Vorgaben wie vorher
  (z. B. `HD_PF_ASYNC` 32, `HD_CAPTURE_STEP` 3, `HD_DUMP_MAX` 200).
  Vorgabe war ueberall die bisherige (`!= nullptr` bzw. `atoi`-Wert bzw.
  Default), kein Name neu, keiner umbenannt.
- Ersetzt wurden alle Stellen, die mindestens einmal pro Frame laufen, und
  sicherheitshalber auch die bereits `static const`-gecachten (fuer die
  Textzahl): Bildpunktpfad (Step-2-FG-Tint/Dreck, Maskenpruefung je Objekt),
  Objektpfad (Step 2.5/2.6: `HD_TRACE_OBJ`, `HD_SUPPRESS_OBJ`,
  `HD_OBJ_TREFFER_MIN`, `HD_VERIFY_OBJECTS`, `HD_OBJ_QUEUE`, `HD_PF_*`,
  `HD_TRACE_INVBOARD`, `HD_TRACE_66`), Frame-Pfad (`drawDirtyScreenParts`,
  `updateDirtyScreen`, Cursor, Dump/Capture am Ende von `renderHDComposite`,
  `HD_TRACE_EFFEKT`-Makro) und der `actorFlags`-Fueller (E6) selbst.
  Zuordnung je Aufruf aus der umgebenden Schleife/Funktion im Code gelesen;
  ein eigenes Laufzeit-Histogramm je Einzelstelle wurde nicht erhoben.

Nicht angefasst: `docs/RENDER-RULES.md`-Regeln, `hd/`,
`config/object_map.json`, Produktionspack, `state.json`, generierte Pfade.
Fremd-dirty `reports/konform/issue56/run_56_measure.sh` (vorbestehend)
nicht committet; Messartefakte unter `reports/sicht/m1-*` bleiben uncommittet.

## Messung

Gleicher Lauf vorher/nachher (Raum 85, `HD_DUMP_SEQ=1`, `HD_DUMP_AT=20`,
`HD_FIXED_DELTA=50`, `--boot-param=85`, Abbruch bei >=33 HD-Frames;
Vorher-Binary = Haupt-Repo-Build von `origin/main` bzw. Lane-Build vor dem Umbau):

| Lauf | Frames (h*.ppm) | GETENV_CALLS |
|---|---|---|
| vorher | 35 | 5332 |
| nachher | 35 | 2246 |

Zusaetzlich Caller-attribuierte Zaehlung (LD_PRELOAD, Adressbereiche der
Zeichenfunktionen aus `nm`): Nachher `HOT_GFX=1, BUILDER=78` in beiden
Laeufen (35 Frames und 60 s / 131 Frames, TOTAL 6421). Die 78 Builder-Aufrufe
sind der einmalige Init (52 Flag-Namen + `HD_DEBUG` + 25 Werte). Der eine
`HOT_GFX`-Treffer ist `actor.cpp:51` (`static const`, einmalig, gleichnamige
Hilfsfunktion ausserhalb von `gfx.cpp`). Zuwachs im Zeichenweg nach dem Init:
**0**, unabhaengig von der Framezahl. Der Rest von TOTAL waechst mit der
Laufzeit ausserhalb des Zeichenwegs (u. a. `script.cpp` je Scriptstart) und
gehoert nicht zu `gfx.cpp`.

Bild: `h00000.ppm` bis `h00032.ppm` vorher = nachher, **33/33 md5 identisch**,
0 Abweichungen (Liste wie E8, z. B. `h00000 d67beb84...`).

## Sichtpaare und Regress

`autopilot/sicht.sh`, Lane-Binary nachher gegen Haupt-Binary vorher:

- Raum 19: Korrelation 0.967 (sicher), `diff_share` 0.1903 -> 0.1898.
- Raum 30: Korrelation 0.978 (sicher), `diff_share` 0.1937 -> 0.1939.

Die kleinen Differenzen kommen aus der Paar-Frame-Wahl (Animationsstand
je Laufzeit), nicht aus dem Umbau (Raum-85-md5 oben ist framegleich).
`harness/regress.py` gegen `reports/sicht` der Lane (Baseline
`/opt/data/projects/comi-hd/harness/baseline.json`): Exit 0,
"33 Baseline, 38 jetzt, 5 neu (19, 30, 65, 66, 67), keine Regression".

## Offen

- `OTHER`-Rest waechst weiter ausserhalb von `gfx.cpp` (u. a. `script.cpp`
  `runScript`, `scumm.cpp` je Frame). Das ist nicht Teil von M1; die
  45er-Zielzahl betraf `gfx.cpp` und ist mit 31 erreicht.
- Naechste Etappe laut MASKEN-MODELL waere die Alpha-Regel hinter
  `HD_LAYER_MODEL` (Etappe 2) - in diesem Lauf nicht angefasst.
