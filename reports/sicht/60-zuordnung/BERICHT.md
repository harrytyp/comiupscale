# Issue #60 Teil 5: Helle X-Flaeche in Raum 29 zugeordnet (HD-Cursor obj=105)

- Lane `sicht60-zuordnung`, Raum 29, frischer Lauf 2026-12-19:
  `SICHT_OUT="$PWD/reports/sicht/60-zuordnung" HD_TRACE_DRAW=1 HD_TRACE_ACTORS=1 bash /opt/data/projects/comi-hd/autopilot/sicht.sh 60 29 0`.
  34 h-/r-Paare, Abbruch nach 18 s; gewaehltes Paar `h00006.ppm/r00006.ppm` (F=6), Korrelation 0,977, mittlere Differenz 19,15.
  `ausrichtung.txt` beginnt mit `sicher`; `seq/`, `run/` und `run.log` vor dem Commit geloescht.
- X-Flaeche im HD-Dump (1280x960): `(194,94)-(225,131)`, 420 px, im 8-Bit fehlend.
  Trace-Koordinaten (2560x1920) = 2x Dump, 8-Bit = Dump/2: X-Box Trace-HD `(388,188)-(450,262)`, 8-Bit `(97,47)-(112,65)`.
- DRAW geprueft: 999 `DRAW kostuem`-Zeilen im Trace F=0..100 (F=6: 9 Zeilen), **0 Treffer** auf die X-Box.
- Passende Zeile (Trace-Zeile 928): `F=6 CURSOR_HD obj=105 mpos=(104,56) hotspot=(34,25) imgPos=(70,31) hdPos=(280,124) sz=(320x224) src=(0,0) dst=(280,124)`;
  davor `F=0 CURSOR_SET img=105 room=3 idx=1 mouse=(104,56)` / `CURSOR_ITEM obj=105 room=3 img=1 pos=(104,56)`.
  Objekt 105 = `system-cursor-icon` (Raum 3), Pack-State 0 = `hd/objects/0003_system-cursor-icon_0000.png` (weisses X mit dunkler Kontur, 320x224).
  Deckende Asset-BBox `(108,64)-(171,139)` bei dst `(280,124)` im 2560er-Puffer -> `(194,94)-(226,132)` im 1280-Dump: exakter Treffer der X-Flaeche.
- 8-Bit ohne Cursor: `CURSORBLIT ... w=1 h=1 hash=4b95f515` im run.log, HD-Cursor blankt CursorMan auf 1x1 (Issue #58).
- Vision-Gate (Fenster `128,80,360,504`, Frage wortgleich): Exit 0, Status `bestanden`, beide Modelle einig `ja`; Belege `vision_gate/ergebnis.json`, `vision_gate/montage.png`.
- Score-Zeile: COMI 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien (Erwartung laut Auftrag). Issue #60 bleibt OPEN, kein Code/Fix.
