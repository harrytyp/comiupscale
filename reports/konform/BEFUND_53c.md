# BEFUND 53c – Was passiert nach `_mouseAndKeyboardStat=105` im v8-Tastenpfad?

Stand: Branch `fix/lane-c53c` auf `origin/main` = `935675a5` (05.12.2026).
Frage: Erreicht die Taste `i` (ASCII 105) den Input-Script-Aufruf in
`verbs.cpp`, und welches Script/Argument laeuft dort – Slot 4 (Raum 9, Brett
zu) gegen Slot 99 (Raum 14, Brett offen)?

## Ergebnis in einem Satz

Im geschlossenen Fall (Slot 4 / Raum 9) erreicht `_mouseAndKeyboardStat=105`
den Input-Script-Aufruf: zweimal `runInputScript(kKeyClickArea=4, 105, 1)` mit
`VAR_VERB_SCRIPT=32`. Im offenen Fall (Slot 99 / Raum 14) erreicht dieselbe
Taste den Aufruf **nicht**, weil zu diesem Zeitpunkt `_userPut=0` ist und
`ScummEngine::checkExecVerbs` in `verbs.cpp:598` (`if (_userPut <= 0 ||
_mouseAndKeyboardStat == 0) return;`) vorher aussteigt – die Lade-Cutscene
laeuft noch. Der Klick auf die untere Leiste (`click 320 470`) erreicht in
beiden Staenden `runInputScript(kSceneClickArea=2, 0, 1)` mit Script 32, nie
`kInventoryClickArea=3`.

## Messaufbau

- Build: `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-c/scummvm/fork/build-x11` (kein neues Build-Verzeichnis).
- Nur env-gated `hdPrintf`-Zeilen in `engines/scumm/verbs.cpp`, aktiv bei
  `HD_TRACE_INVKEY=1`; kein Engine-Verhalten geaendert.
- Logpunkte (Zeilennummern im Branch):
  - `ScummEngine::checkExecVerbs` Eintritt (`verbs.cpp:595`):
    `INVKEY exec entry mks=.. userPut=.. room=.. ver=..`
  - frueher Ausstieg `_userPut<=0 || _mouseAndKeyboardStat==0`
    (`verbs.cpp:598`): `INVKEY exec skip reason=userPutOrMks ...`
  - Tastenpfad vor dem Aufruf (`verbs.cpp:678`, Aufruf `:681`):
    `INVKEY input area=4 val=105 mode=1 script=<VAR_VERB_SCRIPT> room=.. path=key`
  - Mauspfad (`verbs.cpp:709/718`): `INVKEY input ... path=mouseVerb|mouseScene`;
    Zone-null-Ausstieg: `INVKEY exec skip reason=noZone ...`.
  - v2-Inventarklick (`verbs.cpp:782/808`): `... area=3 ... path=v2keyInventory|v2clickInventory`.
- Lauf: `reports/konform/issue53/run_53c.sh <slot> <room>`, FIFO-Folge
  `dump`, `keyh i`, `key i`, `dump`, `click 320 470`, `dump`.
  `--boot-param` wird nicht verwendet. Dumps nach
  `reports/konform/issue53/run_53c_slot<slot>/`.

Nachrechnen (im jeweiligen Laufverzeichnis):

```
for k in FRAMESTATE 'inv=1' inv-board 'INVKEY call' 'INVKEY key ' \
         'INVKEY keypost' 'INVKEY exec entry' 'INVKEY exec skip' \
         'INVKEY input' 'path=key' 'area=3' 'area=4'; do
  printf '%-20s %s\n' "$k" "$(grep -ac "$k" hd_state.log)"; done
grep -aE 'INVKEY (input|key |keypost)|INVKEY exec entry mks=[^0]|INVKEY call' hd_state.log
grep -aE 'JEV HARNESS: (KEY|LEFT_CLICK)' run.log
```

## Rohzahlen

| Groesse | Slot 4 / Raum 9 (zu) | Slot 99 / Raum 14 (offen) |
|---|---:|---:|
| FRAMESTATE-Zeilen | 251 | 267 |
| `inv=1` | **0** | **179** |
| `inv-board` | **0** | **6** (F=90,120,150,180,210,240) |
| `INVKEY key` (ascii=105) | 2 | 2 |
| `INVKEY keypost` (mks=105) | 2 | 2 |
| `INVKEY exec entry` | 251 | 267 |
| `INVKEY exec skip` | 248 | 266 |
| `INVKEY input` (Aufruf vor `runInputScript`) | 3 | 1 |
| davon `path=key` / `area=4` | **2 / 2** | **0 / 0** |
| davon `path=mouseScene` / `area=2` | 1 / 1 | 1 / 1 |
| `area=3` (`kInventoryClickArea`) | **0** | **0** |
| `INVKEY call` (`runInventoryScript`) | 1 (nur `i=0 var=0`) | 2 (nur `i=0 var=0`) |
| h-Bilder | 47 | 36 |

Vollstaendige relevante Rohzeilen:

