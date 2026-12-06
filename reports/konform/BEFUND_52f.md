# BEFUND 52f – echtes Inventar-Oeffnen zeichnen, Lade-Phantom bleibt unterdrueckt

Status: **gemessen; Urteil: Lade-Fall bleibt unterdrueckt (ja), echte Oeffnung per
Taste i zeichnet das Brett (ja).**

- Lane: `/opt/data/worktrees/comi-b`, Branch `fix/lane-b52f`
- Basis: `origin/main` = `306d00e2`
- Savegame: `reports/konform/issue47/savegame/comi.s14` (Raum 14)
- Build: `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11` (Exit 0, Log
  `reports/konform/issue52f/build_52f.log`)
- Laufskript: `reports/konform/issue52f/run_52f.sh`
- Auswertung: `reports/konform/issue52f/analyze_52f.py` und
  `reports/konform/issue52f/analyze_shots_52f.py`
- Rohzahlen: `reports/konform/issue52f/nachweis_52f.txt`,
  `reports/konform/issue52f/nachweis_52f_pixel.txt`

## Kandidaten-Signal

Nicht die Pixelzaehlung, sondern der **echte 8-Bit-Blast-Eintrag 114**:
Beim Lade-Phantom liegt Objekt 114 nur in `_objs` (Pixelzaehlung), aber nicht in
der Blast-Queue; beim echten Oeffnen per Taste `i` liegt 114 in der Blast-Queue
und nicht mehr in `_objs` (im Log: `INVBOARD blast obj114 idx=-1` vor dem
Oeffnen, `idx=0` danach). Das Signal wird in `gfx.cpp` (Schritt 2.5b) zusaetzlich
geloggt als `INVBOARD signal obj114 blastIdx=... surf=... deferred=...`.

## Codestelle

`scummvm/fork/engines/scumm/gfx.cpp` (nur diese Datei geaendert):

- `:3788-3821` – im Blast-Loop bei `obj_nr == 114`: Brett-Oberflaeche und
  Position holen, `hdInvBoardDeferred = true` setzen, Signalzeile loggen.
- `:3441-3445` – `hdInvBoardDeferred = true` aus der `_objs`-Pixelzaehlung
  entfernt (dort bleibt nur das Merken der Oberflaeche); das Laden setzt das
  Flag damit nicht mehr.
- `:5065` – unveraendert: Flag wird am Ende des Zeichenschritts zurueckgesetzt.

## Ablauf

`DISPLAY=:99`, genau ein ScummVM-Prozess, `HD_STATE_LOG=1 HD_TRACE_INVKEY=1
HD_TRACE_INVBOARD=1`, `HD_LOAD_SLOT=14`. Raum 14 laden -> 8 s -> Marker/Snapshot
`nach_laden` -> `key i` ueber die FIFO -> Marker `offen` -> `key i` -> Marker
`zu`. Der Lauf endete mit `open_ok=1`, kein Haenger. Abschnitte ueber FIFO-Marker
`var 336/337/338`; Brett-Zeile = `INVBOARD overlay deferred=1`; Blast-Nachweis =
`INVBOARD blast obj114 idx>=0`.

## Zahlen

```
python3 reports/konform/issue52f/analyze_52f.py \
  reports/konform/issue52f/run/hd_state.log
```

```
abschnitt, brett_zeilen, davon_mit_blast, davon_ohne_blast
load, 0, 0, 0
offen, 42, 42, 0
zu, 11, 11, 0

key-i-Frames (INVKEY input path=key): [148, 201]
Frames mit 8-Bit-Blast obj114 (INVBOARD blast idx>=0): 53
davon je Abschnitt (Blast-Queue): {'offen': 42, 'zu': 11}
Frames mit INVBOARD obj114 invActive=1 je Abschnitt: {'load': 113, 'offen': 21}
Frames mit Brett-Zeile: 53
Frames mit Brett UND Blast-Queue-114: 53
```

Kriterium 1 (Lade-Fall): Im Ladeabschnitt gibt es 113 Frames mit
`inventoryActive=1` (Pixelzaehlung) und **0** Brett-Zeilen sowie 0 Blast-114.
Snapshot `shot_load` hat 0 Brett-Zeilen. **Erfuellt.**

Kriterium 2 (Oeffnen): Nach `key i` (F=148) entstehen **42** Brett-Zeilen im
Abschnitt `offen`, **alle 42** in Frames mit `INVBOARD blast obj114 idx>=0`.
Die Signalzeile steht z. B. als
`F=148 INVBOARD signal obj114 blastIdx=0 ... surf=1 deferred=1 pos=(0,0)` und
`F=148 INVBOARD overlay deferred=1 surf=2560x1888 pos=(0,0) room=14`.
Der Zeichenzaehler loggt `step2.6c inv-board: ... drawn=4137910` deckende Pixel.
**Erfuellt.**

Pixelnachweis aus den Schnappschuessen (Spielfenster 1600x1200 bei (960,720)):

```
python3 reports/konform/issue52f/analyze_shots_52f.py \
  reports/konform/issue52f/run
```

```
aenderung offen-vs-zu im Fenster: 1722795 von 1920000 Pixeln (89.73%)
aenderung offen-vs-load im Fenster: 1723733 von 1920000 Pixeln
deckende Brett-Pixel im Fenster: 1643070
davon geaendert offen-vs-zu: 1558986 (94.88%)
geaenderte Pixel, die auf dem Brett liegen: 90.49%
Jaccard(Brett-Alpha, Aenderung): 0.863
```

Die Aenderung offen-vs-zu deckt sich mit der Alpha-Flaeche der Brett-Textur
`hd/objects/0003_inventory-bg-object_0000.png` (Objekt 114, Raum 3, state 0):
94,88 % der deckenden Brett-Pixel aendern sich beim Schliessen, 90,49 % der
geaenderten Pixel liegen auf dem Brett. Das ist der Pixelnachweis, dass im
Schnappschuss `offen` das HD-Brett liegt und nach dem zweiten `key i` wieder
verschwindet.

## Urteil

**Kriterium 1 (Lade-Fall): Ja.** 0 Brett-Zeilen `INVBOARD overlay deferred=1`
im Ladeabschnitt trotz 113 Frames mit `invActive=1`; das Lade-Phantom bleibt
unterdrueckt.

**Kriterium 2 (Oeffnen): Ja.** Nach `key i` 42 Brett-Zeilen, alle in Frames mit
`INVBOARD blast obj114 idx>=0`; der Schnappschuss zeigt das Brett pixelgenau
(94,88 % der Brett-Alpha-Pixel aendern sich beim Schliessen).

Der Fix haengt `hdInvBoardDeferred` jetzt am echten 8-Bit-Zeichnen (Blast-Eintrag
114) statt an der Pixelzaehlung; die Lade-Phantom-Bedingung ist damit weiterhin
ausgeschlossen, ohne die echte Oeffnung zu verlieren.
