# BEFUND Issue #53aa: Die Bedingung in Skript 46 (Raum 9 vs. Raum 14)

Lane `comi-c`, Branch `fix/lane-c53aa`, Basis `origin/main` = `8ddebd58`.
Nur Lesen/Auswerten der vorhandenen 53x-Dumps plus ein kontrollierter
Zusatzlauf; kein Fix, keine Verhaltensaenderung.

## Kurzfassung

Skript 46 beginnt mit dem Guard

```
if (getInventoryCount(VAR_EGO) > 1) { ... var 312 = 3 ... 50/57/47 ... }
```

Die gelesene Scumm-Variable ist **`VAR_EGO` = var 126**, und ihr Wert ist in
beiden Laeufen **1** (Raum 9 und Raum 14). Der Unterschied liegt nicht im Wert
dieser Variable, sondern im Ergebnis von `getInventoryCount(1)`:

| | Raum 9, Slot 4 | Raum 14, Slot 99 |
|---|---|---|
| `READ var=126` (`VAR_EGO`) | **1** | **1** |
| `getInventoryCount(1)` | **0** | **4** |
| Beleg (`JEV INVTICK`) | `count=0 objs=` (F=120, F=150) | `count=4 objs=100,283,336,343` (F=270) |
| `> 1` | falsch | wahr |
| `o6_ifNot` bei off=20 | springt nach off=148 | faellt durch nach off=25 |
| Folge | `startScriptQuick 52`, dann off=164 `stopObjectCode` | off=59/64 `WRITE var=312 old=1 new=3`; `startScript 50` -> 57 -> `jumpToScript 47` |

`userPut` (120 in Raum 9, 1 in Raum 14) wird von Skript 46 **nicht** gelesen und
ist damit nicht die Bedingung.

## 1. Codepfad, der var 126 liest

Trace (vorhandener Dump, `HD_TRACE_INVOPEN=1`):

```
F=126 INVOPEN READ var=126 val=1 room=9 frame=126
F=278 INVOPEN READ var=126 val=1 room=14 frame=278
```

Der Opcode davor ist `o6_pushWordVar` bei Skript-46-Offset 8, danach
`o6_getInventoryCount` (off=13), `o6_pushWord` (off=14), `o6_gt` (off=19) und
`o6_ifNot` (off=20). Die Zeilen stehen in
`reports/konform/issue53/aa/script46_room9.txt` und
`reports/konform/issue53/aa/script46_room14.txt`.

Implementierung:

- `ScummEngine_v8::readVar()` liest var 126:
  `scummvm/fork/engines/scumm/script_v8.cpp:269`
  (INVOPEN-READ-Ausgabe ebd. ab Zeile 274).
- `o6_getInventoryCount()`:
  `scummvm/fork/engines/scumm/script_v6.cpp:1908`
  (`push(getInventoryCount(pop()))`).
- `ScummEngine::getInventoryCount(int owner)`:
  `scummvm/fork/engines/scumm/object.cpp:91`
  (zaehlt `_inventory[i]` mit `getOwner(obj) == owner`).
- Opcode-Trace/Interpreterschleife:
  `scummvm/fork/engines/scumm/script.cpp:543` und `:573`.

`VAR_EGO` ist in COMI/V8 die Variable 126
(`scummvm/fork/engines/scumm/vars.cpp:579`).

## 2. Was in Raum 9 anders ist (Messung aus den vorhandenen Dumps)

Im vorgegebenen Raum-9-Lauf (Slot 4, Savegame-Name `jev-checkpoint`) ist das
Inventar **leer**:

```
F=120 F=120 JEV INVTICK: count=0 objs=
F=150 F=150 JEV INVTICK: count=0 objs=
```

Belege: `reports/konform/issue53/aa/inventory_room9.txt`.

