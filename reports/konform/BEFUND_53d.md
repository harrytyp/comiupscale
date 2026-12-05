# BEFUND 53d – Frisches Spiel: oeffnet die Taste `i` oder der Klick das Inventar?

Stand: Branch `fix/lane-b53d` auf `origin/main` = `b999accf` (05.12.2026).
Frage: Im **frischen Spiel** (kein `HD_LOAD_SLOT`, kein `--boot-param`), nach
abgelaufener Cutscene – oeffnet sich das Inventarbrett ueber die Taste `i`,
ueber den Klick `320 470` oder ueber keinen von beiden, und welcher
Input-Pfad wird dabei genommen?

## Ergebnis in einem Satz

(ausstehend – Messung laeuft)

## Messaufbau

- Build: `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-b/scummvm/fork/build-x11` (kein neues Build-Verzeichnis).
- Kein neues Logging, keine Engine-Aenderung; benutzt die auf `b999accf`
  vorhandenen env-gated `hdPrintf`-Zeilen (`HD_TRACE_INVKEY=1`).
- Lauf: `reports/konform/issue53/run_53d.sh`, Dumps nach
  `reports/konform/issue53/run_53d_fresh/`.
- Start ohne Spielstand und ohne `--boot-param`. Aus dem Titel-/Schwierigkeitsbild
  (Raum 87) wird das frische Spiel mit einem Linksklick auf virtuell `(450,225)`
  gestartet; das ist der Spielstart, nicht die Messung.
- Danach wird gewartet, bis die Cutscene vorbei ist: Stillstand der
  `INVKEY exec entry`-Zeilen (SMUSH-Video), danach wieder wachsende
  `INVKEY exec entry`-Zeilen mit `userPut>0`.
- Messkette im FIFO: `dump`, `keyh i`, `key i`, `dump`, `click 320 470`,
  `dump`, `inv`, `dump`. Der Klick wird nur wiederholt, falls das Brett laut Log
  noch zu ist.

Nachrechnen (im Laufverzeichnis `run_53d_fresh`):

```
for k in 'INVKEY exec entry' 'INVKEY exec skip' 'path=key' 'path=mouseScene' \
         'area=2' 'area=3' 'area=4' 'INVKEY call' 'inv=1' 'inv-board'; do
  printf '%-20s %s\n' "$k" "$(grep -ac "$k" hd_state.log)"; done
grep -aE 'INVKEY (input|key |keypost)|inv-board|INVKEY call' hd_state.log
grep -aE 'JEV HARNESS: (KEY|KEYH|LEFT_CLICK|INVENTORY)' run.log
```

## Rohzahlen

(ausstehend)

## Auswertung

(ausstehend)

## Urteil

(ausstehend)

## Dateien

```
Befund      reports/konform/BEFUND_53d.md
Skript      reports/konform/issue53/run_53d.sh
Logs        reports/konform/issue53/run_53d_fresh/{hd_state.log,run.log}
Dumps       reports/konform/issue53/run_53d_fresh/dumps/
```
