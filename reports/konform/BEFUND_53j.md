# BEFUND 53j – Oeffnet ein Maus-Klick das Inventarbrett wie die Taste `i`?

Stand: Branch `fix/lane-b53j` auf `origin/main` = `1ae35179` (06.12.2026).
Kein Fix, keine Engine-Aenderung. Nur Messlauf und dieser Befund.

## Frage

Oeffnet ein linker Maus-Klick auf demselben Spielstand wie in 53i
(Slot 99 / Raum 14) das Inventarbrett genauso wie die Taste `i`? Der
Tastenpfad ist in 53i belegt (`path=key area=4 val=105 mode=1 script=32`).
Der Mauspfad war bisher in keinem Lauf gemessen.

## Ergebnis in einem Satz

**(b) Der Klick erreicht denselben Input-Script-Aufruf (`script=32`), aber mit
einem anderen Tupel (`area=2 val=0 mode=1`) als die Taste (`area=4 val=105
mode=1`) und oeffnet das Brett deshalb nicht:** nach dem Schliessen per Taste
bleibt `INVBOARD obj114 ... invActive=0` nach allen 10 Klick- und 10
Hover-Kandidaten, `INVBOARD overlay` und `inv-board` kommen nach `F=159` nicht
mehr, und `FRAMESTATE inv=1` tritt nach dem Schliessen nie wieder auf.

## Code: welches Tupel entsteht wo?

- Tastenpfad (`verbs.cpp:676-681`): `runInputScript(kKeyClickArea=4,
  _mouseAndKeyboardStat=105, 1)`.
- Mauspfad Klick in die Hauptszene (`verbs.cpp:713-721`): `findVerbAtPos`
  liefert 0, `zone->number == kMainVirtScreen` (Log `zone=0`), daher
  `hdArea = kSceneClickArea = 2` und
  `runInputScript(kSceneClickArea=2, 0, code=1)` (links).
- Beide landen in `ScummEngine::runInputScript` (`script.cpp:1534`), das
  `runScript(VAR(VAR_VERB_SCRIPT)=32, args)` mit `args[0..2]` aufruft
  (`script.cpp:1538-1566`). Der Unterschied ist **nur** das Argument-Tupel;
  die Entscheidung „Brett oeffnen“ faellt danach in den Spielscripts 32/38
  (vgl. 53h: `path=key` -> `startScript 38 arg0=105`).
- Maus-Klick auf einen Verb-Slot (`path=mouseVerb`, `area=1`) und der
  v2-Inventarpfad (`area=3`) kamen in diesem Lauf **nicht** vor
  (`area=1` = 0, `area=3` = 0, `path=mouseVerb` = 0).
- Die geforderte `INVKEY`-Mauszeile existiert bereits auf `origin/main`
  (`verbs.cpp:707-710` fuer `path=mouseVerb`, `:716-719` fuer `path=mouseScene`);
  es war **kein** zusaetzliches Logging noetig.

## Messaufbau

- Build: keiner noetig, `origin/main`-Binary unter
  `scummvm/fork/build-x11/scummvm` wurde benutzt.
- Skript: `reports/konform/issue53/run_53j.sh 99 14` (Kopie von `run_53i.sh`).
  Ablauf: auf `INVKEY exec entry ... userPut>0` warten, Baseline-Dump, das
  beim Laden offene Brett per Taste `i` schliessen (bekannter Pfad aus 53i),
  dann 10 linke Klicks (`click x y`) und danach 10 Hover (`gmove x y`).
  Nach jedem Kandidaten wird die **letzte** `INVBOARD obj114`-Zeile
  ausgewertet (`invActive`), nicht die kumulierte Trefferzahl.
- Kandidaten: obere Bildkante `320,0`, `320,2`, `320,20`, `320,60`,
  `640,2`, `640,20`, `640,60`, `10,2`, `630,2` und Brettflaeche `450,225`.
  (`640` ist die rechte Kante des 640x480-Spielkoordinatensystems; die
  Bildmitte ist `320`. Beide Varianten sind gemessen.)
- Rohdaten: `reports/konform/issue53/run_53j_slot99/`
  (`hd_state.log`, `run.log`, `dumps/`, `dumps/frames.txt`).
- Repro copy-paste:

  ```bash
  cd /opt/data/worktrees/comi-b
  bash reports/konform/issue53/run_53j.sh 99 14
  ```

## Rohzahlen (mit `grep -ac` nachzaehlbar)

Im Laufverzeichnis `reports/konform/issue53/run_53j_slot99`:

```bash
for k in 'path=mouse' 'path=mouseScene' 'path=mouseVerb' 'area=1' 'area=2' \
         'area=3' 'area=4' 'INVKEY call' 'INVBOARD overlay' 'inv-board'; do
  printf '%-18s %s\n' "$k" "$(grep -ac "$k" hd_state.log)"; done
# invActive=1 nur im Lade-offenen Fenster (frame <= 159)?
grep -a 'INVBOARD obj114 .*invActive=1' hd_state.log | awk -F'frame=' '{if($2+0>170)print}' | wc -l
# letzte invActive=1-/overlay-Zeile
grep -a 'INVBOARD obj114 .*invActive=1' hd_state.log | tail -1
grep -a 'INVBOARD overlay' hd_state.log | tail -1
```

| Groesse | Wert |
|---|---:|
| `path=mouse` (Klick-Zeilen) | **11** |
| davon `path=mouseScene` / `area=2` | **11 / 11** |
| `path=mouseVerb` / `area=1` | **0 / 0** |
| `area=3` (`kInventoryClickArea`) | **0** |
| `area=4` (`path=key`, nur Schliessen) | 2 |
| `INVKEY call` (`runInventoryScript`) | 2 |
| `INVBOARD overlay` (gesamt) | 40, letzte Zeile `frame=159` |
| `inv-board` (`step2.6c`) | 2, beide vor `F=160` |
| `INVBOARD obj114 ... invActive=1` mit `frame>170` | **0** |
| h-Dumps / r-Dumps | 200 / 165 |

