# BEFUND 50 – HD-Ebenen werden beim Laden nicht vollstaendig neu aufgebaut

**Ergebnis:** `loadState` hat den HD-Hintergrund bereits ueber den 46c-Hook
nachgeladen, aber zwei Dinge des normalen Raumeintritts fehlten:

1. `startScene` setzt `_fullRedraw = true`; `loadState` setzte nur
   `_completeScreenRedraw = true`. Damit zeichnete `redrawBGAreas` nach dem Laden
   nur die als dirty markierten Streifen neu, nicht alle Hintergrundstreifen und
   Objektmasken.
2. Der HD-Raumwechselblock in `renderHDComposite` (Objekt-Zeichenstempel
   zuruecksetzen, HD-Objekte und AKOS-Kostueme vorladen) hing allein an
   `_currentRoom != prevRoom`. Beim Laden in denselben Raum (globales
   ScummVM-Menue ueber dem laufenden Raum) blieb er deshalb aus.

Der Fix setzt in `loadState` dieselben zwei Signale wie ein Raumeintritt:
`_fullRedraw = true` und `_hdForceRoomRefresh = true`; der Renderblock prueft
zusaetzlich dieses Flag. Der HD-Hintergrund selbst wurde nicht angetastet.

## 1. Ort der Luecke

- Raumeintritt: `scummvm/fork/engines/scumm/room.cpp:163` setzt
  `_fullRedraw = true`, `room.cpp:314` ruft `loadHdBackgroundForRoom(room)`.
- HD-Raumwechselblock: `scummvm/fork/engines/scumm/gfx.cpp:2864`
  `if (_currentRoom != prevRoom)`, darin `hdResetObjectDrawStamps()`
  (`gfx.cpp:2868`) und die Objekt-/Kostuemvorladung.
- Ladepfad vor dem Fix: `scummvm/fork/engines/scumm/saveload.cpp:854-860`
  lud nur `setupRoomSubBlocks()` und `loadHdBackgroundForRoom(_currentRoom)`,
  setzte aber kein `_fullRedraw` und konnte den Renderblock bei gleichem
  Raum nicht ausloesen.
- Nach dem Fix: `saveload.cpp:862-869` setzt `_fullRedraw = true` und
  `_hdForceRoomRefresh = true`; `scumm.h:645` fuehrt das Flag;
  `gfx.cpp:2864` prueft es und loescht es nach dem Block.

## 2. Messbeleg (vorher / nachher)

Messweg ohne neuen Schalter: die vorhandenen `hdPrintf`-Zeilen
`ROOM CHANGE: entering room ...` und `ROOM OBJ: ...` in `hd_state.log` sowie
`HD: loaded bg ...` aus `loadHdBackgroundForRoom`. Zusaetzlich `HD_TRACE_ARM=1`
fuer die Arm-Zeilen. Es wurden keine Dateien ausserhalb der Lane geschrieben.

Lauf A – normaler Raumeintritt (funktioniert), `--boot-param=25`:
`F=0 ROOM CHANGE: entering room 25`, danach 6 `ROOM OBJ:`-Zeilen und
`F=0 PREWARM: room 25 — 0 objects, 117 costume frames cached`.

Lauf B – Laden in denselben Raum (kaputt), `--boot-param=25` + FIFO `load 0`
(Slot 0 ist ebenfalls Raum 25):

| Groesse | vorher (main) | nachher (Fix) |
|---|---:|---:|
| HD-BG nach Load | `HD: loaded bg for room 25` | `HD: loaded bg for room 25` |
| `ROOM CHANGE` gesamt | 1 (nur F=0) | 2 (F=0 und F=30) |
| `ROOM OBJ:` gesamt | 6 | 12 (6 davon beim Load-Refresh F=30) |
| Refresh nach Load | fehlt | `F=30 ROOM CHANGE: entering room 25, 200 objects` |
| `step2 invArea` nach Load | `fg=944064/1326080 (71.2%) hdRoom=25 curRoom=25` | identisch, aber nach vollem Refresh |

Belege vorher: `reports/konform/issue50/archive_before/run_sameload_before/`
(`run.log:87` Load, `hd_state.log:22/36` einziger ROOM CHANGE/PREWARM).
Belege nachher: `reports/konform/issue50/run_sameload/`
(`run.log:85` Load, `run.log:90` HD-BG, `hd_state.log:310` erzwungener
ROOM CHANGE mit sechs `ROOM OBJ:`-Zeilen ab F=30).

Lauf C – Buchraum 92 -> Slot 0 (Raum 25), der in der Issue genannte F5-Pfad:
Hier aendert sich die Raumnummer (92 -> 25), deshalb lief der Renderblock schon
vorher. Der Fix aendert die Zahlen nicht und bricht den Pfad nicht:

| Groesse | vorher | nachher |
|---|---:|---:|
| `ROOM CHANGE` | 3 (F=0, F=23, F=71) | 3 (F=0, F=23, F=69) |
| `ROOM OBJ:` | 46 | 46 |
| HD-BG nach Load | `loaded bg for room 25` | `loaded bg for room 25` |

Belege: `reports/konform/issue50/archive_before/run_bookload_before/` und
`reports/konform/issue50/run_bookload/`.

Damit ist die Luecke genau der Teil, den 46c noch offen liess: Hintergrund neu
laden war vorhanden, der volle Strip-/Objektmasken-Refresh und der HD-Objekt-/
Kostuem-Neuaufbau beim Laden in denselben Raum fehlten.

## 3. Build und Laeufe

- Build:
  `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-c/scummvm/fork/build-x11`
  → `LINK scummvm`, rc=0.
- Vor jedem Lauf `pgrep -a scummvm` leer, `DISPLAY=:99 xdpyinfo` ok.
- Skripte:
  - `reports/konform/issue50/run_sameload.sh` (boot-param 25, FIFO `load 0`)
  - `reports/konform/issue50/run_bookload.sh` (boot-param 25, FIFO `room 92`,
    `load 0`)
- Alte Laeufe wurden nach `reports/konform/issue50/archive_before/` verschoben,
  nicht geloescht.

## 4. Urteil

Der Ladepfad baute den HD-Hintergrund auf, aber nicht den Rest des Raumeintritts:
kein volles `_fullRedraw` (Objektmasken) und kein HD-Raumwechselblock
(Zeichenstempel, Objekt-/AKOS-Kostuemebenen), solange die Raumnummer gleich blieb.
Der Fix holt beides mit zwei Zeilen im Ladepfad und einer Flag-Pruefung im
Renderblock nach; keine Umbauten, kein Asset-Tausch.

## 5. Dateien

```
Befund      reports/konform/BEFUND_50.md
Code        scummvm/fork/engines/scumm/saveload.cpp:862-869
            scummvm/fork/engines/scumm/scumm.h:643-645
            scummvm/fork/engines/scumm/gfx.cpp:2864-2866
Vorher      reports/konform/issue50/archive_before/run_sameload_before/
Nachher     reports/konform/issue50/run_sameload/
Buchpfad    reports/konform/issue50/archive_before/run_bookload_before/,
            reports/konform/issue50/run_bookload/
Skripte     reports/konform/issue50/run_sameload.sh,
            reports/konform/issue50/run_bookload.sh
```