Damit ist `getInventoryCount(1) > 1` falsch; Skript 46 springt bei off=20 nach
off=148, startet Skript 52 und stoppt bei off=164. Genau deshalb kommt in diesem
Lauf kein `WRITE var=312 ... new=3` (0 Treffer,
`reports/konform/issue53/aa/var312_write_room9.txt` ist leer).

Im Raum-14-Lauf (Slot 99) ist das Inventar nicht leer (4 Objekte), der Guard ist
wahr, und Skript 46 schreibt bei off=64 `var 312 = 3` (Beleg:
`reports/konform/issue53/aa/var312_write_room14.txt`). Danach startet es 50,
57 und springt nach 47.

## 3. Kontrolllauf: Raum 9 mit nicht-leerem Inventar

Weil der Auftrag sagt, das Inventar in Raum 9 sei nicht leer, wurde zusaetzlich
ein kontrollierter Lauf gemacht (bestehende Binaries, kein Rebuild):
Slot 99 laden (Raum 14, 4 Objekte), per FIFO `room 9` wechseln, dann
`keyh i` + `key i`. Skript: `reports/konform/issue53/aa/run_room9_with_items.sh`,
Belege in `reports/konform/issue53/aa/run_room9_with_items/`.

Ergebnis:

```
F=780 JEV INVTICK: count=4 objs=100,283,336,343   # vor der I-Taste, room=9
F=804 INVOPEN READ var=126 val=1 room=9 frame=804
F=804 INVOPEN WRITE var=312 old=1 new=3 script=46 room=9 frame=804
F=804 INVOPEN startScript script=50 ... room=9 frame=804
```

In Raum 9 schreibt Skript 46 also `var 312 = 3` und startet 50/57/47, sobald
`getInventoryCount(VAR_EGO) > 1` gilt. Skript 46 hat keine Raum-Sperre und liest
`userPut` nicht.

Grenze dieses Kontrolllaufs: Er belegt den Skriptpfad bis `var312=3/50/57/47`,
nicht die Sichtbarkeit des Bretts nach der kuenstlichen Raum-Rueckkehr (die
`INVBOARD`-Pixel blieben in diesem Kunstzustand unter `need`). Das ist nicht
Gegenstand dieser Frage und ersetzt keinen natuerlichen Spielstand in Raum 9
mit Inventar.

## Urteil

Die Bedingung in Skript 46 ist `getInventoryCount(VAR_EGO) > 1`; gelesene
Variable ist `VAR_EGO` = var 126 mit Wert **1 in beiden Raeumen**. Der
unterscheidende Messwert ist der Inventarzaehler: **0 in Raum 9 (Slot 4)**,
**4 in Raum 14 (Slot 99)**. Der `userPut`-Unterschied ist nicht die Ursache.

Wichtig fuer den offenen Punkt: Die im Auftrag genannte Annahme „Inventar in
Raum 9 nicht leer“ trifft fuer den vorgegebenen Slot-4-Lauf nicht zu (dort
`count=0`, `objs=`). Der Zusatzlauf mit `count=4` zeigt, dass Skript 46 in
Raum 9 dann sehr wohl `var 312 = 3` schreibt. Ob der Melder in Raum 9
tatsaechlich `>= 2` Inventarobjekte hat, laesst sich mit den vorhandenen Dumps
nicht belegen; ein natuerlicher Raum-9-Spielstand mit Inventar fehlt.

## Reproduktion

```
cd /opt/data/worktrees/comi-c
bash reports/konform/issue53/aa/extract_53aa.sh
bash reports/konform/issue53/aa/run_room9_with_items.sh   # optionaler Kontrolllauf
```

Hinweis: Die Quell-Logs `reports/konform/issue53/x/dumps_slot04/hd_state.log`
und `.../dumps_slot99/hd_state.log` sind lokal vorhanden, aber durch
`.gitignore` (`hd_state.log`) nicht versioniert. Deshalb liegen die
ausgewerteten Zeilen fest unter `reports/konform/issue53/aa/`.
