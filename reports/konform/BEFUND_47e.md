# Befund #47e – Welche Bedingung zeichnet die 6 zusaetzlichen Huhn-Akteure?

Stand 2026-12-05, Lane `/opt/data/worktrees/comi-b`, Branch `fix/lane-b47e`
(von `origin/main` = `b109674d`). Savegame
`reports/konform/issue47/run_save47/saves/comi.s14`. Reine Messung, kein Fix.

## Antwort in einem Satz

Die 6 zusaetzlichen Huhn-Akteure werden **nicht** von einer Fork-eigenen
Zeichen-/Culling-Bedingung ausgewaehlt: Beide Fork-Zeichenpfade zeichnen
in den gemessenen Fenstern exakt dieselben Akteure wie der Upstream-8-Bit-Pfad,
naemlich die mit `isInCurrentRoom()` (bzw. `_layer >= 0`), `_visible`,
`_costume != 0` und tatsaechlich gemaltem Bereich (`_top != 0x7fffffff`);
die 6 waren beim ersten Aufenthalt genau `offscreen` (bzw. `not_in_room` /
`no_costume`) und werden nach der Rueckkehr gezeichnet, weil Skript 88 sie
dann in Raum 14 sichtbar/on-screen macht – die Differenz sitzt im **Zustand**,
nicht im Zeichenpfad.

## Logformat (eine Zeile je Akteur und Frame, nur `HD_TRACE_ACTORS=1`)

```
DRAW8  f=<F> i=<n> room=<_room> vis=<0/1> costume=<%04d> skip=<grund|->
DRAWHC f=<F> i=<n> room=<_room> vis=<0/1> costume=<%04d> skip=<grund|->
```

`skip` ist die tatsaechlich durchlaufene Bedingung: `not_in_room`, `invisible`,
`no_costume`, `offscreen`, `no_redraw`, `other` oder `-` (gezeichnet).
Instrumentiert: `DRAW8` in `ScummEngine::processActors` / `Actor::drawActorCostume`
(`engines/scumm/actor.cpp`), `DRAWHC` in der HD-Akteursschleife von
`ScummEngine::renderHDComposite` (`engines/scumm/gfx.cpp`, Sammelschleife und
Lade-/Anker-/Blit-Abbruch). Nur Akteure 18..30 und nur die Fenster F=14..40
und F=95..359 werden geschrieben.

## Messlauf

Wie `BEFUND_47d.md` (`runD`), aber ohne `HD_DUMP_SEQ`; ein Prozess, gleiche
FIFO-Sequenz (`room 9` nach F=60, `room 14` nach F=90). Aufruf:
`reports/konform/issue47e/run_capture.sh`.

```
run=47e rc=0 exit=360
state_lines=44271
state_bytes=3131855
```

Raumwechsel:

```
grep -a "ROOM CHANGE" reports/konform/issue47e/run/hd_state.log
# F=0  ROOM CHANGE: entering room 9
# F=14 ROOM CHANGE: entering room 14
# F=61 ROOM CHANGE: entering room 9
# F=91 ROOM CHANGE: entering room 14
```

## Erster Aufenthalt (F=14..40): beide Pfade identisch

```
grep -c '^DRAW8 '  .../hd_state.log   # 3796
grep -c '^DRAWHC ' .../hd_state.log   # 3796

# F=14 komplett (gekuerzt auf i, room, vis, costume, skip):
grep -E '^(DRAW8|DRAWHC) f=14 ' .../hd_state.log | sort -k2,2
# DRAW8  i=18 room=14 vis=1 costume=0069 skip=-
# DRAW8  i=19 room=14 vis=1 costume=0067 skip=offscreen
# DRAW8  i=20 room=14 vis=1 costume=0069 skip=-
# DRAW8  i=21 room=14 vis=1 costume=0068 skip=offscreen
# DRAW8  i=22 room=14 vis=1 costume=0068 skip=-
# DRAW8  i=23 room=14 vis=1 costume=0067 skip=-
# DRAW8  i=24 room=14 vis=1 costume=0070 skip=-
# DRAW8  i=25 room=14 vis=1 costume=0067 skip=offscreen
# DRAW8  i=26 room=14 vis=1 costume=0067 skip=offscreen
# DRAW8  i=27 room=14 vis=1 costume=0067 skip=offscreen
# DRAW8  i=28 room=14 vis=1 costume=0067 skip=offscreen
# DRAW8  i=29 room=10 vis=0 costume=0013 skip=not_in_room
# DRAW8  i=30 room=15 vis=0 costume=0000 skip=not_in_room
# DRAWHC i=18..28 wie oben (19,21,25,26,27,28 skip=offscreen)
# DRAWHC i=29 skip=invisible ; i=30 skip=no_costume
```

Gezeichnete Menge (Vereinigung ueber F=14..40), Befehl je Pfad:

```
grep '^DRAW8 ' .../hd_state.log | awk '{split($2,f,"=");if(f[2]>=14&&f[2]<=40){split($3,i,"=");if($7=="skip=-")print i[2]}}' | sort -n -u
# 18 20 22 23 24
grep '^DRAWHC ' .../hd_state.log | awk '{split($2,f,"=");if(f[2]>=14&&f[2]<=40){split($3,i,"=");if($7=="skip=-")print i[2]}}' | sort -n -u
# 18 20 22 23 24
```

