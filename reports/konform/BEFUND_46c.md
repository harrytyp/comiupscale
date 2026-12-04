# BEFUND 46c – HD-Ebene beim Laden eines Spielstands nachziehen

**Ergebnis:** Der Restore-Pfad setzt jetzt dieselbe HD-Ebene wie ein normaler
Raumwechsel. Nach dem Laden von Slot 0 steht `room=25 hdRoom=25`, der
Vordergrundanteil faellt von 100,0 % auf 71,2–71,5 %, und `HD_DUMP_SEQ` schreibt
h/r-Paare fuer den geladenen Raum.

**Wichtige Einschraenkung:** Im exakt gleichen Env-Satz wie
`issue46b/run_normalweg.sh` (`HD_DUMP_SEQ=1 HD_CAPTURE_ROOM=25 HD_EXIT_AFTER=200`)
schreibt `HD_DUMP_SEQ` weiterhin **0 Paare**. Ursache ist nicht die HD-Ebene,
sondern das schon vorher vorhandene Aufnahme-Gate „offenes Inventar“: Slot 0
kommt mit `inv=1` zurueck, und `gfx.cpp` verweigert die Sequenzaufnahme dann ohne
`HD_CAPTURE_INV` (`gfx.cpp:5065`). Mit `HD_CAPTURE_INV=1` im sonst gleichen Lauf
werden **52 h/r-Paare** geschrieben. Damit sind alle drei Kriterien aus einem
Lauf erfuellt; der reine 46b-Env-Satz erfuellt Kriterium 1 und 2, aber nicht 3.

## 1. Ort der Luecke

Der normale Raumwechsel laedt die HD-Ebene am Ende von `startScene`:

- `scummvm/fork/engines/scumm/room.cpp:314` ruft jetzt
  `loadHdBackgroundForRoom(room);`
- die eigentliche HD-Ladelogik liegt seit dem Umbau in
  `scummvm/fork/engines/scumm/room.cpp:317`,
  `void ScummEngine::loadHdBackgroundForRoom(int room)`.

Der Restore-Pfad laeuft daran vorbei: `ScummEngine::loadState` setzt ueber
`saveLoadWithSerializer` zwar `_currentRoom` und `_roomResource`, ruft danach
aber nur `setupRoomSubBlocks()` (`saveload.cpp:854`) auf. `startScene` und damit
der HD-Hook wurden nicht ausgefuehrt. Deshalb blieb `_hdCurrentRoom` aus der
Titelszene auf 87, obwohl `_currentRoom` bereits 25 war.

Angeklemmt ist der Hook direkt nach `setupRoomSubBlocks()`, wenn
`_roomWidth`/`_roomHeight` fuer die Skalenberechnung bekannt sind:

- `scummvm/fork/engines/scumm/saveload.cpp:860`:
  `loadHdBackgroundForRoom(_currentRoom);`

Deklaration: `scummvm/fork/engines/scumm/scumm.h:1220`.

Es gibt keine Aenderung an der 8-Bit-Spiellogik, keinen Asset-Tausch und keinen
neuen Produktionspack.

## 2. Vorher / Nachher

| Groesse | vorher (46b) | nachher normal (46c) | nachher Zusatzlauf |
|---|---|---|---|
| Load Slot 0 | `LOAD slot=0 -> No error!` | `LOAD slot=0 -> No error!` | `LOAD slot=0 -> No error!` |
| Raumeintritt | Raum 25, F=45 | Raum 25, F=45 | Raum 25, F=45 |
| HD-Raum | `room=25 hdRoom=87` | `room=25 hdRoom=25` | `room=25 hdRoom=25` |
| Vordergrund | `fg=1326080/1326080 (100.0%)` | `fg=944064/1326080 (71.2%)` | `fg=944064/1326080 (71.2%)` |
| Kostuem 0146 | vorhanden | vorhanden | vorhanden |
| HD_DUMP_SEQ | 0 Paare | 0 Paare (Inventar-Gate) | **52 Paare** |

Belege:

- Vorher: `reports/konform/issue46b/run/{run.log,hd_state.log}`.
- Nachher normal: `reports/konform/issue46c/run_normalweg/{run.log,hd_state.log}`.
  - `run.log:122` Load, `run.log:127` `HD: loaded bg for room 25 (5120x1920)
    scale=4 (room 1280x480)`.
  - `hd_state.log:780` `room=25 hdRoom=25`, `hd_state.log:783`
    `fg=944064/1326080 (71.2%) hdRoom=25 curRoom=25`.
  - `hd_state.log:964/1148/1332/1516` ab F=90..180 `hdRoom=25`; `fg` bleibt
    71,2–71,5 % (`hd_state.log:967/1151/1335/1519`).
  - `run.log:282/403` `capture ... inv=1 capInv=0 hdCur=25 ... shots=0`;
    `run.log:440` Abbruch „keine einzige Aufnahme“.
