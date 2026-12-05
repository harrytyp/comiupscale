# Befund #47d – Wer setzt nach der Rueckkehr die Huhn-Kostueme auf 11 Akteure?

Stand 2026-12-05, Lane `/opt/data/worktrees/comi-b`, Branch `fix/lane-b47c`
(HEAD vor diesem Lauf `88d4354b`, Instrumentierungs-Commit `91a5ac20`).
Savegame: `reports/konform/issue47/run_save47/saves/comi.s14`.
Reine Messung, kein Fix.

## Antwort in einem Satz

Die 11 Kostueme auf den Akteuren 18..28 werden von **Skript 88** gesetzt
(`o8_actorOps`, Subop `SO_COSTUME`, Engine-Dispatch `engines/scumm/script_v8.cpp:795`),
das beim **Wiedereintritt in Raum 14** laeuft. Das ist Skript-/Spieldaten-Code,
keine Fork-Aenderung an der Actor-Tabelle: `o8_actorOps` und `Actor::initActor`
sind im Fork semantisch identisch mit Upstream. Die 11 Kostueme liegen aber
**schon beim ersten Aufenthalt** im Engine-Zustand (aus dem Savegame geladen);
der sichtbare Unterschied 5 -> mehr ist eine Zeichen-/Culling-Frage, nicht die
Zahl der Kostuemzuweisungen.

## Messlauf

Aufruf (schlank, ein Prozess, **kein** `HD_DUMP_SEQ`, nur Logs):

```
LANE=/opt/data/worktrees/comi-b
BIN=$LANE/scummvm/fork/build-x11/scummvm
INI=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini
SAVE=$LANE/reports/konform/issue47/run_save47/saves/comi.s14
RUN=$LANE/reports/konform/issue47c/runD
# game/hd/saves wie run_capture.sh verlinken/kopieren, dann:
cd "$RUN"
DISPLAY=:99 JEV_CMD_FIFO="$RUN/jev_cmd.fifo" \
  HD_LOAD_SLOT=14 HD_TRACE_DRAW=1 HD_TRACE_ACTORS=1 \
  HD_CAPTURE_ROOM=14 HD_CAPTURE_INV=1 HD_EXIT_AFTER=360 \
  timeout -k 5 180 "$BIN" --config="$INI" --savepath="$RUN/saves" \
  --path=game --boot-param=9 comi > "$RUN/run.log" 2>&1 &
# FIFO: nach F=60 `room 9`, nach F=90 `room 14`
```

Ergebnis: `rc=0`, `state_lines=36988`, Verzeichnis 576K. Raumwechsel im Log:

```
grep -n "ROOM CHANGE" reports/konform/issue47c/runD/hd_state.log
# 194:F=0  entering room 9   (Savegame)
# 1691:F=14 entering room 14 (erster Aufenthalt)
# 6380:F=61 entering room 9
# 9387:F=92 entering room 14 (Rueckkehr)
```

Zusaetzlich zur bereits committeten `actor.cpp`-Spur wurde fuer diesen Lauf
**temporaer** in `engines/scumm/script_v8.cpp` (`o8_actorOps`) bei `SO_COSTUME`
und `SO_DEFAULT` die laufende Skriptnummer geloggt (nicht committet, nach der
Messung zurueckgenommen):

```diff
 	case SO_COSTUME:		// Set actor costume
-		a->setActorCostume(pop());
+		i = pop();
+		if (getenv("HD_TRACE_ACTORS")) { FILE *f=fopen("hd_state.log","a");
+			if (f) { fprintf(f, "SCRIPTSET i=%d subop=COSTUME new=%04d script=%d room=%d t=%u\n",
+				(int)a->_number, i, _currentScript != 0xFF ? (int)vm.slot[_currentScript].number : -1,
+				(int)_currentRoom, g_system->getMillis()); fclose(f); } }
+		a->setActorCostume(i);
 	case SO_DEFAULT:
+		/* analog: SCRIPTSET ... subop=DEFAULT ... */
 		a->initActor(0);
```

Rohauszug: `reports/konform/issue47c/trace_scr88.txt`.

## Beleg: Skript 88 setzt die Kostueme

```
grep "SCRIPTSET" reports/konform/issue47c/runD/hd_state.log | grep "script=88" | head
# SCRIPTSET i=18 subop=DEFAULT script=88 room=14 t=13804
# SCRIPTSET i=18 subop=COSTUME new=0069 script=88 room=14 t=13804
# ... i=19..28 ...
# SCRIPTSET i=29 subop=COSTUME new=0068 script=88 room=14 t=13806
# SCRIPTSET i=30 subop=COSTUME new=0067 script=88 room=14 t=13807
```

Zaehlung (jede Zahl mit Befehl):

```
grep "SCRIPTSET" reports/konform/issue47c/runD/hd_state.log | grep "script=88" | grep -c "subop=COSTUME"
# 13
grep "SCRIPTSET" ... | grep "script=88" | grep "subop=COSTUME" | grep -oE "i=[0-9]+" | sort -t= -k2 -n | uniq
# i=18 i=19 i=20 i=21 i=22 i=23 i=24 i=25 i=26 i=27 i=28 i=29 i=30
```

Davon liegen **11** Kostuemzuweisungen auf Akteuren mit `_room == 14`
(18..28), die zwei weiteren auf Akteur 29 (`room=10`) und 30 (`room=15`).
Die Actor-Spur (`actor.cpp`, echte `_room`):

```
grep "SETCOSTUME" reports/konform/issue47c/runD/hd_state.log | awk '$0~/t=1380[0-9]/'
# i=18..28 room=14 visible=1  (11 Zeilen, Kostueme 0067/0068/0069)
# i=29 room=10 visible=0 ; i=30 room=15 visible=0
```

