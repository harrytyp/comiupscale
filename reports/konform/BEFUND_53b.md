# BEFUND 53b – Tastendruck `i` auf dem Weg zu `runInventoryScript`

Stand: Branch `fix/lane-b53b`, neu von `origin/main` = `4b3b4c06` (05.12.2026).
Frage: Erreicht die Taste `i` `runInventoryScript`, und mit welchem Wert von
`VAR(VAR_INVENTORY_SCRIPT)`? Spielstand 4 (Raum 9, Brett bleibt zu) gegen
Spielstand 99 (Raum 14, Brett offen).

## Ergebnis in einem Satz

Der Tastendruck `i` erreicht die Engine (zweimal `processKeyboard`,
`ascii=105`, danach `_mouseAndKeyboardStat=105`), aber er erreicht
`runInventoryScript` **nicht**: in beiden Laeufen gibt es **0** Aufrufe mit
`i=1`; die einzigen `runInventoryScript`-Aufrufe sind `i=0` mit `var=0`
(Start/Laden). `VAR(VAR_INVENTORY_SCRIPT)` ist nach dem Laden in **beiden**
Spielstaenden `0`, auch in Spielstand 99, wo das Brett messbar offen ist
(148 mal `inv=1`, 4 mal `inv-board`). Die `0` ist damit nicht die Ursache des
geschlossenen Bretts; sie ist kein Unterscheidungsmerkmal zwischen Slot 4 und
Slot 99.

## Messaufbau

- Build aus `4b3b4c06` plus env-gated Logzeilen, gebaut ueber
  `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-b/scummvm/fork/build-x11`.
- Logpunkte, nur aktiv bei `HD_TRACE_INVKEY`:
  - `engines/scumm/script.cpp:940-942` in `runInventoryScript` **vor** dem `if`:
    `INVKEY call i=%d var=%d room=%d`.
  - `engines/scumm/input.cpp:603-605` in `ScummEngine_v8::processKeyboard`:
    `INVKEY key ascii=%d keycode=%d userPut=%d mks=%d room=%d`.
  - `engines/scumm/input.cpp:635-637` nach dem V7-Fallback:
    `INVKEY keypost ascii=%d mks=%d userPut=%d room=%d`.
- Ein Aufrufort `runInventoryScript(1)` im v8-Tasten-/Klickpfad existiert im
  Quelltext nicht. `grep -rn runInventoryScript engines/scumm/` nennt als
  Aufrufer nur `script_v0/v2/v4/v5/v6.cpp`, `object.cpp`, `camera.cpp`,
  `saveload.cpp`, `debugger.cpp`, `he/script_v70he.cpp` und den Harness
  (`scumm.cpp:3589`, Befehl `inv`). Deshalb wurde der Tastenpfad an der
  Engine-Eingabe (`processKeyboard`) gemessen; das ist die Stelle, an der der
  Druck ankommt, bevor die Spielskripte ihn ueber `_mouseAndKeyboardStat`
  auswerten.
- Skript: `reports/konform/issue53/run_click53b.sh <slot> <room>` (Kopie der
  Vorlage `run_click.sh`; Original unveraendert). Es verschiebt alte Dumps/Logs
  nach `archive_*`, statt sie zu loeschen.
- Start: `HD_LOAD_SLOT=<slot> HD_CAPTURE_ROOM=<room>`, `HD_STATE_LOG=1`,
  `HD_TRACE_INVKEY=1`, `HD_DUMP_SEQ=1`, `HD_CAPTURE_INV=1`, `HD_CAPTURE_FRAME=1`,
  `HD_CAPTURE_STEP=5`, Binary `scummvm/fork/build-x11/scummvm`, INI
  `/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini`,
  `--path=game comi`.
- FIFO-Folge: `dump`, `keyh i`, `key i`, `dump`, `rclick 320 240`, `dump`.

Nachrechnen (im jeweiligen Laufverzeichnis):

```
for k in FRAMESTATE 'inv=1' 'RENDER obj=114' 'CULL obj=114' inv-board \
         'INVKEY call' 'INVKEY key ' 'INVKEY keypost'; do
  printf '%-16s %s\n' "$k" "$(grep -c "$k" hd_state.log)"; done
grep -aE 'INVKEY|inv-board' hd_state.log
```

## Rohzahlen

