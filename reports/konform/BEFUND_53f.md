# BEFUND 53f – Taste `i` in Raum 14 bei `userPut>0`

Stand: Branch `fix/lane-b53f` auf `origin/main` = `ea36f557` (05.12.2026).
Frage: Oeffnet die Taste `i` (ASCII 105) das Inventarbrett in Raum 14
(Spielstand 99), wenn die Lade-Cutscene durch ist (`userPut>0`)? Gegenprobe:
dieselbe Kette in Raum 9 (Spielstand 4).

## Ergebnis in einem Satz

**Ja** – in Raum 14 toggelt die Taste `i` bei `userPut=120` das Brett: der erste
Druck schliesst das beim Laden offene Brett (`inv=1` bei `t=29248` auf 0), der
zweite Druck oeffnet es wieder (`inv=0` bei `t=30307` auf 1, `inv-board
drawn=4137910` bei `F=270`); in Raum 9 bleibt das Brett trotz identischem Pfad
`runInputScript(area=4, val=105, script=32)` bei `userPut=120` zu (`inv=1` und
`inv-board` je 0). Der Unterschied ist damit raum-/script-32-seitig, nicht
`userPut` und nicht `runInventoryScript` (`VAR_INVENTORY_SCRIPT=0`).

## Messaufbau

- Build: `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11` (kein neues
  Build-Verzeichnis; Binary war aktuell, Build ohne Neukompilierung).
- Skript: `reports/konform/issue53/run_53f.sh <slot> <room> [close]`.
  Gegenueber der 53e-Kopie wurde nur `HD_CAPTURE_ROOM="$ROOM"` ergaenzt
  (ohne diese Variable schaltet `room.cpp:371` die Bildaufnahme nicht scharf;
  der erste Lauf schrieb deshalb 0 `h*.ppm`). Keine Engine-Zeile geaendert.
- Ablauf: Spielstand laden, per `INVKEY exec entry ... userPut=[1-9]` warten bis
  die Lade-Cutscene durch ist, `dump`, `keyh i`, `key i`, `dump`.
  Beim `close`-Lauf zusaetzlich vorher `inv close` + `rclick 320 240`.
- Laeufe:
  - `bash reports/konform/issue53/run_53f.sh 99 14 close`
    → `reports/konform/issue53/run_53f_slot99/`
  - `bash reports/konform/issue53/run_53f.sh 4 9`
    → `reports/konform/issue53/run_53f_slot4/`
- Nachrechnen (im jeweiligen Laufverzeichnis):

```
for k in 'INVKEY key ascii=105' 'INVKEY keypost' 'path=key' 'area=4' \
         'area=3' 'INVKEY call' 'inv=1' 'inv-board' 'FRAMESTATE'; do
  printf '%-24s %s\n' "$k" "$(grep -ac "$k" hd_state.log)"; done
ls dumps/h*.ppm | wc -l
grep -a 'step2.6c inv-board' hd_state.log
grep -aE 'INVKEY (key ascii|keypost|input area=4|call)' hd_state.log
grep -a 'FRAMESTATE' hd_state.log | sed -E 's/.*FRAMESTATE (t=[0-9]+).*(inv=[01]).*/\1 \2/' | awk '$2!=p{print; p=$2}'
```

## Rohzahlen

| Groesse | Slot 99 / Raum 14 (`close`) | Slot 4 / Raum 9 |
|---|---:|---:|
| `INVKEY key ascii=105` | 2 | 2 |
| `INVKEY keypost` | 2 | 2 |
| `path=key` / `area=4` | **2 / 2** | **2 / 2** |
| `area=3` (`kInventoryClickArea`) | 0 | 0 |
| `INVKEY call` | 3 (alle `i=0 var=0`) | 1 (`i=0 var=0`) |
| `inv=1` (FRAMESTATE-Zeilen) | **197** | **0** |
| `inv-board` | **6** (F=90,120,150,180,210,270) | **0** |
| `inv-board drawn=` | 6 × `4137910` | – |
| `FRAMESTATE` | 295 | 195 |
| `userPut` bei der Taste | **120** | **120** |
| `dumps/h*.ppm` (`r*.ppm`) | **41** (41) | **36** (36) |

Vollstaendige relevante Rohzeilen aus `hd_state.log`:

```
# run_53f_slot99 (Raum 14, close-Variante)
F=0   INVKEY call i=0 var=0 room=87
F=90  step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
F=120 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
F=125 INVKEY call i=0 var=0 room=14
F=150 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
F=178 INVKEY call i=0 var=0 room=14
F=178 JEV HARNESS: INVENTORY 0 invScript=0 room=14
F=180 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
F=198 INVKEY input area=2 val=0 mode=2 script=32 room=14 path=mouseScene zone=0 x=320 y=240
F=210 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
F=235 INVKEY key ascii=105 keycode=105 userPut=120 mks=0 room=14
F=235 INVKEY keypost ascii=105 mks=105 userPut=120 room=14
F=235 INVKEY input area=4 val=105 mode=1 script=32 room=14 path=key
F=245 INVKEY key ascii=105 keycode=105 userPut=120 mks=0 room=14
F=245 INVKEY keypost ascii=105 mks=105 userPut=120 room=14
F=245 INVKEY input area=4 val=105 mode=1 script=32 room=14 path=key
F=270 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
```

