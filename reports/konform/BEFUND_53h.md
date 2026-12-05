# BEFUND 53h – Warum oeffnet Script 32 das Brett in Raum 9 nicht?

Stand: Branch `fix/lane-b53h` auf `origin/main` = `2196b6ca` (05.12.2026).
Kein Fix in diesem Lauf; nur env-gated Logging.

## Frage

An welcher Stelle im abgearbeiteten Script bricht Raum 9 ab, waehrend Raum 14
das Inventar oeffnet – und ist das Verhalten Spieldaten (Original) oder
Fork-Code?

## Ergebnis in einem Satz

**Script 32 laeuft in beiden Raeumen identisch bis zum `startScript` bei
Bytecode-Offset 1169; die erste Divergenz liegt im davon gestarteten globalen
Script 46 bei Offset 20 (`o6_ifNot` nach `getInventoryCount(VAR_EGO=1) > 0`):**
Raum 14 hat 4 Inventarobjekte (`JEV INV: count=4`), Raum 9 keine
(`JEV INV: count=0`), deshalb springt Raum 9 auf Offset 148 und startet Script
52, Raum 14 dagegen auf Offset 25 und startet Script 50 (Brett). Das ist
Spieldaten-/Spielstand-Verhalten (leeres Inventar im Slot 4), kein Fork-Code.

## Messaufbau

- Engine nur um env-gated `hdPrintf`-Zeilen erweitert (`HD_TRACE_INVOPEN=1`),
  keine Logik geaendert:
  - `script.cpp` – Eintritt `runScript` (Scriptnummer, global/lokal,
    `_numGlobalScripts`, Raum, Frame).
  - `script.cpp` – `executeOpcode` fuer Script 32/38/45/46/50/52 (Offset,
    Opcode, Raum, Frame).
  - `script_v8.cpp` – `readVar`/`writeVar` fuer diese Scripts (Var, Wert,
    alt/neu) sowie immer fuer `VAR_INVENTORY_SCRIPT` (Index 57).
  - `script_v6.cpp` – `o6_startScript` loggt gestartetes Script, Flags und
    Argumente.
- Build:
  ```bash
  bash /opt/data/projects/comi-hd/autopilot/build-lane.sh \
    /opt/data/worktrees/comi-b/scummvm/fork/build-x11
  ```
- Skript: `reports/konform/issue53/run_53h.sh <slot> <room>` (Kopie von
  `run_53g.sh`; zusaetzlich `HD_TRACE_INVOPEN=1`, `vars 0 200` vor/nach den
  Tasten, und pro Lauf `keyh i` + zweimal `key i`). Warten auf
  `INVKEY exec entry ... userPut=[1-9]` wie in 53g.
- Laeufe:
  ```bash
  bash reports/konform/issue53/run_53h.sh 99 14   # Kontrolle Raum 14
  bash reports/konform/issue53/run_53h.sh 4 9     # Fall Raum 9
  ```
  Erste Taste: Raum 14 `F=197`, Raum 9 `F=135` (aus
  `grep 'INVKEY key ascii=105' hd_state.log`).

## Rohzeilen (aus `hd_state.log`)

Tastenzustand und Inventarinhalt (Frühzustand):

```
# Raum 14 (Slot 99)
run_53h_slot99/hd_state.log:414  F=14 JEV INV: count=4 objs=100,283,336,343
# Raum 9 (Slot 4)
run_53h_slot4/hd_state.log:436   F=14 JEV INV: count=0 objs=
```

`inv`-Wechsel (FRAMESTATE, nur Wechsel):

```
# Raum 14
t=3127  inv=0
t=12901 inv=1   # beim Laden offen
t=27403 inv=0   # nach Taste 1 (F=197)
t=31430 inv=1   # nach Taste 2
# Raum 9
t=3360  inv=0   # danach kein Wechsel
```

Script-Kette nach der ersten Taste (identisch bis `startScript`):

```
# Raum 14, F=197
INVOPEN runScript n=32 global=1 numGlobal=2000 room=14 frame=197
INVOPEN startScript script=38 flags=0 arg0=105 arg1=0 curslot=10 room=14 frame=197
INVOPEN runScript n=38 ...
INVOPEN startScript script=45 flags=1 arg0=0 arg1=0 curslot=26 room=14 frame=197
INVOPEN runScript n=45 ...
INVOPEN runScript n=46 ...
INVOPEN startScript script=50 flags=1 arg0=0 arg1=0 curslot=28 room=14 frame=197
INVOPEN runScript n=50 ...

# Raum 9, F=135
INVOPEN runScript n=32 global=1 numGlobal=2000 room=9 frame=135
INVOPEN startScript script=38 flags=0 arg0=105 arg1=0 curslot=1 room=9 frame=135
INVOPEN runScript n=38 ...
INVOPEN startScript script=45 flags=1 arg0=0 arg1=0 curslot=7 room=9 frame=135
INVOPEN runScript n=45 ...
INVOPEN runScript n=46 ...
INVOPEN OP slot=20 off=163 op=7a o6_startScriptQuick room=9 frame=135
INVOPEN runScript n=52 ...
```

