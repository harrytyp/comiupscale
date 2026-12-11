# BEFUND 67 – Hand hinter dem Rücken (Raum 19): Reihenfolge ist die Ursache, Fix gemessen

**Status:** Gemessen und gefixt. Die haltende Hand (Glied 3, Cel 127) des
Schauspielers in der Mitte (Akteur 2, Kostüm 0101) wird in HD **vor** dem
Körpercel gezeichnet und dadurch vom Körper überdeckt. In 8 Bit wird sie
**nach** dem Körpercel gezeichnet (vorne). Der Sortierloop in
`scummvm/fork/engines/scumm/gfx.cpp` war entgegen seinem Kommentar nicht
stabil und verwürfelte die Glieder innerhalb eines Akteurs. Fix: echter
stabiler Bubble-Sort (nur Nachbarn, nur bei `>`), danach ist die
HD-Reihenfolge in allen gemessenen Frames die 8-Bit-Malreihenfolge.

Lane: `/opt/data/worktrees/comi-b`, Branch `fix/lane-b67`, Basis
`origin/main` (`dc8466f2`).

## 1. Lauf (vorher und nachher gleiches Muster)

Skripte `reports/konform/issue67/run_before.sh` / `run_after.sh`
(vorheriges `run/hd_state.log` und leere Dump-Verzeichnisse vorher nach
`_measure_archive/` verschoben, nichts gelöscht):

```
cd /opt/data/worktrees/comi-b/run
DISPLAY=:99 JEV_CMD_FIFO=/opt/data/worktrees/comi-b/reports/konform/issue67/cmd_b67.fifo \
HD_CAPTURE_ROOM=19 HD_CAPTURE_MS=25000 HD_CAPTURE_TIME=1 HD_DUMP_SEQ=1 HD_DUMP_REF=1 \
HD_DUMP_DIR=<lane>/reports/konform/issue67/run_{before,after}/dumps \
HD_TRACE_DRAW=1 HD_TRACE_LIMBS=1 HD_STATE_LOG=1 HD_EXIT_AFTER=3000 \
<lane>/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=19 --debuglevel=1 comi
```

Vor beiden Läufen geprüft: `pgrep -a scummvm` leer (rc=1),
`DISPLAY=:99 xdpyinfo` ok. Jeder Lauf per äusserem `timeout 80` beendet
(rc=124); `hd_state.log` wird je Komposit geflusht (`gfx.cpp:6022ff`),
die Logs sind vollständig bis zum Abbruch. Je Lauf ein Dump-Paar
`h00000.ppm`/`r00000.ppm` (Frame 1, `frames.txt: frame=1`).

Logs: `issue67/run_before/hd_state_before.log`,
`issue67/run_after/hd_state_after.log`, dazu die `HDDBG LIMB:`-Zeilen in
`issue67/run_{before,after}/run.log`.

## 2. Schauspieler und Handcel (Frame F=0)

```
F=0 LIMBS ai=2 akos=0101 n=4 cels=1,4,6,127 sameCel=0
```

`cels` ist das letzte Cel je Glied (`gfx.cpp:4117-4120`); die vollständige
Gliedliste aus `HDDBG LIMB` (nur Akteure 1/2, `akos.cpp:417/521`):

| Glied | SubCel | drawX/drawY | w×h (8-Bit-Logik) | Bedeutung |
|---|---|---|---|---|
| 0 | 1 | −49/−94 | 89×110 | Körper (Körpercel) |
| 1 | 5, 4 | −8/−129, −7/−129 | 25×42, 24×24 | Kopf (DrawMany, 2 Subcels) |
| 2 | 6 | −38/−98 | 29×68 | herabhängender Arm |
| 3 | **127** | −31/−93 | **63×37** | **haltender Arm + Hand + Skript** |

Cel 127 in der HD-Textur `hd/costumes/LFLF_0019_AKOS_0101_aframe_127.png`
(252×148) zeigt genau Arm, Hand und Skriptblatt; Cel 1 ist der Torso.
Akteur 2 steht in der Mitte der Bühne (Akteur 1 = Guybrush links,
Akteur 3 = pink gekleidet rechts).

## 3. Cel-Folgen und die zwei Positionen (F=0)

| Quelle | Folge (Akteur 2) | Position Cel 127 | Position Körpercel 1 |
|---|---|---|---|
| HD vorher (`DRAW kostuem`) | `[6, 127, 1, 5, 4]` | **i = 1** | 2 |
| HD nachher (`DRAW kostuem`) | `[1, 5, 4, 6, 127]` | **i′ = 4** | 0 |
| 8 Bit (`HDDBG LIMB`) | `[1, 5, 4, 6, 127]` | **j = 4** | 0 |

Positionen 0-based ab Malbeginn (erste gemalte Cel = 0). Urteil in dieser
Zählung: HD vorher `i=1 < j=4`; vom Betrachter gezählt (letzte Cel = 0)
ist die Hand in HD vorher an Position 3, in 8 Bit an Position 0, also
`i > j`. Entscheidend ist der Bezug zum Körpercel: **HD vorher wird die
Hand vor dem Körpercel gezeichnet (1 < 2) und liegt damit hinter dem
Rücken; in 8 Bit nach dem Körpercel (4 > 0) und steht vorne.** Die
Reihenfolge ist die Ursache.

Alle Frames des Laufs (`python3 reports/konform/issue67/measure_67.py`):

- HD vorher: 880 Frames mit Akteur 2, Cel 127 **880× vor** Körpercel 1.
- 8 Bit (vorher und nachher unverändert): 880 bzw. 887 Frames, Cel 127
  **immer nach** Körpercel 1 (Positionen (127, Körper): (4,0) in
  722/741 Frames, (3,0) in 158/146 Frames; F=0 ist ein (4,0)-Frame).