Brettzustand (`INVBOARD obj114`, jeweils letzte Zeile):

```
BASELINE    F=138 invActive=1 sw=640 sh=472 need=75520   # beim Laden offen
AFTER_KEY   F=187 invActive=0 sw=378 sh=472 need=44604   # per Taste geschlossen
```

`FRAMESTATE` `inv`-Wechsel (ganzer Lauf):

```
t=3276  inv=0
t=17424 inv=1   # beim Laden offen
t=23413 inv=0   # nach Taste i (Schliessen)
```

Danach **kein** `inv=1` mehr – auch nach keinem der Maustests.

## Klick-Kandidaten (Rohzeilen)

Alle 10 Klicks erzeugen dieselbe Form:

```
F=<frame> INVKEY input area=2 val=0 mode=1 script=32 room=14 path=mouseScene zone=0 x=<X> y=<Y>
```

| Kandidat | Frame(s) | Tupel | `invActive` danach |
|---|---|---|---:|
| `320,0` | 204 | `area=2 val=0 mode=1 script=32` | 0 |
| `320,2` | 225 | `area=2 val=0 mode=1 script=32` | 0 |
| `320,20` | 247 | `area=2 val=0 mode=1 script=32` | 0 |
| `320,60` | 270 | `area=2 val=0 mode=1 script=32` | 0 |
| `640,2` | 291, 292 | `area=2 val=0 mode=1 script=32` | 0 |
| `640,20` | 312 | `area=2 val=0 mode=1 script=32` | 0 |
| `640,60` | 333 | `area=2 val=0 mode=1 script=32` | 0 |
| `450,225` | 357 | `area=2 val=0 mode=1 script=32` | 0 |
| `10,2` | 381 | `area=2 val=0 mode=1 script=32` | 0 |
| `630,2` | 406 | `area=2 val=0 mode=1 script=32` | 0 |

Auch die 10 Hover-Kandidaten (`gmove`, ohne Klick) aendern nichts:
`lastactive=0` nach jedem, kein `INVKEY input` (Hover erzeugt kein
Input-Script), kein `INVBOARD overlay` nach `F=159`.

## Pixelvergleich (Gegenprobe, kein Brett erschienen)

Dumps ueber `dumps/frames.txt` zugeordnet (HD-Komposit `h*.ppm`, 1280x960):

| Paar | geaenderte Pixel | Anteil |
|---|---:|---:|
| `h00024` (`F=137`, Brett offen) vs `h00056` (`F=201`, zu) | 1.034.228 / 1.228.800 | **84,17 %** |
| `h00057` (`F=203`, vor 1. Klick) vs `h00058` (`F=205`, nach 1. Klick `F=204`) | **23.589 / 1.228.800** | **1,92 %** |

Der Brettzustand selbst unterscheidet 84 % der Bildflaeche; der Klick aendert
nur 1,92 % (Cursor/Animation), also keine Brettflaeche. Nachrechnen:

```bash
cd reports/konform/issue53/run_53j_slot99
python3 - <<'PY'
import numpy as np
from PIL import Image
def load(p): return np.asarray(Image.open(p).convert("RGB")).astype(int)
def d(a,b):
    x=load(a); y=load(b); z=np.any(x!=y,axis=2)
    print(a,b,int(z.sum()),z.size)
d("dumps/h00024.ppm","dumps/h00056.ppm")
d("dumps/h00057.ppm","dumps/h00058.ppm")
PY
```

## Urteil

**(b) Der Klick erreicht das Script, oeffnet aber nicht.** Der Mausweg endet
in `verbs.cpp:713-721` als `runInputScript(kSceneClickArea=2, 0, 1)`, der
Tastenweg in `verbs.cpp:676-681` als `runInputScript(kKeyClickArea=4, 105, 1)`;
ab `script.cpp:1538-1566` laeuft in beiden Faellen `VAR_VERB_SCRIPT=32`, aber
mit verschiedenen Argumenten. Die Spielscripts 32/38 oeffnen das Brett nur fuer
das Tasten-Tupel (`area=4 val=105`), nicht fuer den Szene-Klick
(`area=2 val=0`). Das ist damit **kein Rendering-/HD-Problem**, sondern der
Maus-Klick auf den getesteten Stellen erzeugt gar nicht den Inventar-Trigger
der Taste.

## Offene Frage

Welche Maus-Geste in COMI (falls ueberhaupt) denselben Trigger erzeugt –
z. B. ein bestimmter Inventar-Button/Verb-Slot (`path=mouseVerb`, `area=1`)
oder ein Press/Hold auf einem UI-Hotspot. Die hier getesteten Kandidaten
(obere Kante, Brettflaeche, Ecken, Hover) erzeugen nur `path=mouseScene`.
Nicht gemessen: Klick auf ein Inventarobjekt bei bereits offenem Brett.

## Hinweis zum Laufende

Nach Abschluss der Messung (alle relevanten Zeilen geschrieben) beendete sich
der Prozess beim Teardown mit `corrupted double-linked list` / SIGABRT
(`rc=134`, `timeout: the monitored command dumped core`). Die Messdaten
`hd_state.log` und die Dumps liegen vollstaendig vor; der Absturz trat nach den
letzten `gmove`-Zeilen auf. Ein frueherer Lauf (Vorfassung des Skripts) endete
ebenso mit `rc=139`; das ist nicht auf die Klick-Messung zurueckgefuehrt.
