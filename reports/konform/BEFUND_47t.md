# Befund #47t – HD-Hooks auf Kernzustand von Akteuren/Objekten/Skripten

Stand 2026-12-09, Lane `/opt/data/worktrees/comi-b`, Branch `fix/lane-b47t`.
Reine Bestandsaufnahme, kein Fix, keine Code-/Asset-Aenderung.

## Grundlage und Nachrechnen

Upstream wurde als `v2026.4.0` (Commit `7d2709da`) nach
`reports/konform/issue47t/upstream/` geklont. Der Fork nennt sich selbst
`2026.2.1git` (`scummvm/fork/base/internal_version.h:19`); die Vergleichsbasis
ist also neuer als die Fork-Basis. Das betrifft nur Nicht-HD-Deltas
(z. B. `scriptOverride` in `room.cpp`, `clipBoundsRect` in `akos.cpp`); alle
`HD_`-Treffer sind eindeutig Fork-Zusatz.

Nachrechnen (erzeugt `diff_*.patch`, `clone.log`, `raw_inventory.txt`):

```
sh reports/konform/issue47t/reproduce.sh
git -C reports/konform/issue47t/upstream describe --tags   # v2026.4.0
grep -rn 'HD_' reports/konform/issue47t/upstream/engines/scumm/{scumm,actor,room,script_v8,akos,object}.cpp \
                 reports/konform/issue47t/upstream/engines/scumm/{scumm,actor,akos,object}.h   # 0 Treffer
```

## Tabelle: Stellen in den sechs Kerndateien

Urteil bezieht sich auf `Actor`/`Object`/`_vars`/`_roomVars`. "Nein" heisst:
Die Stelle existiert im Upstream `v2026.4.0` so nicht (kein `HD_`-Hook).