| Groesse | Slot 4 / Raum 9 | Slot 99 / Raum 14 |
|---|---:|---:|
| FRAMESTATE-Zeilen | 257 | 237 |
| `inv=1` | **0** | **148** |
| `RENDER obj=114` | 0 | 0 |
| `CULL obj=114` | 0 | 0 |
| `inv-board` | **0** | **4** |
| `INVKEY call` | **1** | **2** |
| `INVKEY key` | 2 | 2 |
| `INVKEY keypost` | 2 | 2 |
| h-/r-Bilder | 48 / 48 | 30 / 30 |

Rohzeilen `INVKEY`/`inv-board` (vollstaendig):

```
# run_53b_slot4
F=0 INVKEY call i=0 var=0 room=87
F=85 INVKEY key ascii=105 keycode=105 userPut=120 mks=0 room=9
F=85 INVKEY keypost ascii=105 mks=105 userPut=120 room=9
F=105 INVKEY key ascii=105 keycode=105 userPut=120 mks=0 room=9
F=105 INVKEY keypost ascii=105 mks=105 userPut=120 room=9

# run_53b_slot99
F=0 INVKEY call i=0 var=0 room=87
F=90 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
F=108 INVKEY key ascii=105 keycode=105 userPut=0 mks=0 room=14
F=108 INVKEY keypost ascii=105 mks=105 userPut=0 room=14
F=120 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
F=121 INVKEY call i=0 var=0 room=14
F=124 INVKEY key ascii=105 keycode=105 userPut=1 mks=0 room=14
F=124 INVKEY keypost ascii=105 mks=105 userPut=1 room=14
F=150 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
F=210 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
```

## Auswertung

1. **Taste kommt an:** In beiden Laeufen erzeugt `keyh i`/`key i` je eine
   `INVKEY key`-Zeile mit `ascii=105`; `INVKEY keypost` zeigt direkt danach
   `mks=105`. Der Druck erreicht also die Engine und wird auf
   `_mouseAndKeyboardStat` abgebildet.
2. **Taste erreicht `runInventoryScript` nicht:** Nach den Tastenereignissen
   folgt keine `INVKEY call`-Zeile, weder mit `i=1` noch sonst. Die einzigen
   Aufrufe sind `i=0` bei `room=87` (Start, F=0) und – nur in Slot 99 – `i=0`
   bei `room=14` (F=121, Laden/Raumwechsel). Beide mit `var=0`.
3. **`var=0` ist nicht die Ursache:** Slot 99 hat denselben `var=0`-Wert und
   trotzdem 148 Bilder `inv=1` sowie 4 mal `inv-board` mit
   `drawn=4137910`. Das offene Brett entsteht also ohne einen wirksamen
   `runInventoryScript`-Aufruf. Umgekehrt bleibt in Slot 4 das Brett zu,
   obwohl die Taste ankommt – aber eben auf einem Pfad, der
   `runInventoryScript` gar nicht benutzt.
4. **Kein Ladepfad-Beweis fuer eine Regression:** Nach dem Laden steht
   `var=0` in beiden Saves; die Variable unterscheidet offen/zu nicht. Der
   einzige beobachtete Ladepfad-Aufruf (`room=14`, `i=0`, `var=0`) ist ein
   folgenloser No-op und kann das bereits offene Brett nicht erklaeren.

## Urteil

Der Tastaturpfad erreicht die Engine, aber **nicht** `runInventoryScript`;
`VAR(VAR_INVENTORY_SCRIPT)` ist in Slot 4 **und** Slot 99 nach dem Laden `0`.
Die `0` ist damit **nicht** die Ursache des nicht geoeffneten Bretts und es
gibt in dieser Messung **keinen Beleg** fuer einen falsch gesetzten Wert aus
`saveload.cpp`/`scumm.cpp`. Die Brett-Erkennung bzw. das Oeffnen laeuft im
v8-Tastenpfad an `runInventoryScript` vorbei (Engine-Eingabe ->
`_mouseAndKeyboardStat`/Spielskript); der Harness-Befehl `inv` ist der einzige
Pfad, der `runInventoryScript` direkt nutzt, und dieser ist bei `var=0`
erwartungsgemaess wirkungslos.

## Dateien

```
Befund      reports/konform/BEFUND_53b.md
Skript      reports/konform/issue53/run_click53b.sh
Logs        reports/konform/issue53/run_53b_slot4/{hd_state.log,run.log}
            reports/konform/issue53/run_53b_slot99/{hd_state.log,run.log}
Dumps       reports/konform/issue53/run_53b_slot4/dumps/ (48 Paare)
            reports/konform/issue53/run_53b_slot99/dumps/ (30 Paare)
Archiv      reports/konform/issue53/run_53b_slot4/archive_20261205_211641/
            reports/konform/issue53/run_53b_slot99/archive_20261205_211714/
```