Also: **Skript-ID = 88**, Engine-Zeile `engines/scumm/script_v8.cpp:795`
(`case SO_COSTUME: a->setActorCostume(...)`), ausgeloest durch den
Raum-14-Ladevorgang bei `F=92` (`t=13802..13807`).

## Vorher/Nachher-Zaehlung

```
# Huhn-SETCOSTUME in Raum 14 vor/nach der Rueckkehr (F<92 / F>=92)
awk '$1~/^F=/{split($1,a,"=");f=a[2]} /SETCOSTUME/&&/room=14/&&($0~/new=0067 /||$0~/new=0068 /||$0~/new=0069 /||$0~/new=0070 /){if(f<92)pre++;else post++} END{print "pre="pre+0,"post="post+0}' \
  reports/konform/issue47c/runD/hd_state.log
# pre=11 post=0
```

Die 11 Zuordnungen passieren **beim Wiedereintritt** (F=91/92), nicht davor.
Aber: der Engine-Zustand hat die 11 Huhn-Kostueme schon beim ersten
Aufenthalt, geladen aus dem Savegame (kein `SETCOSTUME` noetig):

```
# erster Aufenthalt, nur Lesen des Zustands
grep -E "^F=14 ACTORS" reports/konform/issue47c/runA/hd_state.log \
  | grep room=14 | grep visible=1 | grep -E "costume=0067|0068|0069|0070" \
  | grep -oE "number=[0-9]+" | sort -u | tr '\n' ' '
# number=18 ... number=28  (11 Akteure)
```

Damit ist die Ausgangsannahme "5 -> 11 Kostueme" praezisiert: **11 Kostueme
sind vorher und nachher im Engine-Zustand**; geaendert hat sich nur, wie viele
davon gezeichnet werden. Gleiche Zaehlung auf den `DRAW kostuem`-Zeilen:

```
for r in "14 61" "95 359"; do set -- $r
  awk -v a=$1 -v b=$2 '$1~/^F=/{split($1,x,"=");f=x[2]} f>=a&&f<=b&&/DRAW kostuem/&&($0~/costume=0067 /||$0~/costume=0068 /||$0~/costume=0069 /||$0~/costume=0070 /){for(i=1;i<=NF;i++)if($i~/^actor=/)print $i}' \
    reports/konform/issue47c/runD/hd_state.log | sort -u | tr '\n' ' '; echo
done
# F=14..61:  18 20 22 23 24                      (5 gezeichnet)
# F=95..359: 19 20 22 23 24 26 27 28 29 30        (10 gezeichnet)
```

Zusaetzlich werden Akteur 29 und 30 beim Wiedereintritt von `room=10/15` nach
`room=14` gebracht und sind dann `visible=1`:

```
grep -E "^F=(14|95) ACTORS i=(29|30) " reports/konform/issue47c/runD/hd_state.log
# F=14: i=29 room=10 visible=0 ; i=30 room=15 visible=0
# F=95: i=29 room=14 visible=1 ; i=30 room=14 visible=1
```

## Fork gegen Upstream

Im Lane-Repo gibt es **keinen** Upstream-Tag `2026*`:

```
git tag -l '*2026*'      # (leer; nur backup/... und fix10-2026-07-19)
git remote -v            # origin = harrytyp/comiupscale (Fork)
```

Als Gegenprobe diente ein unveraenderter Upstream-Checkout unter
`/opt/data/projects/scummvm`, HEAD `4dab1164` (2026-06-24, `grafted`, kein Tag):

```
diff -u /opt/data/projects/scummvm/engines/scumm/script_v8.cpp \
        scummvm/fork/engines/scumm/script_v8.cpp
# im Bereich o8_actorOps nur: a->setActorCostume(pop())  ->  a->setActorCostume(i) (Trace-Hoist)
diff -u /opt/data/projects/scummvm/engines/scumm/actor.cpp \
        scummvm/fork/engines/scumm/actor.cpp
# initActor: keine semantische Aenderung (nur INITACTOR-Trace)
# Aenderungen sonst: getClipZPlane(), _hdNumLimbs-Reset, HD-Draw-Diagnose
```

`Actor::initActor(0)` bleibt Upstream-identisch; `_room`, `_visible`,
`_costume` werden dort nicht anders behandelt. Die Kostuemzuweisung selbst ist
somit **Skript-/Spieldaten-Code, kein Fork-Code**.

## Was nicht belegt ist (offene Messung)

Warum das offizielle ScummVM 2026.4.0 die zusaetzlichen Huhn-Zeichnungen nicht
zeigt, ist mit dieser Messung **nicht** belegt. Da Skript 88 und
`o8_actorOps`/`initActor` identisch sind, muesste die Ursache in dem Zustand
liegen, den Skript 88 im Original vorfindet, oder im Zeichen-/Culling-Pfad
(gfx.cpp/costume.cpp). Noetige Messung: derselbe Savegame + dieselbe
`room 9`/`room 14`-Teleport-Sequenz mit einem **offiziellen** 2026.4.0-Binary,
instrumentiert mit derselben Actor-Spur (`i`, `_costume`, `_room`, `_visible`)
und demselben `SCRIPTSET`-Log. Erst der Vorher/Nachher-Vergleich dieser beiden
Actor-Tabellen zeigt, ob Skript 88 im Original dieselben 11/13 Akteure sieht
oder ob der Fork Actor-Zustand (z.B. `_room`/`_visible`) vorher verändert.
Bis dahin keine Vermutung als Befund.

Kein Fix: die Ursache der Zeichen-Differenz ist nicht eindeutig; die
Kostuemzuweisung ist erwartetes Skriptverhalten.