| Datei:Zeile | Stelle | Urteil | Im Upstream? |
|---|---|---|---|
| `actor.cpp:191` | `initActor`: `HD_TRACE_ACTORS`-Log von `_number`, `_costume`, `_room` | liest nur | nein |
| `actor.cpp:2570` | `drawActorCostume`: `HD_NO_ACTORS` bricht 8-Bit-Zeichnung ab | liest nur / unterdrueckt Zeichnung, kein Kernzustand | nein |
| `actor.cpp:2573` | `HD_SPY`-Log von `_costume`, `_frame`, `_pos` | liest nur | nein |
| `actor.cpp:2618` | `getClipZPlane()` aus dem alten Inline-Block ausgelagert | liest `_forceClip`/`_walkbox`, Semantik unveraendert | nein (nur ausgelagert) |
| `actor.cpp:2634-2639` | `prepareDrawActorCostume`: `_hdNumLimbs`, `_hdLimbCel/DrawX/DrawY/SubCount` = 0 | schreibt Actor-HD-Anzeigefelder, Reset je Zeichnung | nein |
| `actor.cpp:3740` | `setActorCostume`: `HD_TRACE_ACTORS`-Log von `_number`, `_costume`, `_room`, `_visible` | liest nur | nein |
| `akos.cpp:327-341` | `hdRecordLimbCel`: schreibt `_hdLimbCel`, `_hdLimbDrawX/Y`, `_hdNumLimbs`, `_hdLimbSub*` | schreibt Actor-HD-Anzeigefelder, Reset nur in `prepareDrawActorCostume` | nein |
| `akos.cpp:350` | `_hdFacingRight = _drawActorToRight` | schreibt Anzeigefeld | nein |
| `akos.cpp:393`, `455`, `517` | `_hdCurrentCel` aus AKOS-Cel | schreibt Anzeigefeld | nein |
| `akos.cpp:409-411`, `468-469` | `_hdRelX`/`_hdRelY` aus Kostuem-Offsets | schreibt Anzeigefeld; wird bei `limb!=0` nur gesetzt, wenn `_hdRelX==0` (Zeile 409) | nein |
| `akos.cpp:708` | `clipBoundsRect` entfaellt, Clipping in `markAsDirty` | aendert Clipping der Zeichnung, kein Kernzustand | nein (Upstream hat separate Funktion) |
| `object.cpp:651-664` | `hdStampObjectDraw`: schreibt `_hdObjDrawStamp[oi]`, `_hdObjDrawCap`, liest `_numLocalObjects` | schreibt HD-Array, kein Kernzustand | nein |
| `object.cpp:666-671` | `hdResetObjectDrawStamps`: nullt HD-Stempel | schreibt HD-Array | nein |
| `object.cpp:676` | `drawObject`: `HD_NO_OBJECTS` bricht Zeichnung ab | liest nur / unterdrueckt Zeichnung | nein |
| `object.cpp:689-700` | Vollbild-Objekt (Raumhintergrund) wird bei HD-BG uebersprungen; liest `_objs`, `_currentRoom`, `_hdCurrentRoom` | liest Kernzustand, aendert nur Zeichnung | nein |
| `object.cpp:753-757` | `hdStampObjectDraw(obj)` + `HD_TRACE_DRAW`-Log von `od.obj_nr/state` | schreibt HD-Array / liest nur | nein |
| `room.cpp:317-327` | `loadHdBackgroundForRoom`: setzt `_hdClean*` und `_hdCurrentRoom=-1` zurueck, aber nicht `Actor::_hd*`, `_inventoryHDPositions` oder `_hdObjDrawStamp` | kann HD-Zustand zwischen Raeumen behalten | nein |
| `room.cpp:353`, `432` | `_hdCurrentRoom = room` | HD-Buchhaltung | nein |
| `room.cpp:398` | `HD_LOAD_SLOW_MS` verzoegert nur | liest nur | nein |
| `room.cpp:400` | `_bgNeedsRedraw = true` nach HD-BG-Laden | setzt Kern-Redraw-Flag, nicht Actor/Object/Var | nein |
| `script_v8.cpp:274-310` | `readVar`: `HD_TRACE_INVOPEN` loggt `_scummVars`, `_bitVars`, `localvar`, `_currentRoom` | liest nur | nein |
| `script_v8.cpp:318-378` | `writeVar`: normaler `_scummVars[var]=value`-Pfad bleibt; Zusatzcode liest nur `old`/`_currentScript` | liest nur (HD-Teil) | nein |
| `script_v8.cpp:666-669` | Maus-Warp: `x *= _hdScale`, `y *= _hdScale` | schreibt Bildschirm-Mauskoordinaten, nicht Actor/Object/Var | nein |
| `script_v8.cpp:751`, `1120` | `HD_TRACE_EFFEKT` in `o8_roomOps`/`o8_startVideo` | liest `_currentScript`, `_currentRoom`, `_scriptPointer` | nein |
| `script_v8.cpp:1289` | `_inventoryHDPositions[args[1]] = Point(args[2], args[3]+_screenTop)` | schreibt HD-Map; wird nirgends geleert -> kann Zustand zwischen Raeumen behalten | nein |
| `script_v8.cpp:1494-1497` | `_hdLastScriptObj/X/Y/State` in `o8_drawObject` | schreibt reine Debugfelder ohne Leser | nein |
| `scumm.cpp:1052` | `_hdCurrentRoom = 0` bei HD-Init | HD-Buchhaltung | nein |
| `scumm.cpp:3387` | `HD_JUMP_ROOM`: `_actors[VAR(VAR_EGO)]->_room = room`, dann `startScene` | schreibt Kernzustand, nur mit `HD_JUMP_ROOM` | nein |
| `scumm.cpp:3415` | `HD_QUEUE_TEST`: `setObjectState(queueTestNr,1,-1,-1)` | schreibt Objektzustand, nur mit Env | nein |
| `scumm.cpp:3521` | `HD_GIVE_ITEM`: `addObjectToInventory(...)` | schreibt Inventar, nur mit Env | nein |
| `scumm.cpp:3560` | JEV-FIFO: `_actors[VAR(VAR_EGO)]->_room = ziel`, dann `startScene` | schreibt Kernzustand, nur mit `JEV_CMD_FIFO` | nein |
| `scumm.cpp:3607` | JEV-FIFO: `runObjectScript(jobj, jentry, ...)` | fuehrt Skript aus, nur mit `JEV_CMD_FIFO` | nein |
| `scumm.cpp:3676` | JEV-FIFO: `VAR(jn) = jval` | schreibt `_vars`, nur mit `JEV_CMD_FIFO` | nein |
| `scumm.cpp:3757`, `3788` | JEV-FIFO: `startWalkActor(jx,jy,-1)` | schreibt Actor-Ziel/Position, nur mit `JEV_CMD_FIFO` | nein |