Die Script-32-Spur selbst ist in beiden Raeumen gleich: nach `startScript` bei
Offset 1169 laeuft sie bis Offset 1170 (`o6_jump`) und 1182
(`o6_stopObjectCode`) identisch; der Unterschied entsteht erst im gestarteten
Script 46.

### Erste divergierende Zeile

```
# Raum 14
run_53h_slot99/hd_state.log:2322  F=197 INVOPEN OP slot=28 off=20 op=65 o6_ifNot room=14 frame=197
run_53h_slot99/hd_state.log:2323  F=197 INVOPEN OP slot=28 off=25 op=86 o6_stopSentence room=14 frame=197

# Raum 9
run_53h_slot4/hd_state.log:1757    F=135 INVOPEN OP slot=20 off=20 op=65 o6_ifNot room=9 frame=135
run_53h_slot4/hd_state.log:1758    F=135 INVOPEN OP slot=20 off=148 op=01 o6_pushWord room=9 frame=135
```

Der `o6_ifNot`-Sprung (Handler
`scummvm/fork/engines/scumm/script_v6.cpp:1025`) folgt auf
`o6_getInventoryCount` (`scummvm/fork/engines/scumm/script_v6.cpp:1908`,
Implementierung `scummvm/fork/engines/scumm/object.cpp:91`). Die Bedingung ist
`getInventoryCount(VAR_EGO=1) > 0`:

```
F=197 INVOPEN READ var=126 val=1                    # Raum 14
F=197 INVOPEN OP ... op=e0 o6_getInventoryCount
F=197 INVOPEN OP ... op=0a o6_gt
F=197 INVOPEN OP ... op=65 o6_ifNot                 # -> Offset 25
F=197 INVOPEN WRITE var=312 old=1 new=3 script=46  # Raum 14: Inventar oeffnen
...
F=135 INVOPEN READ var=126 val=1                    # Raum 9
F=135 INVOPEN OP ... op=e0 o6_getInventoryCount
F=135 INVOPEN OP ... op=0a o6_gt
F=135 INVOPEN OP ... op=65 o6_ifNot                 # -> Offset 148
F=135 INVOPEN OP ... op=163 op=7a o6_startScriptQuick
F=135 INVOPEN runScript n=52                        # Raum 9: kein Brett
```

## Auswertung

1. **Script 32 ist nicht die Abbruchstelle.** Der Input-Dispatcher startet in
   beiden Raeumen Script 38 mit `arg0=105`; die Script-32-Opcode-Spur ist bis
   Offset 1182 gleich. Der Unterschied liegt im aufgerufenen globalen Script 46.
2. **Die Verzweigung ist datengetrieben:** Script 46 prueft
   `getInventoryCount(1) > 0`. Raum 14 (Slot 99) hat die vier Objekte
   100,283,336,343 im Inventar (`count=4`) und nimmt den Zweig, der ueber
   Script 50 das Brett oeffnet. Raum 9 (Slot 4) hat `count=0`, nimmt den
   anderen Zweig (Offset 148) und startet Script 52, worauf `inv=0` bleibt.
3. **Kein Fork-Eingriff:** Die Engine-Differenz ist reines Read/Write-Logging
   (`HD_TRACE_INVOPEN`); die Entscheidung faellt in den unveraenderten
   COMI-Global-Scripts 46/50/52.

## Urteil

Das Verhalten ist **Spieldaten (Original)**: Script 46 oeffnet bei leerem
Inventar in Raum 9 gar nicht erst das Brett (Sprung auf Offset 148 / Script 52),
waehrend Raum 14 mit vier Inventarobjekten ueber Script 50 oeffnet; der Fork
liefert dafuer nur die Logs und aendert keine Logik.

## Naechstes

- Gegenprobe mit einem Spielstand, der **in Raum 9 Inventarobjekte** hat (oder
  ein Objekt per `setvar`/Harness ins Inventar legen): dann muss dieselbe Taste
  in Raum 9 ebenfalls oeffnen. Das wuerde „leeres Inventar“ als alleinige
  Ursache endgueltig bestaetigen.
- Optional Original-Interpreter/Remaster mit demselben Slot 4 vergleichen:
  wenn dort die Taste `i` bei leerem Inventar ebenfalls nichts tut, ist #53 in
  Raum 9 kein Fehler und kann geschlossen werden.

## Dateien

```
Befund    reports/konform/BEFUND_53h.md
Skript    reports/konform/issue53/run_53h.sh
Run-Logs  reports/konform/issue53/run_53h_slot99.stdout
          reports/konform/issue53/run_53h_slot4.stdout
Rohlogs   reports/konform/issue53/run_53h_slot99/hd_state.log
          reports/konform/issue53/run_53h_slot4/hd_state.log
Engine    scummvm/fork/engines/scumm/script.cpp
          scummvm/fork/engines/scumm/script_v6.cpp
          scummvm/fork/engines/scumm/script_v8.cpp
```
