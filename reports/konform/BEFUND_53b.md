# BEFUND 53b – Tastendruck `i` auf dem Weg zu `runInventoryScript`

Stand: Branch `fix/lane-b53b`, neu von `origin/main` = `4b3b4c06` (05.12.2026).
Ziel: belegen, ob die Taste `i` `runInventoryScript` erreicht und mit welchem
Wert von `VAR(VAR_INVENTORY_SCRIPT)` – Spielstand 4 (Raum 9, Brett bleibt zu)
gegen Spielstand 99 (Raum 14, Brett offen).

**Status: Zwischenstand** (Messung laeuft; Zahlen werden nach dem Lauf ergaenzt).

## Ergebnis in einem Satz

_(wird nach der Messung ergaenzt)_

## Messaufbau

- Build: `scummvm/fork/build-x11/scummvm` ueber
  `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh ...` (nach der
  env-gated Logzeile).
- Logpunkte (nur bei gesetztem `HD_TRACE_INVKEY`):
  - `runInventoryScript` (`engines/scumm/script.cpp`): `INVKEY call i=%d var=%d room=%d`
    vor dem `if`.
  - Tastenpfad (`engines/scumm/input.cpp`, `processKeyboard`): gedrueckte Taste,
    `_userPut`, `_mouseAndKeyboardStat`.
- Skripte: `reports/konform/issue53/run_click53b.sh` (Kopie der Vorlage,
  Original unveraendert), Ausgabe in
  `reports/konform/issue53/run_53b_slot4/` bzw. `run_53b_slot99/`.
- FIFO-Folge: `dump`, `keyh i`, `key i`, `dump`, `rclick 320 240`, `dump`.

## Rohzahlen

_(werden nach dem Lauf ergaenzt)_

## Urteil

_(wird nach der Messung ergaenzt)_
