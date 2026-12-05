# BEFUND 53d – Frisches Spiel: oeffnet die Taste `i` oder der Klick das Inventar?

Stand: Branch `fix/lane-b53d` auf `origin/main` = `b999accf` (05.12.2026).
Frage: Im **frischen Spiel** (kein `HD_LOAD_SLOT`, kein `--boot-param`), nach
abgelaufener Cutscene – oeffnet sich das Inventarbrett ueber die Taste `i`,
ueber den Klick `320 470` oder ueber keinen von beiden, und welcher
Input-Pfad wird dabei genommen?

## Ergebnis in einem Satz

Im frischen Spiel oeffnet sich das Brett ueber **keinen** der gemessenen Wege:
die Taste `i` geht als `runInputScript(area=4, val=105, script=32)` raus
(`path=key`), der Klick `320 470` als `runInputScript(area=2, script=32)`
(`path=mouseScene`, nie `area=3`), und auch der direkte Harness-Aufruf `inv`
(`runInventoryScript(1)`) bleibt wirkungslos, weil `VAR_INVENTORY_SCRIPT=0`
ist. Im ganzen Lauf gibt es **0** mal `inv=1` und **0** mal `inv-board`.

## Messaufbau

- Build: `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-b/scummvm/fork/build-x11` (kein neues Build-Verzeichnis). Binary neu gebaut, weil `verbs.cpp` neuer als das alte Binary war.
- Kein neues Logging, keine Engine-Aenderung; benutzt die auf `b999accf`
  vorhandenen env-gated `hdPrintf`-Zeilen (`HD_TRACE_INVKEY=1`).
- Lauf: `reports/konform/issue53/run_53d.sh`, Dumps nach
  `reports/konform/issue53/run_53d_fresh/`.
- Start ohne Spielstand und ohne `--boot-param`. Aus dem Titel-/Schwierigkeitsbild
  (Raum 87) wird das frische Spiel mit einem Linksklick auf virtuell `(450,225)`
  gestartet; das ist der Spielstart, nicht die Messung. Dieser Klick erscheint
  zweimal als `area=2 ... room=87 path=mouseScene`.
- Danach wird die Cutscene abgewartet: die `INVKEY exec entry`-Zeilen stehen
  ab `F=440` (Raum 2) still (SMUSH-Video, ~100 s) und laufen ab `F=441`
  (Raum 4) wieder mit `userPut=120`. Insgesamt wurde 151 s gewartet.
  `HD_EXIT_AFTER=1000000` (praktisch aus) und `timeout 420`, damit die lange
  Cutscene nicht abgeschnitten wird – wie im Auftrag vorgesehen, ohne am Code
  zu suchen. Nach der Cutscene fuehrt das Intro ueber Raum 4/1 nach Raum 9.
- Messkette im FIFO: `dump`, `keyh i`, `key i`, `dump`, `click 320 470`,
  `dump`, `inv`, `dump`. Der Klick kam im Log zweimal als `area=2` an
  (`F=612`, `F=613`), die geforderte Wiederholung ist damit abgedeckt.

Nachrechnen (im Laufverzeichnis `run_53d_fresh`):

```
for k in 'INVKEY exec entry' 'INVKEY exec skip' 'path=key' 'path=mouseScene' \
         'area=2' 'area=3' 'area=4' 'INVKEY call' 'inv=1' 'inv-board'; do
  printf '%-20s %s\n' "$k" "$(grep -ac "$k" hd_state.log)"; done
grep -aE 'INVKEY (input|key |keypost)|inv-board|INVKEY call' hd_state.log
grep -aE 'JEV HARNESS: (KEY|KEYH|LEFT_CLICK|INVENTORY)' run.log
```

## Rohzahlen

`hd_state.log` im Lauf `run_53d_fresh`:

| Groesse | Wert |
|---|---:|
| FRAMESTATE-Zeilen | 753 |
| `INVKEY exec entry` | 753 |
| `INVKEY exec skip` | 747 (alle `reason=userPutOrMks`) |
| `path=key` | **2** |
| `path=mouseScene` | **4** (2 Spielstart Raum 87, 2 Messklick Raum 9) |
| `area=2` / `area=3` / `area=4` | **4 / 0 / 2** |
| `INVKEY call` | **3** |
| `inv=1` | **0** |
| `inv-board` | **0** |
| `INVKEY key ascii=105` / `keypost ... mks=105` | 2 / 2 |
| userPut zum Zeitpunkt der Taste | **120** |
| h-Bilder (`dumps/`) | 0 (Brett nie offen) |

Vollstaendige relevante Rohzeilen aus `hd_state.log`:

```
F=0   INVKEY call i=0 var=0 room=87
F=53  INVKEY exec entry mks=32768 userPut=120 room=87 ver=8
F=53  INVKEY input area=2 val=0 mode=1 script=2005 room=87 path=mouseScene zone=0 x=450 y=225
F=54  INVKEY exec entry mks=32768 userPut=120 room=87 ver=8
F=54  INVKEY input area=2 val=0 mode=1 script=2005 room=87 path=mouseScene zone=0 x=450 y=225
F=95  INVKEY call i=100 var=0 room=87
F=541 INVKEY key ascii=105 keycode=105 userPut=120 mks=0 room=9
F=541 INVKEY keypost ascii=105 mks=105 userPut=120 room=9
F=541 INVKEY exec entry mks=105 userPut=120 room=9 ver=8
F=541 INVKEY input area=4 val=105 mode=1 script=32 room=9 path=key
F=546 INVKEY key ascii=105 keycode=105 userPut=120 mks=0 room=9
F=546 INVKEY keypost ascii=105 mks=105 userPut=120 room=9
F=546 INVKEY exec entry mks=105 userPut=120 room=9 ver=8
F=546 INVKEY input area=4 val=105 mode=1 script=32 room=9 path=key
F=612 INVKEY exec entry mks=32768 userPut=120 room=9 ver=8
F=612 INVKEY input area=2 val=0 mode=1 script=32 room=9 path=mouseScene zone=0 x=320 y=470
F=613 INVKEY exec entry mks=32768 userPut=120 room=9 ver=8
F=613 INVKEY input area=2 val=0 mode=1 script=32 room=9 path=mouseScene zone=0 x=320 y=470
F=681 INVKEY call i=1 var=0 room=9
```

Kontrolle aus `run.log` (Harness hat alle Eingaben angenommen):

```
WARNING: JEV HARNESS: KEYH queued 105!
WARNING: JEV HARNESS: KEY queued 105 ascii=105!
WARNING: JEV HARNESS: LEFT_CLICK 320 470!
```

Der Raumverlauf nach dem Start (aus `INVKEY exec entry`):
`room=87` (Titel, `userPut=1`) → `room=2` (nach Startklick, `userPut=120`)
→ Stillstand (Cutscene) → `room=4` → `room=1` → **`room=9`** (Messung).
Zum Zeitpunkt von Taste und Klick ist `userPut=120`, also nicht die
`userPut=0`-Sperre aus dem Slot-99-Lauf.

## Auswertung

1. **Taste `i` erreicht den Input-Script-Pfad, oeffnet das Brett aber nicht.**
   Zweimal (F=541, F=546) wird `runInputScript(kKeyClickArea=4, 105, 1)` mit
   `VAR_VERB_SCRIPT=32` aufgerufen (`path=key`). `userPut` ist dabei 120. Danach
   bleibt `inv=1` im gesamten Lauf 0; es gibt keine `inv-board`-Zeile.
2. **Der Klick ist kein Inventar-Klick.** `click 320 470` wird zweimal als
   `runInputScript(kSceneClickArea=2, 0, 1)` mit Script 32 und
   `path=mouseScene zone=0 x=320 y=470` ausgeliefert. `kInventoryClickArea=3`
   (`area=3`) kommt **0** mal vor.
3. **Auch der direkte Inventar-Aufruf oeffnet nichts.** Der Harness-Befehl `inv`
   ruft `runInventoryScript(1)` auf (`F=681`), aber `VAR_INVENTORY_SCRIPT` ist
   `0` (`var=0`). Es folgt kein `inv=1` und kein `inv-board`.
4. **Kein HD-Brett sichtbar, weil gar kein Brett aufgeht.** `inv=1` und
   `inv-board` sind beide 0; deshalb gibt es auch kein Dump-Bild. Der
   HD-Kompositpfad wird in diesem Lauf nicht erreicht.
5. **Deckt sich mit dem Spielstand-Fall.** Raum 9 und `area=4/script=32` sind
   identisch zu BEFUND 53c (Slot 4), nur diesmal ohne Spielstand und mit
   `userPut=120` statt der Cutscene-Sperre.

## Urteil

Im frischen Spiel oeffnet sich das Inventarbrett **weder ueber die Taste `i`
noch ueber den Klick `320 470` noch ueber den direkten `inv`-Aufruf**. Die
Taste nimmt den Pfad `path=key` → `runInputScript(area=4, script=32)`, der Klick
den Pfad `path=mouseScene` → `runInputScript(area=2, script=32)`; `area=3`
(`kInventoryClickArea`) wird nie erreicht, und `inv=1`/`inv-board` bleiben 0.
Damit ist der gemeldete Fall im frischen Spiel auf `b999accf` reproduziert, und
die Ursache liegt hinter `checkExecVerbs` (Script 32 bzw. dessen Behandlung von
`area=4`), nicht in der Cutscene-Sperre `userPut=0` und nicht im HD-Komposit.

## Dateien

```
Befund      reports/konform/BEFUND_53d.md
Skript      reports/konform/issue53/run_53d.sh
Logs        reports/konform/issue53/run_53d_fresh/{hd_state.log,run.log}
Dumps       reports/konform/issue53/run_53d_fresh/dumps/ (leer, Brett nie offen)
```