## Zusatz: HD-Renderer liest Kernzustand (ausserhalb der sechs Dateien)

Diese Stellen wurden nicht per `HD_`-Grep in den sechs Dateien gefunden, sind
aber fuer die Frage nach Raum-/Koordinatenwirkung entscheidend:

| Datei:Zeile | Stelle | Urteil | Im Upstream? |
|---|---|---|---|
| `gfx.cpp:4054-4069` | Step 2.6 sammelt **jeden** Actor mit `_costume != 0 && _visible`, ohne `_room == _currentRoom` zu pruefen | liest Kernzustand; kann Actor aus einem anderen Raum zeichnen | nein |
| `gfx.cpp:4083-4113` | baut HD-Eintraege aus `_hdLimbCel[]` und `_hdRelX/_hdRelY` | benutzt ggf. in anderem Raum gefuellte HD-Felder -> kann Zustand zwischen Raeumen behalten | nein |
| `gfx.cpp:3316-3320` | `_inventoryHDPositions.find(od.obj_nr)` ueberschreibt `(0,0)`-FLOBJ-Position | liest HD-Map, die nie geleert wird | nein |
| `gfx.cpp:2951` | `hdResetObjectDrawStamps()` einmal je Bild | setzt HD-Stempel zurueck | nein |

## Rangliste: Kandidaten fuer die gemeldete Doppelung

1. **`gfx.cpp:4054-4069` (mit `4083-4113`)** – Die HD-Kostuemschleife nimmt
   jeden `_visible`-Actor mit Kostuem auf, ohne den Raum zu pruefen; die
   `_hdLimbCel`/`_hdRelX`-Werte stammen aus dem letzten 8-Bit-Draw und werden
   von `initActor(-1)` nicht zurueckgesetzt. Damit kann ein Actor nach der
   Rueckkehr ohne neue Skript-Allokation an seiner alten Relativposition
   (z. B. `(-46, 93)`) erneut gezeichnet werden.
2. **`script_v8.cpp:1289` + `gfx.cpp:3316`** – `_inventoryHDPositions` wird pro
   `superBlastObject` gefuellt und nirgends geleert. Wird eine Objektnummer in
   Raum 14 wiederverwendet, kann die alte Leistenposition die `(0,0)`-Position
   des FLOBJ ueberschreiben und eine statische Zeichnung an festen Koordinaten
   erzeugen.
3. **`room.cpp:317-327`** – `loadHdBackgroundForRoom` setzt nur Hintergrund und
   `_hdCurrentRoom` zurueck, nicht die Actor-`_hd*`-Felder, nicht
   `_inventoryHDPositions` und nicht `_hdObjDrawStamp`. Erst dieser fehlende
   Reset laesst die Kandidaten 1 und 2 den Raumwechsel ueberleben.

## Fazit

Keine der unbedingt laufenden HD-Stellen in den sechs Kerndateien schreibt
`_room`, `_pos`, `_costume`, `_scummVars` oder `_objs`; die einzigen
Schreibzugriffe auf Kernzustand liegen in den env-gesteuerten Mess-/JEV-Zweigen
(`scumm.cpp:3387`, `3415`, `3521`, `3560`, `3607`, `3676`, `3757/3788`).
Die regelmaessigen HD-Schreibungen betreffen ausschliesslich neue
Anzeigefelder (`Actor::_hd*`, `_hdObjDrawStamp`, `_inventoryHDPositions`,
`_hdCurrentRoom`), von denen `_inventoryHDPositions` und die `Actor::_hd*`-Felder
bei einem Raumwechsel nicht zurueckgesetzt werden und deshalb als Zustand ueber
Raeume weiterleben koennen. Die glaubwuerdigste Erklaerung der gemeldeten
Doppelung ist daher kein HD-Schreibzugriff auf den Kernzustand, sondern die
HD-Sammelschleife in `gfx.cpp:4054-4069`, die jeden `_visible`-Actor mit
Kostuem ohne Pruefung von `_room == _currentRoom` aufnimmt und dabei die zuletzt
in einem anderen Raum gefuellten `_hdLimbCel`/`_hdRelX`-Werte benutzt.
