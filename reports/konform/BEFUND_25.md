# BEFUND 25 - HD content audit, Messung der vier Quadratraeume

Stand: 2026-12-03, Branch `fix/lane-a26`, Basis `a1083b22` (origin/main).
Lane: `/opt/data/local/comi-hd-repo`. Es wurde nichts am Produktionspack `hd` geaendert.

Dieser Lauf wiederholt nur die Messung. Die Rohdaten des vorigen Laufs unter
`reports/konform/issue25/room40` bis `room43` (je 134 HD-Dumps, `cam.txt`, `frames.txt`,
`hd_state.log`, `stdout.log`) wurden unveraendert weiterbenutzt. Es wurden keine neuen
Spielstaende aufgenommen.

## Befund 1 - Massstab 4 statt 7: belegt

Kriterium: In jeder `hdgeom`-Zeile muss `scale=4`, `room=1200x1200` und
`comp=2560x1920` stehen; die geladene BG-Datei muss `4800x4800` sein. Messfenster ist der
komplette vorhandene Lauf je Raum (HD-Dumps ab dem Sprung in den Raum, `hdgeom`-Zeilen von
`F=0` bis `F=390`). Schwelle: exakte Gleichheit, keine Toleranz.

Quelle: `reports/konform/issue25/room<R>/stdout.log` und
`reports/konform/issue25/room<R>/hd_state.log`.

| Raum | stdout.log | hd_state.log | hdgeom-Zeilen | abweichend |
|------|------------|--------------|---------------|------------|
| 40 | `HD: loaded bg for room 40 (4800x4800) scale=4 (room 1200x1200)!` | `F=0 hdgeom: scale=4 ... bg=4800x4800 room=1200x1200 comp=2560x1920 xstart=192` | 14 | 0 |
| 41 | `HD: loaded bg for room 41 (4800x4800) scale=4 (room 1200x1200)!` | `F=0 hdgeom: scale=4 ... bg=4800x4800 room=1200x1200 comp=2560x1920 xstart=0` | 14 | 0 |
| 42 | `HD: loaded bg for room 42 (4800x4800) scale=4 (room 1200x1200)!` | `F=0 hdgeom: scale=4 ... bg=4800x4800 room=1200x1200 comp=2560x1920 xstart=266` | 14 | 0 |
| 43 | `HD: loaded bg for room 43 (4800x4800) scale=4 (room 1200x1200)!` | `F=0 hdgeom: scale=4 ... bg=4800x4800 room=1200x1200 comp=2560x1920 xstart=57` | 14 | 0 |

Vollstaendige Zitate mit erster und letzter `hdgeom`-Zeile je Raum:
`reports/konform/issue25/befund1_scale.log`.

Ergebnis: Befund 1 aus Issue #25 (`scale=7`, Komposit `2240x1680`) ist mit dem Stand
`a1083b22` nicht mehr reproduzierbar. Der Lader rechnet in `room.cpp:403` gegen
`_roomWidth`; das laufende Spiel meldet fuer alle vier Raeume `scale=4` und ein Komposit
von `2560x1920`. Kein Umbau noetig, nur dieser Beleg.

## Befund 2 - 48 Spalten weniger: gemessen, 1248 ist falsch

Kriterium: Raumbreite aus dem Virt-Screen-Header (RMHD), Breite des tatsaechlich
dekodierten Hintergrunds, Anzahl der 8-Pixel-Streifen in der BSTR/OFFS-Tabelle der
SMAP-Daten sowie Quellgrafik und HD-Datei muessen exakt uebereinstimmen.
Schwelle: exakte Integer-Gleichheit, keine Toleranz.

Reproduktion (aus dem Repo-Wurzelverzeichnis):

```
.venv-upscale/bin/python reports/konform/issue25/measure_width.py
```

Ausgabe: `reports/konform/issue25/befund2_width.txt`.