`inv`-Zustand (aus `FRAMESTATE`, nur Wechsel):

```
t=3163  inv=0
t=12595 inv=1   # beim Laden/Cutscene offen (Baseline inv1=70)
t=29248 inv=0   # nach Taste 1 (F=235)
t=30307 inv=1   # nach Taste 2 (F=245)
```

```
# run_53f_slot4 (Raum 9)
F=0   INVKEY call i=0 var=0 room=87
F=120 INVKEY key ascii=105 keycode=105 userPut=120 mks=0 room=9
F=120 INVKEY keypost ascii=105 mks=105 userPut=120 room=9
F=120 INVKEY input area=4 val=105 mode=1 script=32 room=9 path=key
F=129 INVKEY key ascii=105 keycode=105 userPut=120 mks=0 room=9
F=129 INVKEY keypost ascii=105 mks=105 userPut=120 room=9
F=129 INVKEY input area=4 val=105 mode=1 script=32 room=9 path=key
```

`inv`-Zustand Raum 9: nur `t=3033 inv=0`, danach kein Wechsel.

Kontrolle aus `run.log`:

```
# Slot 99 close
WARNING: JEV HARNESS: RIGHT_CLICK 320 240!
WARNING: JEV HARNESS: KEYH queued 105!
WARNING: JEV HARNESS: KEY queued 105 ascii=105!
# Slot 4
WARNING: JEV HARNESS: KEYH queued 105!
WARNING: JEV HARNESS: KEY queued 105 ascii=105!
```

Archiv des ersten (nicht-`close`) 99er Laufs:
`reports/konform/issue53/run_53f_slot99/archive_20261205_221620/`.
Dort kam die Taste bei `userPut=1` an (F=178/F=186, ebenfalls `path=key`
`area=4 script=32`); das Brett war beim Laden offen (`inv=1`) und ging erst
nach der zweiten Taste auf 0. Erst der spaetere `close`-Lauf mit `userPut=120`
zeigt den sauberen Toggle (zu → auf).

## Auswertung

1. **Raum 14, `userPut>0`: Taste `i` oeffnet das Brett.** Beide Tastendruecke
   gehen als `runInputScript(kKeyClickArea=4, 105, 1)` mit `VAR_VERB_SCRIPT=32`
   raus (`script.cpp:1523`, `verbScript = VAR(VAR_VERB_SCRIPT)` in
   `script.cpp:1527`). Der erste Druck schliesst das beim Laden offene Brett
   (`inv=1`→0 bei `t=29248`), der zweite oeffnet es (`inv=0`→1 bei `t=30307`,
   `inv-board drawn=4137910` bei `F=270`). Es gibt also keinen blockierenden
   `var`-Wert und keine Engine-Stelle hinter `script.cpp:1523`, die das
   Oeffnen verhindert.
2. **Raum 9 bleibt zu, trotz gleichem Pfad.** Zwei `path=key`/`area=4`/
   `script=32`-Aufrufe bei `userPut=120`, aber `inv=1` und `inv-board` sind 0.
   Die Ursache liegt damit in Script 32 bzw. dessen raumabhaengigem Zustand,
   nicht in `userPut` und nicht in der Engine-Dispatch.
3. **`runInventoryScript` ist unbeteiligt.** `VAR_INVENTORY_SCRIPT` (Var-Index
   57, `vars.cpp:548-550`) ist 0; `runInventoryScript` (`script.cpp:939-948`)
   laeuft leer (`INVKEY call i=0 var=0`). Deshalb wirkt `inv close` aus dem
   Harness nicht (`F=178 JEV HARNESS: INVENTORY 0 invScript=0`); der
   anschliessende `rclick 320 240` oeffnete das Brett als normaler
   `area=2`-Klick (`F=198`), weshalb `PRE_KEY inv1` nicht 0 war.

## Urteil

Taste `i` oeffnet in Raum 14 bei `userPut>0` (gemessen bei `userPut=120`) das
Brett **ja** – sichtbar als Toggle `inv=1`→0→1 und `inv-board drawn=4137910`
nach der zweiten Taste; in Raum 9 verhindert derselbe `runInputScript(area=4,
val=105, script=32)` (`script.cpp:1523`, Wert von `VAR_VERB_SCRIPT` = 32) das
Oeffnen, waehrend `runInventoryScript` mit `VAR_INVENTORY_SCRIPT=0` gar nicht
beteiligt ist.

## Dateien

```
Befund      reports/konform/BEFUND_53f.md
Skript      reports/konform/issue53/run_53f.sh
Logs        reports/konform/issue53/run_53f_slot99/{hd_state.log,run.log,dumps/}
            reports/konform/issue53/run_53f_slot4/{hd_state.log,run.log,dumps/}
Archiv      reports/konform/issue53/run_53f_slot99/archive_20261205_221620/
```
