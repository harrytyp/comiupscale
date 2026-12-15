# BEFUND Issue #60 – Raumsprung-Glitch mit gleichlaeufiger 8-Bit-Referenz

Lane `/opt/data/worktrees/comi-b`, Branch `fix/60wechsel` von `origin/main` (`f6226d28`),
2026-12-15. Keine Code-Aenderung, kein neuer `getenv`-Schalter (`gfx.cpp` bleibt bei 21).

## Ergebnis in einem Satz

Im Fenster F88-F100 des Det3-Laufs `null60_nach1` (Raum 9 -> Raum 14, `ROOM CHANGE` F92)
gibt es keinen auf den Wechsel begrenzten Glitch-Frame: der erste Raum-14-Frame F93 weicht
mit **210.144 px > 40** (17,1 % des Vergleichsfensters, max 760) nicht staerker ab als das
Raum-14-Standbild F96/F99 (163.850/164.060 px = 18,7 % auf dem 457x480-Fenster, max 741);
die letzte Raum-9-Aufnahme F90 liegt mit **1.011.740 px > 40** (82,3 %, max 765) auf dem
stehenden Raum-9-Niveau (F84/F87: 1.011.742 px). #60 bleibt daher offen.

## Messaufbau (vor der Auswertung festgeschrieben)

- Quelle: vorhandener Lauf `_measure_archive/huhn41/null60_nach1/dumps/` (62 `h*.ppm`,
  46 `r*.ppm`, `frames.txt`; Seed 12345, `ROOM CHANGE` F62 Raum 9 / F92 Raum 14 laut
  `hd_state.log:7967` und `:11019`; Dumps F88-F100 vorhanden: F90/F93/F96/F99).
- Fenster: `frame=88..100` inklusive.
- Schwelle: **RGB-Summendifferenz > 40** (|Rr-Rh|+|Gr-Gh|+|Br-Bh|).
- Mindestflaeche: **200 px** (darunter gilt ein Frame als unauffaellig).
- Vergleich: r mit LANCZOS auf 2x; h (1280x960) links auf die r-Breite*2 beschnitten, weil
  `r` in scrollenden Raeumen nur das gueltige Pufferfenster `cw` enthaelt
  (`cam.txt`: F90/F93 `cw=640x480`, ab F96 `cw=457x480`, sdX=183;
  `gfx.cpp:6308-6314`). Ohne Beschnitt wuerde F96/F99 um 183 Spalten verrutscht
  verglichen (scheinbare 82 % Abweichung).
- Skript: `reports/konform/issue60/messung_60wechsel.py`
- Rohausgabe: `reports/konform/issue60/messung_60wechsel.txt` und
  `reports/konform/issue60/messung_60wechsel.csv`

## Frame-Tabelle F88-F100

| frame= | h-Dump-Index | r-Dump-Index | r-Breite | Vergleichs-Pixel | Pixel RGB-Diff > 40 | Maximumsdiff | Urteil (>=200 px) |
|---:|---:|---:|---:|---:|---:|---:|---|
| 90  | 00025 | 00025 | 640 | 1.228.800 | 1.011.740 | 765 | ABWEICHUNG (stehend Raum 9) |
| 93  | 00026 | 00026 | 640 | 1.228.800 | 210.144   | 760 | ABWEICHUNG (17,1 %, Raum 14) |
| 96  | 00027 | 00027 | 457 | 877.440   | 163.850   | 741 | ABWEICHUNG (18,7 %, Raum 14) |
| 99  | 00028 | 00028 | 457 | 877.440   | 164.060   | 741 | ABWEICHUNG (18,7 %, Raum 14) |

Kontext mit gleicher Methode (Rohausgabe): F78/F81/F84/F87 = 1.012.188/1.011.738/
1.011.742/1.011.742 px > 40 (82,3 %, max 765, Raum 9); F102/F105/F108/F111 =
164.252/165.112/165.192/164.765 px > 40 (18,7 %, max 741, Raum 14). Die Abweichung ist
also je Raum ein stehendes Niveau; F93 liegt prozentual sogar unter F96/F99.

## Gehaltener Zwischenframe (entscheidet BEFUND_60.md:80)

- Nummer: **F90** (Dump-Index 25, `frame=90`; `hd_state.log` F90/F91 zeigen dieselbe
  Raum-9-Szene, F91 wird nicht gedumpt). Beim Laden von Raum 14 in F92 haelt der Prozess
  das letzte alte Bild: `lade hintergrund room=14 ms=276`, `raumesintritt ... bg=276 ms
  ... erstes_bild=352 ms` (`hd_state.log:10937`, `:11102`). Das ist das gehaltene
  Zwischenbild als Lade-Hold des alten Raum-9-Frames.
- h/r-Unterschied an F90: **1.011.740 px > 40**, Maximumsdifferenz **765** (82,3 %).
  Mittel h=41,07, r=7,78; `bg_0009.png` hat Mittel 40,9.
- Einordnung: Derselbe Unterschied steht schon vor dem Wechsel (F84/F87: 1.011.742 px,
  h/r-md5 `b7333c07`/`c16f130d`) und ist der stehende HD-vs-8-Bit-Helligkeitsunterschied
  von Raum 9, nicht ein Wechselartefakt. Der erste Frame des neuen Raums (F93) hat
  210.144 px > 40, max 760 (17,1 %); es gibt keinen eigenen Zwischenzustand mit
  abweichender Pixelzahl. Damit ist `BEFUND_60.md:80` entschieden: das gehaltene Bild ist
  der Lade-Hold des alten Raums (kein neuer Glitch-Inhalt); der grosse h/r-Unterschied ist
  das stehende Raum-9-Standbild.

## Issue-Entscheidung

- **#60 bleibt offen** (offene Issues bleiben **22**). Die Tabelle zeigt keinen
  transienten Glitch-Frame im Wechselfenster; Voraussetzung "Tabelle zeigt den Glitch und
  Fix beseitigt ihn" ist nicht erfuellt.
- Keine Codestelle, keine Code-Aenderung (0 Dateien im Code), kein neuer `getenv`-Schalter.
- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` = **21** (vor und nach).
- Regress aus der Lane:
  `python3 /opt/data/projects/comi-hd/harness/regress.py /opt/data/projects/comi-hd/harness/baseline.json`
  -> **Exit 0** ("Faelle: 33 Baseline, 38 jetzt, 5 neu — keine Regression").
- `git diff --stat`: nur `reports/konform/issue60/messung_60wechsel.py`,
  `messung_60wechsel.csv`, `messung_60wechsel.txt` und `reports/konform/BEFUND_60WECHSEL.md`;
  `hd/`, `config/object_map.json`, `harness/baseline.json` unveraendert.

## Belegpfade

- `_measure_archive/huhn41/null60_nach1/dumps/{frames.txt,cam.txt,h*.ppm,r*.ppm}`
- `_measure_archive/huhn41/null60_nach1/hd_state.log` (`:7967`, `:10937`, `:11019`,
  `:11102`)
- `reports/konform/issue60/messung_60wechsel.py`
- `reports/konform/issue60/messung_60wechsel.txt`
- `reports/konform/issue60/messung_60wechsel.csv`

## Naechster Schritt in einem Satz

Naechster Schritt in einem Satz: Da F93 mit 210.144 px > 40 (17,1 %) nicht ueber dem
Raum-14-Standbild F96/F99 (18,7 %) liegt und F90 mit 1.011.740 px (82,3 %) der stehende
Raum-9-Unterschied ist, fehlt ein Reproduktionsframe oder eine Szene des Melders mit
transienter, ueber das Standbild hinausgehender Abweichung.
