# Befund #47h – Werden die 5 Huhn-Akteure nach der Rueckkehr neu allokiert oder reaktiviert?

Stand 2026-12-05, Lane `/opt/data/worktrees/comi-b`, Branch `fix/lane-b47h`
(von `origin/main` = `85d05b44`). Savegame
`reports/konform/issue47/run_save47/saves/comi.s14`. Reine Messung, kein Fix.

## Antwort in einem Satz

Die fuenf Akteure **21, 26, 27, 29, 30 werden nach der Rueckkehr nicht neu
allokiert, sondern reaktiviert**: Beim Raum-14-Wiedereintritt (`F=91`) laeuft
**kein** `initActor(-1)` (das ist die einzige allokierende Stelle, `resetScumm`),
sondern nur **Skript 88** mit `o8_actorOps SO_DEFAULT` (`Actor::initActor(0)`,
`engines/scumm/script_v8.cpp:826-827`) und `SO_COSTUME`
(`script_v8.cpp:795-796`) sowie `putActor`; `initActor(0)` setzt weder
`_costume` noch `_room` noch `_visible` (Code unten). Der 8-Bit-Pfad zeichnet
im selben Log exakt dieselbe Akteursmenge wie der HD-Pfad.

## Messlauf

Wie `reports/konform/issue47b/run_capture.sh`, zusaetzlich `HD_TRACE_ACTORS=1`,
ohne `HD_DUMP_SEQ` (reine Log-Messung). Neues Harness:
`reports/konform/issue47h/run_capture.sh`.

```
bash reports/konform/issue47h/run_capture.sh runA 120 none
# run=runA rc=0 exit=120 schedule=none
# state_lines=13314 initactor=163 setcostume=3

bash reports/konform/issue47h/run_capture.sh runB 360 return
# run=runB rc=0 exit=360 schedule=return
# state_lines=44098 initactor=182 setcostume=22
```

Raumwechsel (`grep -an 'ROOM CHANGE' .../hd_state.log`):

```
runA: F=0 room 9 ; F=14 room 14
runB: F=0 room 9 ; F=14 room 14 ; F=62 room 9 ; F=91 room 14
```

`runA` ist der erste Aufenthalt, `runB` die Rueckkehr ueber Raum 9
(`room 9` nach Frame 60, `room 14` nach Frame 90).

## Frame-Zuordnung von INITACTOR/SETCOSTUME

`INITACTOR`/`SETCOSTUME` schreiben (`engines/scumm/actor.cpp:191` bzw. `:3734`)
die Frame-Nummer **nicht** mit, nur `t=` (Millis). Sie werden direkt in
`hd_state.log` geschrieben, waehrend die `F=`-Zeilen ueber `hdPrintf`
(`engines/scumm/gfx.cpp:5692`) gepuffert sind. Die Zuordnung erfolgt deshalb
ueber die Dateiposition: die Rueckkehr-Bloecke stehen nach der letzten
`F=90`-Zeile und vor `FRAMESTATE t=...` / der ersten `F=91`-Zeile, also am
Uebergang `F=90 -> F=91` (Raum-14-Eintritt). Nachrechenbar mit
`reports/konform/issue47h/analyse_47h.sh` (Abschnitt „mode=0 bei Rueckkehr“).

## Tabelle: die fuenf Akteure (Log `runB/hd_state.log`)

`INITACTOR(F=91)` = erster `mode=0`-Aufruf beim Wiedereintritt (der letzte in
diesem Lauf). `erster DRAW8` = erste `DRAW8`-Zeile ueberhaupt; `DRAW8(F=91+)` =
erste `DRAW8`-Zeile nach der Rueckkehr (Fenster beginnt bei F=95).

