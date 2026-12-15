# Befund #64c - Kessel-Blitz bleibt im HD-Mass

Branch `fix/blitz64` von `origin/main` (`3adfbd6f`). Kein neuer `getenv`-Schalter, kein neues
`-D`, kein HD-Asset, kein `hd/`-Pfad geaendert. `docs/RENDER-RULES.md` enthaelt keine Regel
gegen Video-Skalierung (nur Regeln 1/2 zu Objekten/Schatten). `grep -c getenv gfx.cpp` = 21.

## Vorher (reproduziert)

Melder-Video `reports/konform/issue64/video_frames/` mit `measure_flash.py`:

```
f0237 recon=5.90  f0238 recon=4.59 (d_recon=-1.30)  f0250 recon=4.64  f0272 recon=4.55
f0273 recon=5.86 (d_recon=+1.31)
```

Also f0238-f0272 = 35 Frames 8-Bit-Signatur wie in BEFUND_64.

Eigener Lauf `runscript 416` in Raum 30 (`HD_TRACE_EFFEKT=1`, `HD_SMUSH_DUMP`):
`F=167 EFFEKT startVideo script=416 off=636 room=30 file=zap010.san`, 20 angezeigte Bilder
(2560x1920) vor dem Fix. 4x4-Bloecke konstant: **100,00 %** (reine Nachbarvervielfachung).
Messung wie `measure_flash.py` auf 1400x1050 (Spielbereich): **recon 0.707, normsharp 0.0390**.
Zusaetzlich Bildschirmaufnahme 10 fps waehrend des Blitzes (Rahmen 144-182): HD-Raum
recon 2.89/normsharp 0.0767 -> Video recon 0.42/normsharp 0.0282 -> HD-Raum 2.85/0.0767.
Dumps: `reports/konform/issue64c/vorher/` (grosse Laufdumps ungetrackt).

## Aenderung

Eine Ursache: die SMUSH-Videobilder wurden im HD-Pfad nur per Nachbarvervielfachung
gestreckt. Neu skaliert `hdScaleSmushFrame()` die Videoframes im HD-Mass des Hintergrunds
(2560x1920) mit Lanczos3 und maessiger Unscharf-Maske (Box 9x9, Staerke 1.5):

- `scummvm/fork/engines/scumm/gfx.cpp:2292` (Implementierung, an/um die SMUSH-Waechter
  `:2560` und `:2742` in `renderHDComposite()`)
- `scummvm/fork/engines/scumm/smush/smush_player.cpp:1461` (Aufruf im bestehenden
  `_hdScale > 1`-Zweig statt der 4x-Nachbarschleife; Deklaration `:1215`)

Die beiden `isSmushActive()`-Waechter in `renderHDComposite()` bleiben: sie verhindern, dass
der HD-Raum das Videobild uebermalt.

## Nachher

Derselbe Lauf (5 angezeigte Videobilder; die aufwendigere Skalierung laesst die
Headless-Skip-Logik des Motors mehr Quellbilder ueberspringen): konstante 4x4-Bloecke
**26,48 %** (nur echte Flaechen, keine 4x4-Rasterkanten mehr; vorher 100 %), **recon 1.649,
normsharp 0.0857** im Mittel (vorher 0.707 / 0.0390). Kein 640x480-Nachbar-Raster mehr;
Dump-Paar: `reports/sicht/64/blitz_vorher_smush0000.png` und
`reports/sicht/64/blitz_nachher_smush0000.png` (je 1400x1050).

Lauf ohne Blitz (normale Raum-30-Aufnahme, `HD_DUMP_SEQ`): 42 h/r-Paare vorher (Main-Binary)
und nachher, gleiche Groesse; ausser einem Timing-Streifen oben (16-104 Pixel von 1.228.800,
0.008 %, Animationsphase zwischen Laeufen) pixelgleich; der neue Codepfad wird ohne SMUSH
nicht betreten.

Regress: `python3 /opt/data/projects/comi-hd/harness/regress.py
/opt/data/projects/comi-hd/harness/baseline.json` -> **Exit 0** (33 Baseline, 38 jetzt, 5 neu:
19, 30, 65, 66, 67; keine Regression).