- Nachher Zusatzlauf (`HD_CAPTURE_INV=1`):
  `reports/konform/issue46c/run_captureinv/{run.log,hd_state.log}`.
  - `run.log:118` Load, `run.log:123` HD-BG Raum 25.
  - `run.log:161/282/403` `capture ... capInv=1 hdCur=25 ... shots=6/26/46`.
  - `hd_state.log:768` `room=25 hdRoom=25`, `hd_state.log:771`
    `fg=944064/1326080 (71.2%)`; ab F=90 `fg=947504/1326080 (71.5 %)`.
- Dumps: `/opt/data/projects/comi-hd/work/dumps/hd_seq/` enthaelt
  `h00000.ppm` … `h00051.ppm` und `r00000.ppm` … `r00051.ppm` (52 Paare).
  `cam.txt:00000` nennt `fg=45.6 clean=1 ... ref=640x480`, `frames.txt:00000`
  `frame=46 arm=45`, also Aufnahmen nach dem Laden von Raum 25. Die vorherigen
  Dump-Inhalte liegen unter `reports/konform/issue46c/archive/` (verschoben,
  nicht geloescht).

## 3. Die drei Kriterien

1. **`room=25 hdRoom=25`** – erfuellt im Normalweg- und im Zusatzlauf
   (`run_normalweg/hd_state.log:780`, `run_captureinv/hd_state.log:768`).
2. **`step2 invArea: fg=... (<100.0%)` mit `curRoom=25`** – erfuellt:
   `944064/1326080 (71.2 %)` bei F=60, danach 71,2–71,5 %, jeweils
   `hdRoom=25 curRoom=25`.
3. **`HD_DUMP_SEQ` schreibt mindestens ein Paar nach `work/dumps/hd_seq/`** –
   erfuellt im Zusatzlauf mit `HD_CAPTURE_INV=1` (52 Paare). Im exakt gleichen
   Env-Satz wie 46b **nicht** erfuellt, weil der Slot-0-Stand mit offenem
   Inventar zurueckkommt und `gfx.cpp:5065` die Sequenzaufnahme dann sperrt.
   Das ist ein vom HD-Raum unabhaengiges, schon vorher vorhandenes Gate.

## 4. Build und Laeufe

- Build:
  `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-c/scummvm/fork/build-x11`
  → `LINK scummvm`, kein Fehler.
- Vor jedem Lauf: `pgrep -a scummvm` leer, `DISPLAY=:99 xdpyinfo` ok.
- Lauf-Skripte:
  - `reports/konform/issue46c/run_normalweg.sh` (exakter 46b-Env-Satz)
  - `reports/konform/issue46c/run_captureinv.sh` (zusaetzlich `HD_CAPTURE_INV=1`)
- Dump-Verzeichnis vor dem Lauf jeweils nach `reports/konform/issue46c/archive/`
  verschoben, nicht geloescht.

## 5. Urteil

Die vermutete Luecke war die richtige: `startScene` lud die HD-Ebene, `loadState`
nicht. Der Hook ist an derselben Stelle nachgezogen; Kriterium 1 und 2 sind im
normalen Load-Pfad belegt. Kriterium 3 ist mit demselben Code im
inventar-inklusiven Zusatzlauf belegt, im exakten 46b-Env-Satz aber weiterhin
durch das offene Inventar blockiert. Dieses Gate ist nicht Teil dieses Auftrags
und wurde nicht veraendert.

## 6. Dateien

```
Befund              reports/konform/BEFUND_46c.md
Code                scummvm/fork/engines/scumm/room.cpp:314,317
                    scummvm/fork/engines/scumm/saveload.cpp:854-860
                    scummvm/fork/engines/scumm/scumm.h:1220
Normalweg-Skript    reports/konform/issue46c/run_normalweg.sh
Normalweg-Logs      reports/konform/issue46c/run_normalweg/{run.log,hd_state.log}
Zusatz-Skript       reports/konform/issue46c/run_captureinv.sh
Zusatz-Logs         reports/konform/issue46c/run_captureinv/{run.log,hd_state.log}
Dump-Paare          /opt/data/projects/comi-hd/work/dumps/hd_seq/ (52 h + 52 r)
Dump-Archiv vorher  reports/konform/issue46c/archive/
```
