# Befund #47u – Huhn-Doppelung Raum 14: stammen die falschen Plaetze aus stale HD-Offsets anderer Raeume?

Stand 2026-12-09, Lane `/opt/data/worktrees/comi-b`, Branch `fix/lane-b47u`.
Savegame `reports/konform/issue47/run_save47/saves/comi.s14` (Melder-Save).
Szenario wie #47e/#47f: Start Raum 9, FIFO `room 9` nach F=60, `room 14` nach F=90,
Ende F=200. Ein Prozess je Lauf, nur die vorhandenen Trace-Schalter plus das neue
env-gesteuerte Raum-Gate.

## Aenderung (Commit `fbb2d2b8`)

`scummvm/fork/engines/scumm/gfx.cpp`, Sammelschleife Step 2.6:

- `HD_ACTOR_ROOM_GATE` gesetzt: Akteure mit `a->_room != _currentRoom` werden
  uebersprungen. Ohne die Variable bleibt der Pfad unveraendert.
- Die `HD_SPY`-Zeile (`AKTEUR ...`) loggt zusaetzlich `raum=%d rel=%d,%d`
  (`a->_room`, `a->_hdRelX`, `a->_hdRelY`).

Build: `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-b/scummvm/fork/build-x11`

## Laeufe

```
RUN=$PWD/reports/konform/issue47u/run_ohne GATE=0 reports/konform/issue47u/run_ab.sh
RUN=$PWD/reports/konform/issue47u/run_mit  GATE=1 reports/konform/issue47u/run_ab.sh
```

Beide `rc=0`. Raumwechsel:

```
grep -a 'ROOM CHANGE' reports/konform/issue47u/run_ohne/hd_state.log
# F=0 room 9 / F=14 room 14 / F=61 room 9 / F=91 room 14
grep -a 'ROOM CHANGE' reports/konform/issue47u/run_mit/hd_state.log
# F=0 room 9 / F=14 room 14 / F=61 room 9 / F=92 room 14
```

## Tabelle je Lauf

| Messung | ohne `HD_ACTOR_ROOM_GATE` | mit `HD_ACTOR_ROOM_GATE=1` | Befehl |
|---|---|---|---|
| Akteure im Sammelschritt mit `raum != aktueller Raum` **und** `sichtbar=1` **und** `akos!=0` (Gate-Kandidaten) | **0** | **0** | `python3 reports/konform/issue47u/pruefe_gate.py` |
| HD-Eintraege gesamt (alle Akteure, nur `skip=-`) | 975 in 132 Frames (5..8 je Frame) | 975 in 132 Frames (5..8 je Frame) | dito |
| Huhn-Zeichnungen (`costume 0067/0068/0069/0070`) | 1107 | 1099 | `python3 reports/konform/issue47u/pruefe_koordinaten.py` |
| HD-`drawX/drawY` weicht von `4 * 8-Bit-x/y` ab | **0** von 1107 | **0** von 1099 | dito |
| Frames, in denen HD-Huhn-Akteursmenge != 8-Bit-Huhn-Akteursmenge | **0** von 132 | **0** von 132 | `python3 reports/konform/issue47u/vergleiche_sets.py` |
| Huhn-Zeichnungen je Frame, erster Aufenthalt F=14..60 | 5 | 5 | `python3 reports/konform/issue47u/zaehle_draw.py` |
| Huhn-Zeichnungen je Frame, nach Rueckkehr F>=92 | 8 | 8 | dito |

Der Unterschied 1107/1099 ist die nicht deterministische Huhn-Bewegung
(andere Akteur-Slots gezeichnet), nicht das Gate: in beiden Laeufen ist pro Frame
die HD-Menge exakt gleich der 8-Bit-Menge (`only8` und `onlyHD` leer).

## Fuenf Huhn-Akteure 21/26/27/29/30 nach der Rueckkehr

`python3 reports/konform/issue47u/tabelle.py` (Werte aus `hd_actor_probe.log` bzw.
`DRAWHC`-Zeilen, F>=92):

| Lauf | Akteur | `raum` | `rel` (eindeutig, F>=92) | HD-gezeichnete Frames | `skip` |
|---|---|---|---|---|---|
| ohne Gate | 21 | 14 | -40,-94; -40,-95; -41,-87; -41,-92; -58,-71; -70,-71 | 105 | `-` |
| ohne Gate | 26 | 14 | 0,0 | 105 | `-` |
| ohne Gate | 27 | 14 | 0,0 | 105 | `-` |
| ohne Gate | 29 | 14 | 0,0 | 0 | `offscreen` 105 |
| ohne Gate | 30 | 14 | 0,0 | 105 | `-` |
| mit Gate | 21 | 14 | -40,-95; -41,-85; -41,-87; -58,-71; -70,-71 | 0 | `offscreen` 105 |
| mit Gate | 26 | 14 | -40,-72; -40,-94; -40,-95; -41,-87; -58,-71; -70,-71 | 105 | `-` |
| mit Gate | 27 | 14 | -40,-95; -41,-88; -41,-92; -41,-93; -41,-94; -41,-95 | 105 | `-` |
| mit Gate | 29 | 14 | 0,0 | 0 | `offscreen` 105 |
| mit Gate | 30 | 14 | -40,-95; -41,-85; -41,-87 | 105 | `-` |

Alle fuenf sind nach der Rueckkehr `raum=14`; kein `rel` stammt aus Raum 9/10/15.
Akteur 29 bleibt mit `rel=0,0` offscreen. Die unterschiedlichen `rel`-Werte
zwischen den Laeufen sind bewegte Huhn-Cels, keine Raum-Altlast.

Zur Pixel-/Bildfrage: Da in beiden Laeufen **kein** Akteur mit fremdem `raum`
sichtbar und mit Kostuem im Sammelschritt ankommt, entfernt das Gate 0
HD-Eintraege. Ein HD-Huhn an einer Stelle ohne 8-Bit-Gegenstueck waere ein
`DRAWHC skip=-` ohne korrespondierendes `DRAW8 skip=-`; die Mengendifferenz ist
in allen 132 Huhn-Frames 0 (`nurHD`/`nur8` leer). Die Pixelzahl der HD-Zeichnung
ohne 8-Bit-Gegenstueck ist damit **0**; die 1107/1099 HD-Huhn-Eintraege liegen
exakt auf `4 * 8bit` (0 Abweichungen).

## Fazit (drei Saetze)

Nein: In diesem Melder-Szenario kommen die falschen Plaetze/Doppelungen nicht von
veralteten `_hdRelX/_hdRelY/_hdLimbCel` eines Akteurs aus einem anderen Raum –
es erreicht kein fremd-raeumiger, sichtbarer Kostuem-Akteur die HD-Sammelschleife
(0 Gate-Kandidaten), und das Gate aendert an 975 HD-Eintraegen und 132 Huhn-Frames
nichts. Nach der Rueckkehr stehen alle fuenf Akteure 21/26/27/29/30 in `raum=14`;
die Zunahme von 5 auf 8 Huhn-Zeichnungen ist in beiden Laeufen zugleich im
8-Bit- und HD-Pfad vorhanden, also Skript-/Zustandssache (Skript 88, vgl. #47d/#47e),
keine stale-Raum-Offset-Doppelung. Die env-gesteuerte Aenderung bleibt als
diagnostischer Schalter, weil die A/B-Messung keinen Unterschied zeigt.