| Akteur | INITACTOR `mode=-1` (Allokation) | INITACTOR(F=91) `mode=0` | SETCOSTUME(F=91) | erster DRAW8 | DRAW8(F=91+) | INITACTOR-Aufrufe gesamt |
|---:|---|---|---|---|---|---:|
| 21 | t=2554 pre-F0, t=4781 F=13 | `old=0068 room=14` t=13984 | `0068->0068 room=14 vis=1` | F=14 `room=14 vis=1 costume=0068 skip=offscreen` | F=95 `skip=-` | 3 (2x -1, 1x 0) |
| 26 | t=2554 pre-F0, t=4781 F=13 | `old=0067 room=14` t=13985 | `0067->0067 room=14 vis=1` | F=14 `room=14 vis=1 costume=0067 skip=offscreen` | F=95 `skip=offscreen` | 3 (2x -1, 1x 0) |
| 27 | t=2554 pre-F0, t=4781 F=13 | `old=0067 room=14` t=13985 | `0067->0068 room=14 vis=1` | F=14 `room=14 vis=1 costume=0067 skip=offscreen` | F=95 `skip=offscreen` | 3 (2x -1, 1x 0) |
| 29 | t=2554 pre-F0, t=4781 F=13 | `old=0013 room=10` t=13985 | `0013->0067 room=10 vis=0` | F=14 `room=10 vis=0 costume=0013 skip=not_in_room` | F=95 `room=14 vis=1 skip=-` | 3 (2x -1, 1x 0) |
| 30 | t=2554 pre-F0, t=4781 F=13 | `old=0000 room=15` t=13986 | `0000->0070 room=15 vis=0` | F=14 `room=15 vis=0 costume=0000 skip=not_in_room` | F=95 `room=14 vis=1 skip=offscreen` | 3 (2x -1, 1x 0) |

Rohzeilen (Auszug `analyse_47h.txt`):

```
9840:INITACTOR i=21 mode=0 old=0068 room=14 t=13984
9841:SETCOSTUME i=21 old=0068 new=0068 room=14 visible=1 t=13984
9850:INITACTOR i=26 mode=0 old=0067 room=14 t=13985
9851:SETCOSTUME i=26 old=0067 new=0067 room=14 visible=1 t=13985
9852:INITACTOR i=27 mode=0 old=0067 room=14 t=13985
9853:SETCOSTUME i=27 old=0067 new=0068 room=14 visible=1 t=13985
9856:INITACTOR i=29 mode=0 old=0013 room=10 t=13985
9857:SETCOSTUME i=29 old=0013 new=0067 room=10 visible=0 t=13986
9858:INITACTOR i=30 mode=0 old=0000 room=15 t=13986
9859:SETCOSTUME i=30 old=0000 new=0070 room=15 visible=0 t=13986
```

Bemerkenswert: Fuer **21, 26, 27** ist beim Wiedereintritt `old == new` bzw.
bereits `room=14 vis=1`; sie waren schon beim ersten Aufenthalt in Raum 14 und
sichtbar, aber `offscreen` (F=14 `skip=offscreen`) und werden nach der
Rueckkehr (je nach Bewegung) gezeichnet. **29/30** kommen mit `room=10/15
vis=0` an, werden per `putActor` nach Raum 14 geholt und sind ab `F=91`
`room=14 visible=1` (Log: `F=91 ACTORS i=29 ... room=14 ... visible=1`,
`F=91 ACTORS i=30 ... room=14 ... visible=1`). Dass im konkreten Lauf nur
**21 und 29** aus der Fuenfermenge auch gezeichnet werden (26/27/30 bleiben
`offscreen`), ist die bekannte bewegungsabhaengige Teilmenge aus #47e; die
Allokationsfrage ist davon unabhaengig.

## Wer legt sie an / schaltet sie sichtbar?

Kette (Engine, Fork = Upstream in diesem Bereich):

1. **Allokation** nur in `ScummEngine::resetScumm`
   (`engines/scumm/scumm.cpp:2012`): alte Actors `delete` (`:2085`), dann
   `new Actor_v7(...)` (`:2095`) und `_actors[i]->initActor(-1)` (`:2109`).
   Das erklaert die beiden `mode=-1`-Bloecke (t=2553 Engine-Start, t=4779
   Savegame-Laden, jeweils **vor** dem ersten `F=14`).