## Nach der Rueckkehr (F=95..359): dieselben 6 neu, in beiden Pfaden

```
grep '^DRAW8 ' .../hd_state.log | awk '{split($2,f,"=");if(f[2]>=95&&f[2]<=359){split($3,i,"=");if($7=="skip=-")print i[2]}}' | sort -n -u
# 20 21 22 24 25 26 27 28 30
grep '^DRAWHC ' .../hd_state.log | awk '{split($2,f,"=");if(f[2]>=95&&f[2]<=359){split($3,i,"=");if($7=="skip=-")print i[2]}}' | sort -n -u
# 20 21 22 24 25 26 27 28 30

comm -13 <(erste Menge) <(Rueckkehr-Menge)   # je Pfad
# 21 25 26 27 28 30   (n=6, fuer DRAW8 und DRAWHC gleich)
```

Beim ersten Aufenthalt sind genau diese 6 noch `offscreen`
(19/21/25/26/27/28) bzw. `not_in_room`/`no_costume` (29/30); die konkrete
Auswahl der 6 schwankt zwischen Wiederholungen (Huhn-Bewegung), die Zahl +6
nicht: `runD` aus #47d hatte 5 -> 10 mit anderer Teilmenge, hier 5 -> 9,
jeweils 6 neu. Rohauszug: `reports/konform/issue47e/actor_trace.txt`,
`hd_trace.txt`, `state_windows.txt`.

## Warum `offscreen` beide Pfade gleich trifft

`prepareDrawActorCostume` setzt `bcr->_drawTop = 0x7fffffff`
(Fork `engines/scumm/actor.cpp:2669`, Upstream `engines/scumm/actor.cpp:2599`).
`drawActorCostume` uebernimmt das nach `_top`
(Fork `actor.cpp:2609`, Upstream `actor.cpp:2548`). Malt der Cel nichts
(Akteur links/rechts ausserhalb des 640er-Fensters), bleibt `_top` der
Sentinel. Der HD-Pfad cullt unabhaengig davon an `blitW/blitH <= 0` bzw.
Anker `(0,0)` (`gfx.cpp` Lade-/Anker-/Blit-Abbruch) und kommt im Messlauf
auf dieselbe Menge.

## Gegenprobe Upstream (`/opt/data/projects/scummvm`, HEAD `4dab1164`)

Diff der beiden 8-Bit-Funktionen (nur die #47e-Spuren sind neu):

```
diff -u <(git -C /opt/data/projects/scummvm show HEAD:engines/scumm/actor.cpp | sed -n '/^void ScummEngine::processActors() {/,/^void ScummEngine_v6::processActors/p') \
        <(sed -n '/^void ScummEngine::processActors() {/,/^void ScummEngine_v6::processActors/p' scummvm/fork/engines/scumm/actor.cpp)
# @@ -8,10 +8,15 @@
# -  if (_game.version == 8 && _actors[i]->_layer < 0)
# +  if (_game.version == 8 && _actors[i]->_layer < 0) { ...Trace... }
#     continue;
#     if (_actors[i]->isInCurrentRoom()) { _sortedActors[numactors++] = ...; }
# +  } else if (...Trace...) { ... }
# @@ -152,6 +157,8 @@  (nur no_costume-Trace)
```

Damit sind die Upstream-Verhinderungsbedingungen genau die Fork-Bedingungen:
`engines/scumm/actor.cpp:2324` (`_layer < 0`), `:2326` (`isInCurrentRoom()`),
`:2437` (`_costume`), `:2527` (`!_needRedraw`) und `:2599`
(`_drawTop = 0x7fffffff`). Im Fork liegen dieselben an
`actor.cpp:2362/2367/2480/2585/2669`.

`diff` fuer `drawActorCostume` zeigt ebenfalls nur die neuen HD-Diagnosen
(`HD_NO_ACTORS`, `HD_SPY`, #47e-Spur); die Zeichenbedingungen sind unveraendert.
Upstream hat **keinen** HD-Pfad:

```
git -C /opt/data/projects/scummvm grep -c renderHDComposite -- engines/scumm/gfx.cpp
# 0
```

Die einzige Fork-Abweichung im HD-Pfad ist, dass die Sammelschleife
`gfx.cpp:3705` `!a || a->_costume == 0 || !a->_visible` prueft und
`isInCurrentRoom()` / `_layer < 0` **nicht** – anders als der 8-Bit-Pfad
(`actor.cpp:2362/2367`) und anders als die beiden anderen HD-Akteursschleifen
`gfx.cpp:2779/4572` (`!ac->isInCurrentRoom()`). Diese Luecke ist real, aendert
hier aber nichts: nach der Rueckkehr sind alle 18..30 in Raum 14, und beim
ersten Aufenthalt sind die 6 ohnehin `offscreen`. Sie ist damit **nicht** die
Bedingung, die die 6 zusaetzlichen Huhn-Akteure zeichnet.

## Kein Fix

Kein Einzeiler verbessert die gemessene Zahl: Ein zusaetzliches
`isInCurrentRoom()` in `gfx.cpp:3705` laesst die 6 unveraendert (alle
`_room == 14` in den Fenstern). Der Befund lokalisiert die Ursache im Zustand
(Skript 88 / Raum-14-Wiedereintritt), nicht im Culling. Nichts geloescht,
keine Assets getauscht, Produktionspack unberuehrt.