```
# run_53c_slot4 (Raum 9, Brett zu)
F=0   INVKEY call i=0 var=0 room=87
F=84  INVKEY key ascii=105 keycode=105 userPut=120 mks=0 room=9
F=84  INVKEY keypost ascii=105 mks=105 userPut=120 room=9
F=84  INVKEY exec entry mks=105 userPut=120 room=9 ver=8
F=84  INVKEY input area=4 val=105 mode=1 script=32 room=9 path=key
F=101 INVKEY key ascii=105 keycode=105 userPut=120 mks=0 room=9
F=101 INVKEY keypost ascii=105 mks=105 userPut=120 room=9
F=101 INVKEY exec entry mks=105 userPut=120 room=9 ver=8
F=101 INVKEY input area=4 val=105 mode=1 script=32 room=9 path=key
F=174 INVKEY exec entry mks=32768 userPut=120 room=9 ver=8
F=174 INVKEY input area=2 val=0 mode=1 script=32 room=9 path=mouseScene zone=0 x=320 y=470

# run_53c_slot99 (Raum 14, Brett offen)
F=0   INVKEY call i=0 var=0 room=87
F=90  step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
F=103 INVKEY key ascii=105 keycode=105 userPut=0 mks=0 room=14
F=103 INVKEY keypost ascii=105 mks=105 userPut=0 room=14
F=103 INVKEY exec entry mks=105 userPut=0 room=14 ver=8
F=103 INVKEY exec skip reason=userPutOrMks userPut=0 mks=105 room=14
F=117 INVKEY key ascii=105 keycode=105 userPut=0 mks=0 room=14
F=117 INVKEY keypost ascii=105 mks=105 userPut=0 room=14
F=117 INVKEY exec entry mks=105 userPut=0 room=14 ver=8
F=117 INVKEY exec skip reason=userPutOrMks userPut=0 mks=105 room=14
F=120 INVKEY call i=0 var=0 room=14
F=120 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
F=150 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
F=180 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
F=191 INVKEY exec entry mks=32768 userPut=120 room=14 ver=8
F=191 INVKEY input area=2 val=0 mode=1 script=32 room=14 path=mouseScene zone=0 x=320 y=470
F=210 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
F=240 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
```

Kontrolle aus `run.log` (beide Laeufe identisch im Harness):

```
WARNING: JEV HARNESS: KEYH queued 105!
WARNING: JEV HARNESS: KEY queued 105 ascii=105!
WARNING: JEV HARNESS: LEFT_CLICK 320 470!
```

Frames der Tasten/TKlick: Slot 4 `F=84/101` Tasten, `F=174` Klick;
Slot 99 `F=103/117` Tasten, `F=191` Klick. `F=120` zeigt im Slot-99-Lauf
`JEV INPUT: userPut=0 cutsceneDepth=1`; ab `F=121` ist `userPut=1`.

## Auswertung

1. **Slot 4 (Brett zu): 105 erreicht den Input-Script-Pfad.** `INVKEY keypost`
   setzt `mks=105`, `checkExecVerbs` sieht `mks=105 userPut=120` und ruft
   `runInputScript(kKeyClickArea=4, val=105, mode=1)` auf; `VAR_VERB_SCRIPT`
   ist dabei `32`. Das passiert zweimal (F=84, F=101). Der Tastenaufruf wird
   also nicht in der Engine davor abgefangen.
2. **Slot 99 (Brett offen): 105 erreicht den Input-Script-Pfad nicht.** Die
   Taste kommt an (`keypost` mit `mks=105`), aber `checkExecVerbs` sieht
   `userPut=0` und kehrt in `verbs.cpp:598` zurueck
   (`exec skip reason=userPutOrMks userPut=0 mks=105`). Es gibt in diesem Lauf
   keine Zeile `path=key` und keine Zeile `area=4`. Der Unterschied zum
   geschlossenen Fall ist damit allein `_userPut`, nicht Script/Zone.
3. **Klick auf die Leiste ist im v8 kein Inventar-Klick.** Beide Laeufe rufen
   beim `click 320 470` `runInputScript(kSceneClickArea=2, 0, 1)` mit Script 32
   auf (`zone=0`, `x=320 y=470`). `kInventoryClickArea=3` wird in keinem Lauf
   erreicht (`area=3` = 0). Der im Auftrag genannte v2-Inventaraufruf
   (`verbs.cpp:784/810`) ist im COMI-v8-Pfad nicht beteiligt.
4. **Kontrolle stimmt mit 53/53b ueberein.** Slot 99 hat 179 mal `inv=1` und
   6 mal `inv-board` (`drawn=4137910`); Slot 4 hat 0 mal `inv=1` und 0 mal
   `inv-board`. `runInventoryScript` wird weiterhin nur mit `i=0 var=0`
   aufgerufen, nie mit `i=1`.

## Urteil

Fuer die eigentliche Nichtoeffnung (Slot 4 / Raum 9) erreicht die Taste 105 den
Input-Script-Aufruf: `runInputScript(area=4, val=105, mode=1)` mit
`VAR_VERB_SCRIPT=32`. Die Ursache liegt damit **hinter** `checkExecVerbs` im
Script 32 bzw. dessen Behandlung von `kKeyClickArea=4` (nicht in der Engine
davor). Im offenen Kontrollfall Slot 99 wird dieselbe Taste dagegen in
`verbs.cpp:598` durch `_userPut=0` (Lade-Cutscene) abgefangen und erreicht kein
Script; dieser Unterschied ist nicht die Ursache des geschlossenen Bretts.

## Dateien

```
Befund      reports/konform/BEFUND_53c.md
Skript      reports/konform/issue53/run_53c.sh
Logs        reports/konform/issue53/run_53c_slot4/{hd_state.log,run.log}
            reports/konform/issue53/run_53c_slot99/{hd_state.log,run.log}
Dumps       reports/konform/issue53/run_53c_slot4/dumps/ (47 h-Bilder)
            reports/konform/issue53/run_53c_slot99/dumps/ (36 h-Bilder)
```
