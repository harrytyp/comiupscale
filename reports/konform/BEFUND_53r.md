# BEFUND 53r – Positivkontrolle HD_HEAL_SKIP_INV am offenen Brett (Slot 60 / Raum 11)

Branch `fix/lane-b53r`, Basis `1cc1512f` (Merge 53p+53q). Schalter bleibt
nicht-Default. Keine Code-Aenderung, nur Messung.

## Aufbau

Gebaut mit
`bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-b/scummvm/fork/build-x11`
(Build aktuell, keine Ausgabe). Je Lauf ein ScummVM-Prozess, gleiches Skript
`reports/konform/issue53/run_53p.sh 60`:

| Lauf | Verzeichnis | Schalter | board (INVBOARD) |
|---|---|---|---|
| Basis | `run_53p_slot60` | aus | `board=no` (invActive=0) |
| Schalter | `run_53p_slot60_on` (archiviert: `archive_20261206_023848`) | `HD_HEAL_SKIP_INV=1` | `board=yes` (invActive=22) |
| Schalter + Anim-Trace | `run_53p_slot60_on` (aktuell) | `HD_HEAL_SKIP_INV=1 HD_TRACE_ANIM=1` | `board=yes` (invActive=20) |

Die beiden frischen Laeufe ohne Trace sind der Vergleich; der dritte Lauf
schaltet **nur** die vorhandene Trace-Senke `HD_TRACE_ANIM` zusaetzlich ein und
liefert die Skipzeile (siehe Falle unten).

## Falle: `HEAL skip` landet nicht in `run.log`

`hdAnimLog()` schreibt nur, wenn `HD_TRACE_ANIM` gesetzt ist
(`gfx.cpp:1968-1975`). `run_53p.sh` setzt aber `HD_TRACE_SKIP=1`, nicht
`HD_TRACE_ANIM`. Deshalb kann `grep -a 'HEAL skip' run.log` **nie** treffen,
auch wenn der Skip feuert. Die Zeilen stehen in
`/opt/data/projects/comi-hd/work/dumps/hd_anim.log`; fuer den Lauf kopiert nach
`run_53p_slot60_on/hd_anim_skip.log`. Nachrechnen:

```text
HD_HEAL_SKIP_INV=1 HD_TRACE_ANIM=1 bash reports/konform/issue53/run_53p.sh 60
grep -a 'HEAL skip' /opt/data/projects/comi-hd/work/dumps/hd_anim.log
```

Ergebnis: **41** Skipzeilen im Lauf, darunter (Frame 164, gleiche Zaehlung wie
die 53p-Zeile 89,2 % = `4225/4720 out=58/80`):

```text
HEAL skip inv-open room=11 frame=164 invVerb=-1 in=4225/4720 out=58/80
```

## Zwei Heilzeilen (Quelle: `hd_heal.log`, je Lauf als `hd_heal_run.log` kopiert)

Basis ohne Schalter (`run_53p_slot60/hd_heal_run.log`), Schluessel bei Frame
`F=127`; der Peak ueber 60 % wird noch geheilt (`skipEnv=0`), direkt danach
faellt die Abweichung auf 0,4 % (Vorlage wurde mit Brett neu aufgenommen):

```text
heal? geprueft=4800 anders=4149 (86.4%) top=0 cTop=0 invVerb=-1 draw=0 objState=0 stamp=0 nr=0 in=4149/4720 out=0/80 skipEnv=0
heal? geprueft=4800 anders=19 (0.4%) top=0 cTop=0 invVerb=-1 draw=0 objState=0 stamp=0 nr=0 in=19/4720 out=0/80 skipEnv=0
```

Mit Schalter (`run_53p_slot60_on/hd_heal_run.log`), Peak ueber 60 % mit
`skipEnv=1`; die Abweichung bleibt danach hoch (keine Neuaufnahme der Vorlage):

```text
heal? geprueft=4800 anders=4265 (88.9%) top=0 cTop=0 invVerb=-1 draw=0 objState=0 stamp=0 nr=0 in=4216/4720 out=49/80 skipEnv=1
heal? geprueft=4800 anders=4255 (88.6%) top=0 cTop=0 invVerb=-1 draw=0 objState=0 stamp=0 nr=0 in=4210/4720 out=45/80 skipEnv=1
```

## Bildvergleich

Frame 141 ist in beiden frischen Laeufen als Dump vorhanden
(`frames.txt`: Basis `00046 frame=141`, Schalter-Archiv `00046 frame=141`).
Die 8-Bit-Referenz ist bei diesem Frame **identisch** (Gegenprobe unten), nur
die HD-Ebene unterscheidet sich. Aufruf je Zeile:
`python3 reports/konform/issue53/pixels_diff.py <a.ppm> <b.ppm>`.

| Vergleich | Paar | `mean_abs` | `pixels_gt40` |
|---|---|---|---|
| Basis HD gegen 8-Bit, f141 | `run_53p_slot60/dumps/{r,h}00046.ppm` | 39.64 | 80.6 % |
| Schalter HD gegen 8-Bit, f141 | `.../archive_20261206_023848/{r,h}00046.ppm` | 4.06 | 2.0 % |
| Basis gegen Schalter, HD, f141 | `{base,h.../archive...}h00046.ppm` | 39.01 | 79.6 % |
| Basis gegen Schalter, 8-Bit, f141 | beider `r00046.ppm` | 0.00 | 0.0 % |

Beschriftetes Bild (VORHER = ohne Schalter, NACHHER = mit Schalter,
NEAREST auf 640x480 je Seite): `reports/konform/issue53/53r_vergleich.png`.

## Urteil

Der Skip **feuert** am offenen Brett: Frame 136–176 mit
`HEAL skip inv-open room=11 ...`, waehrend die Basis bei gleicher
Abweichung (86,4 %) heilt. Das Bild bleibt mit Schalter unveraendert
gegenueber dem 8-Bit-Brett (`mean_abs=4.06`, `pixels_gt40=2.0 %`), waehrend
die Basis-HD-Ebene deutlich abweicht (`39.64` / `80.6 %`).

## Offene Punkte / Einschraenkungen

- `run.log` enthaelt die Skipzeile nur mit `HD_TRACE_ANIM=1` (Log-Gate, siehe
  oben); `HD_TRACE_SKIP=1` allein genuegt nicht. Die 53q-Beobachtung
  "keine `HEAL skip`-Zeile" ist damit ein Logging-Artefakt, kein Skip-Ausfall.
- Die Basis meldet ueber `INVBOARD` `board=no` (invActive=0), zeigt aber im
  selben Fenster 86,4 % Abweichung; das entspricht dem 53p-Vorher-Bild
  (`board=no`, 86,7 %). Das offene Brett ist in der Basis also pixelwirksam,
  aber nicht als `invActive` gezaehlt. Positive Kontrolle mit `invActive=1`
  liefert nur der Schalter-Lauf.
- Frame 141 liegt in der Basis 14, im Schalter-Lauf 3 Frames nach der
  Testtaste; die Heil-/Skip-Peaks liegen jeweils ~1 Frame nach der Taste
  (Basis `F=127`, Schalter `F=138`). Der 8-Bit-Vergleich bei f141 ist 0,0,
  daher ist der HD-Unterschied diesem Frame zuzuordnen.
- Keine Aussage ueber das Produktionsverhalten ohne Schalter; der Schalter
  bleibt nicht-Default.