| Raum | RMHD-Header | BG dekodiert | OFFS-Groesse | erster Offset | Streifen | Streifen*8 | Quellgrafik | HD-Datei |
|------|-------------|--------------|--------------|---------------|----------|------------|-------------|----------|
| 40 | 1200x1200 | 1200x1200 | 608 | 608 | 150 | 1200 | 1200x1200 | 4800x4800 |
| 41 | 1200x1200 | 1200x1200 | 608 | 608 | 150 | 1200 | 1200x1200 | 4800x4800 |
| 42 | 1200x1200 | 1200x1200 | 608 | 608 | 150 | 1200 | 1200x1200 | 4800x4800 |
| 43 | 1200x1200 | 1200x1200 | 608 | 608 | 150 | 1200 | 1200x1200 | 4800x4800 |

Die Rohbytes des RMHD sind fuer alle vier Raeume gleich aufgebaut; Raum 40 z. B.
`20030000 b0040000 b0040000 ...` = Version 800, Breite `0x4b0` = 1200, Hoehe `0x4b0` =
1200. Die OFFS-Tabelle der SMAP-Daten hat 150 Eintraege (`(608-8)/4`), also 150 Streifen
zu je 8 Pixeln = 1200 Spalten. Der erste Streifen beginnt bei Offset 608 = 8 + 4*150.
Das ist die im Quelldatenstrom selbst abgelegte Streifenzahl, nicht nur die vom Extraktor
uebernommene Headerzahl.

Quellgrafik: alle sieben vorhandenen Extrakt-Verzeichnisse
(`extract-full`, `extract-check`, `extract-fix`, `extract-fix2`, `extract-fix3`,
`extract-fix4`, `extract-probe`) liefern fuer Raeume 40 bis 43 je `1200x1200`.
Produktionspack: `hd/backgrounds/0040_shipcom1.png` bis `0043_shipcom4.png` sind je
`4800x4800`, also exakt 4 * 1200.

Ergebnis: **1200 ist die Wahrheit, nicht 1248.** Header, komprimierter Quellstrom,
dekodierte Quellgrafik und HD-Datei stimmen bei 1200 exakt ueberein. Es fehlt kein
48-Spalten-Streifen; die Annahme "Raum 1248, Quelle 1200" ist durch die Spieldaten nicht
gedeckt. Die Zahl 1248 stammt aus dem Code-Kommentar in `room.cpp` und aus
`scripts/fix_shipcom_width.py`, nicht aus RMHD/BSTR der Raeume 40-43.

Hinweis ohne Aenderung: `release/linux/hd/backgrounds` enthaelt fuer diese vier Raeume
`4992x4800` (Ergebnis von `scripts/fix_shipcom_width.py`). Das ist nicht das
Produktionspack `hd`/`game/hd` (beide `4800x4800`) und wurde in diesem Lauf nicht benutzt
oder veraendert. Der Produktionspack bleibt bei 4800.

## Befund 3 - Vertikale Lage in den hohen Raeumen 77, 79, 82: offen

In diesem Lauf **ohne Urteil**. Fuer 77, 79 und 82 wurde hier nichts gemessen; die
vorhandenen `hdgeom`-Zeilen der Quadratraeume 40-43 sagen darueber nichts aus. Es wird
weder eine korrekte noch eine falsche vertikale Position behauptet.

## Befund 4 - Inhaltsvergleich der uebrigen 86 Raeume: offen

In diesem Lauf **ohne Urteil**. Die Methode und der Vergleichsmassstab fuer die restlichen
86 Raeume wurden nicht gemessen oder erweitert. Es wird kein Vollstaendigkeits- oder
Korrektheitsurteil abgegeben.

## Offene Punkte

1. Befund 3 (vertikale Lage 77/79/82) braucht einen eigenen Lauf mit Beleg.
2. Befund 4 (86 weitere Raeume) braucht eine definierte Vergleichsmethode und Messung.
3. Der Code-Kommentar in `room.cpp` und `scripts/fix_shipcom_width.py` behaupten weiterhin
   1248; nach dieser Messung ist das fuer Raeume 40-43 falsch. Eine Korrektur ist nicht
   Teil dieses Auftrags.
