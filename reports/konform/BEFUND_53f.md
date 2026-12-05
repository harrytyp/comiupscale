# BEFUND 53f – Taste `i` in Raum 14 bei `userPut>0`

Stand: Branch `fix/lane-b53f` auf `origin/main` = `ea36f557` (05.12.2026).
Frage: Oeffnet die Taste `i` (ASCII 105) das Inventarbrett in Raum 14
(Spielstand 99), wenn die Lade-Cutscene durch ist (`userPut>0`)? Gegenprobe:
dieselbe Kette in Raum 9 (Spielstand 4).

## Geruest (Messung folgt)

- Build: `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11` (kein neues
  Build-Verzeichnis).
- Skript: `reports/konform/issue53/run_53f.sh <slot> <room> [close]`.
  Ablauf: Spielstand laden, per `INVKEY exec entry ... userPut=[1-9]` warten bis
  die Lade-Cutscene durch ist, `dump`, `keyh i`, `key i`, `dump`.
- Laeufe: `run_53f.sh 99 14` und (Gegenprobe) `run_53f.sh 4 9`.
- Gezaehlt wird aus `hd_state.log`: `INVKEY key ascii=105`, `INVKEY keypost`,
  `path=key`, `area=4`, `INVKEY call`, `inv=1`, `inv-board` (mit `drawn=`),
  `userPut` zum Zeitpunkt der Taste, `dumps/h*.ppm`.

## Ergebnis in einem Satz

_(wird nach der Messung ergaenzt)_

## Rohzahlen

_(wird nach der Messung ergaenzt)_

## Urteil

_(wird nach der Messung ergaenzt)_
