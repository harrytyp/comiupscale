# Issue #60: X-Symbol im Raumwechsel 30->29 je Frame (frischer Lauf 2026-12-19)

- Lane: `sicht60-x-serie`, Worktree `/opt/data/worktrees/comi-w2`, Raum 29, Fenster `128,80,360,504` (hd.png/8bit.png 1280x960; Spiel x 64..244, y 40..292).
- Aufnahme: `SICHT_OUT="$PWD/reports/sicht/60-x" SICHT_CMD_FILE="$PWD/reports/sicht/60-x/wechsel.cmds" SICHT_CMD_WARTE=9 SICHT_CMD_DELAY=2 SICHT_FRAMES=45 bash /opt/data/projects/comi-hd/autopilot/sicht.sh 60 29` (SDL_VIDEODRIVER=dummy; Lauf 3, Lauf 1/2 waren zu frueh).
- Log-Beleg (`wechsel.log` (Auszug aus `run/hd_state.log`/`run.log`)): `F=0 ROOM CHANGE entering room 29` (Start), `F=42 room 30`, `F=72 room 29`; `ROOM 30 queued for frame 42`, `ROOM 29 queued for frame 72`. Wechsel 30->29 also bei F=72. `sicht_cmd.log`: `room 30`, `room 29`.
- Dump-Serie (`seq/frames.txt`): 49 h/r-Paare, Dump-Schritt 3 Frames, F=1..145. Kein Zwischenbild-Dump: idx=13 F40 (Raum 29) springt auf idx=14 F43 (Raum 30); idx=23 F70 (Raum 30) auf idx=24 F73 (Raum 29). F71/F72 wurden wegen Schritt 3 nicht gedumpt; F=72 ist im Log bereits Raum 29. Der gehaltene Zwischenzustand aus `reports/konform/issue60/run_switch` (f0062..f0072) ist hier nicht enthalten.
- Schwellen: helle Pixel = Luma > 200 (`0.299R+0.587G+0.114B`), Gegenprobe Summe RGB > 600; 8-Bit r (640x480) auf 1280x960 LANCZOS skaliert. Groesste helle HD-Flaeche = groesste zusammenhaengende Flaeche Luma>200 im Fenster. X-Flaeche = groesste zusammenhaengende HD-vs-8bit-Luminanzdifferenz `|dL|>150`; als X gewertet, wenn Flaeche >=300 px, Bounding-Box im linken oberen Bereich (x<250, y<200) und mindestens 100 helle HD-Pixel (Luma>200) in der Box.
- Ergebnis: Die X-Flaeche steht in allen 14 Raum-29-Start-Dumps (F1..40) und allen 25 eingeschwungenen Raum-29-Dumps (F73..145), jeweils Flaeche 420 px, Bounding-Box hd `(194,94)-(225,131)`, max. Summen-RGB-Differenz 678; im 8-Bit-Bild fehlt die X-Struktur (dort gleichmaessig helle Flaeche, Mittel Luma 217,5, 1204 helle Pixel >200, 0 dunkle Pixel <100 gegenueber HD Mittel 138,4, 620 helle Pixel >200, 447 dunkle Pixel <100). In Raum 30 (F43..70) 0 von 10 Dumps: groesste `|dL|>150`-Flaeche 103 px bei hd `(374,359)-(393,398)`, nicht im linken oberen Bereich und unter 300 px. Zwischenbild: 0 Dump-Frames. Zahl der Frames mit heller X-Flaeche ohne 8-Bit-Gegenstueck: Zwischenbild 0 (keine Dumps), eingeschwungener Raum 29 **25 von 25**, Raum 30 alt **0 von 10**, Raum-29-Start **14 von 14**. Das X ist damit ein stehendes HD-Bilddetail in Raum 29, kein Wechsel-Artefakt.