- HD nachher: 887 Frames, Cel 127 **0× vor** Körpercel 1; Positionen
  (4,0) 741×, (3,0) 146× – identisch zur 8-Bit-Verteilung.

## 4. Warum: der Sortierloop war nicht stabil (Widerspruch zur Ausgangslage)

Die Sammelreihenfolge ist korrekt die 8-Bit-Malreihenfolge: AKOS malt
Glieder aufsteigend (`base-costume.cpp:55`, Schleife `i=0..15`),
`hdRecordLimbCel` füllt je Glied in Malreihenfolge (`akos.cpp:335-345`),
und der HD-Sammler läuft `li,si` aufsteigend (`gfx.cpp:4139-4141`) – bei
F=0 ergäbe das `[1,5,4,6,127]`, exakt die 8-Bit-Folge.

Der alte Sortierloop (`gfx.cpp:4200-4209` vorher) tauschte aber für alle
Paare `(i,j)` Einträge mit `sortKey[i] > sortKey[j]` über beliebige
Distanz. Alle Glieder eines Akteurs teilen denselben `sortKey`
(`gfx.cpp:4147`), werden aber gegen Akteure mit kleinerem Schlüssel
(232 Guybrush, 255 rechts) vertauscht – das verwürfelt die Reihenfolge
innerhalb der Figur. Nachgerechnet: die Anfangsliste
`[(1,22,232),(1,34,232),(2,1,281),(2,5,281),(2,4,281),(2,6,281),(2,127,281),(3,4,255),(3,23,255),(3,28,255)]`
liefert mit dem alten Algorithmus exakt die gemessene globale
HD-Vorher-Folge `[(1,34),(1,22),(3,4),(3,23),(3,28),(2,6),(2,127),(2,1),(2,5),(2,4)]`.
Die Annahme „Bubble-Sort ist stabil, also bleibt die Sammelreihenfolge“
gilt für diese Implementierung nicht.

## 5. Fix

`scummvm/fork/engines/scumm/gfx.cpp:4200-4216`: echter stabiler
Bubble-Sort – nur benachbarte Einträge tauschen, nur bei
`entries[i].sortKey > entries[i+1].sortKey`. Kein Umbau der Ebenen,
keine Änderung an `hd/`, kein Malstempel nötig, weil die
Sammelreihenfolge (li,si) bereits die Malreihenfolge ist. Gleicher
Nebeneffekt, ebenfalls zur 8-Bit-Ordnung passend: Akteur 1 wird vorher
`[34,22]`, nachher `[22,34]` gezeichnet (= Malreihenfolge).

Build: `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh
/opt/data/worktrees/comi-b/scummvm/fork/build-x11` (rc=0, nur
vorhandene Warnungen). Danach derselbe Lauf (Abschnitt 1) wiederholt:
HD-Folge F=0 `[1,5,4,6,127]` = 8-Bit-Folge, alle 887 Frames korrekt
(s. Abschnitt 3).

## 6. Pixelzahlen der Hand (vorher → nachher)

Messung: `python3 reports/konform/issue67/measure_67.py` (F=0-Positionen:
Cel 127 bei (908,752), Körpercel 1 bei (836,748), Texturraum 252×148).

Texturraum (opaque Pixel von Cel 127 nach Abzug der Körpercel-Überdeckung):

| Fläche in Cel 127 | gesamt | sichtbar vorher | sichtbar nachher |
|---|---|---|---|
| Arm+Hand+Skript (opak) | 18800 | **5777** | **18800** |
| Haut (Hand/Arm, Schwellwert im Skript) | 5183 | **246** | **5183** |
| Skriptblatt (beige) | 4137 | 1563 | 4137 |

Komposit `h00000.ppm` (1280×960, Cel-127-Box x454 y376, 126×74):
Skript-beige 738 → 1297 px, Haut-orange 642 → 1839 px.
Gesamtdifferenz vorher/nachher im ganzen Bild: nur 3321 px – die
Änderung ist lokal (Hand/Skript plus die gleich-sortierte
Akteur-1-Korrektur).

## 7. Sichtbild

NEAREST-Ausschnitt (HD vorher | HD nachher | 8-Bit-Referenz, gleicher
Frame F=1): `reports/sicht/67/ausschnitt.png`. Vorher steht nur die
Skriptkante hinter dem Torso heraus, Arm und Hand sind verdeckt;
nachher liegen Arm, Hand und Skript vor dem Körper wie in 8 Bit.

## Grenzen

- Pixelzahlen und Folgen stammen aus je einem Vorher-/Nachher-Lauf
  (80 s, Raum 19 ab `--boot-param=19`, Animation läuft durch; F=0 plus
  880/887 Frames ausgewertet). Die Dump-Paare sind Frame-1-Bilder.
- Die Haut-/Papier-Schwellen stehen im Mess-Skript; die
  Textur-Deckungsrechnung (5777 → 18800) ist schwellenfrei bis auf
  `alpha > 10`.
- Aktuere mit gleichem `sortKey` untereinander behalten jetzt die
  Sammlerreihenfolge (Akteurnummer aufsteigend) statt der früheren
  Verwürfelung – gewollt (deterministisch), z-Ordnung nach `sortKey`
  unverändert.
- Im Issue-Vergleichsbild ist der Schauspieler in der Mitte gemeint
  (Hand hinter dem Rücken); der rechte, pink gekleidete Akteur hält sein
  Skript in beiden Fassungen vorne und war hier nicht der Befundgegenstand.