2. **Skript 88** ruft `o8_actorOps` (`engines/scumm/script_v8.cpp:780`,
   Dispatch `:175`): `SO_DEFAULT` -> `a->initActor(0)` (`:826-827`),
   `SO_COSTUME` -> `a->setActorCostume(...)` (`:795-796`). Die Skript-ID 88
   ist bereits in `BEFUND_47d.md` mit einer temporaeren `SCRIPTSET`-Spur
   belegt (`reports/konform/issue47c/runD/hd_state.log`: 26 Zeilen
   `SCRIPTSET ... script=88`, davon `i=18..30` je `DEFAULT`+`COSTUME`).
3. **Sichtbar/Schaltbar** macht sie `putActor`: `o6_putActorAtXY`
   (`engines/scumm/script_v6.cpp:1596`, in v8 registriert
   `script_v8.cpp:162`) setzt `a->_room`, der Kern
   `Actor::putActor` (`engines/scumm/actor.cpp:1769`) setzt `_pos`, `_room`
   und `_needRedraw`; `_visible` bleibt unveraendert. Fuer 29/30 ist genau
   das der Wechsel `room=10/15 -> room=14` zwischen dem `F=91`-INITACTOR-Block
   und `F=91 ACTORS`.

`Actor::initActor(0)` ist **keine** Neuanlage und aendert auch keinen
sichtbaren Zustand: `_costume`/`_room`/`_facing` werden nur bei `mode == 1 ||
mode == -1` zurueckgesetzt (`engines/scumm/actor.cpp:223-230`), bei `mode == 0`
faellt der Code in keinen dieser Zweige. Deshalb ist der `F=91`-Block ein
Reset von Animations-/Laufzustand, keine Allokation.

## Vergleich mit dem ersten Aufenthalt (runA)

`runA` hat fuer die fuenf **keinen** `mode=0`-Aufruf und **keine**
`SETCOSTUME`-Zeile (je 0). Der Zustand (`room`, `costume`, `visible`) kommt
beim ersten Aufenthalt direkt aus dem Savegame; Skript 88 laeuft erst beim
echten Wiedereintritt in `runB` (`F=91`).

## 8-Bit gegen HD (aus demselben Log)

Gezeichnete Mengen (`skip=-`), `runB`:

```
DRAW8  F=14..40:  18 20 22 23 24
DRAWHC F=14..40:  18 20 22 23 24
DRAW8  F=95..359: 20 21 22 23 24 25 28 29
DRAWHC F=95..359: 20 21 22 23 24 25 28 29
```

`DRAW8` und `DRAWHC` sind in beiden Fenstern identisch; die Reaktivierung
weicht damit **nicht** vom Original-8-Bit-Pfad ab (beide 3796 Zeilen).

## Urteil

**Reaktiviert, nicht neu allokiert:** Beim Wiedereintritt in Raum 14
(`F=91`) legt **Skript 88** ueber `o8_actorOps SO_DEFAULT`
(`script_v8.cpp:826-827`, `Actor::initActor(0)`) und `SO_COSTUME`
(`script_v8.cpp:795-796`) die bereits existierenden Actor-Slots neu fest und
holt 29/30 per `putActor` (`script_v6.cpp:1596`/`actor.cpp:1769`) nach Raum 14;
eine Neuanlage (`initActor(-1)`/`resetScumm`, `scumm.cpp:2095/2109`) findet
dort nicht statt. Der Original-8-Bit-Pfad zeichnet im selben Log dieselbe
Menge wie der HD-Pfad, also keine Abweichung.

## Nachrechnen

```
bash reports/konform/issue47h/analyse_47h.sh
```

Rohlogs: `reports/konform/issue47h/runA/hd_state.log`,
`reports/konform/issue47h/runB/hd_state.log`; Ausgabe:
`reports/konform/issue47h/analyse_47h.txt`.

## Kein Fix

Reine Messung. Kein Code, kein Asset, kein Eingriff in `hd/`, nichts geloescht.
