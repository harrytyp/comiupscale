# BEFUND 53c – Was passiert nach `_mouseAndKeyboardStat=105` im v8-Tastenpfad?

Stand: Branch `fix/lane-c53c` auf `origin/main` = `935675a5` (05.12.2026).
Frage: Erreicht die Taste `i` (ASCII 105) den Input-Script-Aufruf in
`verbs.cpp`, und welches Script/Arguments laufen dort – Slot 4 (Raum 9, Brett
zu) gegen Slot 99 (Raum 14, Brett offen)?

## Messaufbau

- Build: `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-c/scummvm/fork/build-x11`
- Nur env-gated `hdPrintf`-Zeilen in `engines/scumm/verbs.cpp`, aktiv bei
  `HD_TRACE_INVKEY=1`; kein Engine-Verhalten geaendert.
- Logpunkte:
  - `ScummEngine::checkExecVerbs` Eintritt: `INVKEY exec entry mks=.. userPut=.. room=.. ver=..`
  - frueher Ausstieg `_userPut<=0 || _mouseAndKeyboardStat==0`:
    `INVKEY exec skip reason=userPutOrMks ...`
  - Tastenpfad vor dem Aufruf:
    `INVKEY input area=4 val=105 mode=1 script=<VAR_VERB_SCRIPT> room=.. path=key`
  - Mauspfad: `INVKEY input ... path=mouseVerb|mouseScene`, Zone/Over, sowie
    `INVKEY exec skip reason=noZone ...`.
  - v2-Inventarklick (Zeile ~750): `INVKEY input area=3 ... path=v2keyInventory|v2clickInventory`.
- Lauf: `reports/konform/issue53/run_53c.sh <slot> <room>`, FIFO-Folge
  `dump`, `keyh i`, `key i`, `dump`, `click 320 470`, `dump`.
  `--boot-param` wird nicht verwendet.

## Rohzahlen

_Wird nach der Messung ergaenzt._

## Urteil

_Wird nach der Messung ergaenzt._

## Dateien

```
Befund      reports/konform/BEFUND_53c.md
Skript      reports/konform/issue53/run_53c.sh
Logs        reports/konform/issue53/run_53c_slot4/{hd_state.log,run.log}
            reports/konform/issue53/run_53c_slot99/{hd_state.log,run.log}
```