| idx | F | Rauminhalt | HD L>200 | 8-Bit L>200 | groesste helle HD-Flaeche (px, hd-BBox) | groesste `|dL|>150`-Flaeche (px, hd-BBox) | X im linken oberen HD? |
|---:|---:|---|---:|---:|---|---|---|
| 0 | 1 | 29 (Start) | 8946 | 7474 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 1 | 4 | 29 (Start) | 8946 | 7469 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 2 | 7 | 29 (Start) | 8946 | 7468 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 3 | 10 | 29 (Start) | 8946 | 7469 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 4 | 13 | 29 (Start) | 8946 | 7475 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 5 | 16 | 29 (Start) | 8947 | 7469 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 6 | 19 | 29 (Start) | 8946 | 7468 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 7 | 22 | 29 (Start) | 8946 | 7469 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 8 | 25 | 29 (Start) | 8946 | 7474 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 9 | 28 | 29 (Start) | 8946 | 7469 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 10 | 31 | 29 (Start) | 8946 | 7469 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 11 | 34 | 29 (Start) | 8947 | 7469 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 12 | 37 | 29 (Start) | 8946 | 7474 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 13 | 40 | 29 (Start) | 8946 | 7469 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 14 | 43 | 30 (alt) | 8128 | 7159 | 1989, (362,344)-(402,457) | 103, (374,359)-(393,398) | nein |
| 15 | 46 | 30 (alt) | 7908 | 7159 | 1989, (362,344)-(402,457) | 103, (374,359)-(393,398) | nein |
| 16 | 49 | 30 (alt) | 7908 | 7159 | 1989, (362,344)-(402,457) | 103, (374,359)-(393,398) | nein |
| 17 | 52 | 30 (alt) | 7908 | 7159 | 1989, (362,344)-(402,457) | 103, (374,359)-(393,398) | nein |
| 18 | 55 | 30 (alt) | 7908 | 7159 | 1989, (362,344)-(402,457) | 103, (374,359)-(393,398) | nein |
| 19 | 58 | 30 (alt) | 7908 | 7159 | 1989, (362,344)-(402,457) | 103, (374,359)-(393,398) | nein |
| 20 | 61 | 30 (alt) | 7874 | 7138 | 1989, (362,344)-(402,457) | 103, (374,359)-(393,398) | nein |
| 21 | 64 | 30 (alt) | 7908 | 7159 | 1989, (362,344)-(402,457) | 103, (374,359)-(393,398) | nein |
| 22 | 67 | 30 (alt) | 7908 | 7159 | 1989, (362,344)-(402,457) | 103, (374,359)-(393,398) | nein |
| 23 | 70 | 30 (alt) | 7908 | 7159 | 1989, (362,344)-(402,457) | 103, (374,359)-(393,398) | nein |
| 24 | 73 | 29 (neu/eingeschwungen) | 8946 | 7478 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 25 | 76 | 29 (neu/eingeschwungen) | 8946 | 7473 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 26 | 79 | 29 (neu/eingeschwungen) | 8931 | 7476 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 27 | 82 | 29 (neu/eingeschwungen) | 8946 | 7473 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 28 | 85 | 29 (neu/eingeschwungen) | 8946 | 7479 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 29 | 88 | 29 (neu/eingeschwungen) | 8947 | 7473 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 30 | 91 | 29 (neu/eingeschwungen) | 8946 | 7472 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 31 | 94 | 29 (neu/eingeschwungen) | 8946 | 7473 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 32 | 97 | 29 (neu/eingeschwungen) | 8946 | 7479 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 33 | 100 | 29 (neu/eingeschwungen) | 8946 | 7473 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 34 | 103 | 29 (neu/eingeschwungen) | 8946 | 7473 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 35 | 106 | 29 (neu/eingeschwungen) | 8947 | 7473 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 36 | 109 | 29 (neu/eingeschwungen) | 8946 | 7478 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 37 | 112 | 29 (neu/eingeschwungen) | 8946 | 7473 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 38 | 115 | 29 (neu/eingeschwungen) | 8946 | 7473 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 39 | 118 | 29 (neu/eingeschwungen) | 8946 | 7473 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 40 | 121 | 29 (neu/eingeschwungen) | 8946 | 7479 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 41 | 124 | 29 (neu/eingeschwungen) | 8947 | 7473 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 42 | 127 | 29 (neu/eingeschwungen) | 8946 | 7472 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 43 | 130 | 29 (neu/eingeschwungen) | 8946 | 7473 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 44 | 133 | 29 (neu/eingeschwungen) | 8946 | 7479 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 45 | 136 | 29 (neu/eingeschwungen) | 8946 | 7473 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 46 | 139 | 29 (neu/eingeschwungen) | 8946 | 7473 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 47 | 142 | 29 (neu/eingeschwungen) | 8947 | 7473 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |
| 48 | 145 | 29 (neu/eingeschwungen) | 8946 | 7478 | 2011, (235,91)-(300,158) | 420, (194,94)-(225,131) | ja |

## Paarwahl und Sichtpaar

- X-Anteil in allen eingeschwungenen Raum-29-Frames gleich (420 px, X steht); daher dokumentierte Regel: groesste native HD-vs-8-Bit-Abweichung (r 640x480 auf h 1280x960), Plateau >=99,5 % vom Maximum -> fruehester Frame nach dem Wechsel. Plateau nach dem Wechsel: idx 29, 35, 41, 47 (max_mae 6,6916); gewaehlt idx=29, frame=88, t=440.
- Paar `h00029.ppm/r00029.ppm` (wurde statt der sicht.sh-Vorauswahl h00030 fuer die Regel gesetzt): Korrelation 0,9751, mittlere Summen-Differenz 20,07 (6,69 je Kanal), 19,68 % Pixel ueber 25, 241866 Pixel; `ausrichtung.txt` beginnt `sicher`; kein `ersatzpaar`; `meta.json:room` 29, `stand` 2026-12-19; `seq/` geloescht.
- Vision-Abnehmer: `harness/vision_gate.py gate --issue 60 --raum 29 --fenster 128,80,360,504 --frage "Ist im rechten HD-Bild im linken oberen Bereich ein helles X-foermiges Symbol sichtbar, das im linken 8-Bit-Bild fehlt?" --sicht reports/sicht/60-x` -> Exitcode 0, Status `bestanden`, beide Modelle einig `ja` (Primaer: helles X/Windrad im rechten HD, im 8-Bit fehlend; Gegenprobe: JA, weisses X-foermiges Symbol im linken oberen HD-Bereich, im 8-Bit fehlend). Belege: `vision_gate/ergebnis.json`, `vision_gate/montage.png`.
- Hinweis: `--sicht reports/sicht/60-x` war noetig, weil `reports/sicht/60` im sparse Worktree nicht ausgecheckt ist; Fenster und Frage wie vorgegeben.

## Score und Grenzen

- Score-Lauf `/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py` am 2026-12-19T00:34:43Z: `COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`; PSP matched 5/5, SSIM 0.9922 (Kontext).
- Grenzen: Dump-Serie hat Schritt 3, daher kein Zwischenbild-Dump (F71/F72 fehlen; der gehaltene Zwischenzustand f0062..f0072 aus run_switch ist nicht Teil dieses Paares). Der Befund belegt das X fuer die dargestellten Dump-Frames in Raum 29 (Start und eingeschwungen) und seine Abwesenheit in Raum 30; er belegt nicht die tatsaechlich angezeigten 30-fps-Frames zwischen F71 und F73. Kein Code/Fix, `hd/` und Saves unveraendert; Issue #60 bleibt OPEN, Abnahme bei Kolja ueber `index.html`.
