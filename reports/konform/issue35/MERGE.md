# Issue #35 – Merge build/35-cursorzelle

Merge-Commit `3fb252b9` (--no-ff auf `25f1def6`), Branch `build/35-cursorzelle` (`777c688e`, 4 Commits).
Fix: `cursor.cpp` `updateCursor` haelt 1-Byte-Cursor als CLUT8, `gfx.cpp` `hdDrawCursorInto` nimmt `_currentPalette` als Paletten-Fallback; `getenv` in gfx.cpp 21 unveraendert.

- Sichtpaar `reports/sicht/35-cursorzelle` (h00009/r00009, 80x56-Fallback ohne HD-Systemcursor-Asset), `ausrichtung.txt` sicher, `meta.json` room 9, kein `ersatzpaar`.
- Vision-Gate `35-20261219-223740`: Exit 0, `status: bestanden`, Fenster 110,40,240,150, Primary ja, Cross ja (`beide Modelle einig: ja`); `ergebnis.json` und `montage.png` unter `reports/sicht/35-cursorzelle/vision_gate/`.
- Build auf main: `flock build.lock make -j1` rc 0. Regress: 33 Baseline, 38 jetzt, 5 neu, keine Regression, Exit 0.
- `git grep` auf main: `fallbackPal` in gfx.cpp:1853/1862, `createFormatCLUT8` in cursor.cpp:590.
- Score 2026-12-19T22:46Z: COMI 6 offene Issues (vorher 7), 982 HD-Objekte, 0 fehlende State-Dateien; WARNUNG neuester Dump ueberwiegend schwarz (2.6 % heller als 16), PSP matched 5/5 (G1 erfuellt, G2 nur Teilziele, G3 offen).
- Issue #35 geschlossen mit 3-Satz-Kommentar.
