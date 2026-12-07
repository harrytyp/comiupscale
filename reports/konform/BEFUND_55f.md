# Befund 55f – Den Verb-Coin wirklich ausloesen (Ausloesekette belegt)

Stand: 2026-12-07. Lane `comi-b`, Branch `fix/lane-b55f`, Basis `origin/main` `89610bd0`.
Fortsetzung von `reports/konform/BEFUND_55e.md` und den Laeufen 55b/55c/55d.

## Issue

GitHub #55: Der Verb-Coin erscheint hinter dem Inventar statt davor und ist dadurch nicht
bedienbar; reproduzierbar in Raum 9, laut Melder in allen Raeumen.

## Frage

Welche Bedingung erzeugt den V8-Verb-Coin (Actor mit `_layer < 0`), und welche Eingabe bzw.
welcher Spielzustand ist noetig, damit er tatsaechlich gezeichnet wird?

## Methode

Code-Lesen der Engine (`actor.cpp`, `gfx.cpp`, `script_v8.cpp`, `verbs.cpp`, `script.cpp`)
plus Auswertung der Spielskripte. Die Skripte wurden mit `dump_scripts=true` aus
`COMI.LA1` als `script-NN.dmp` extrahiert (Rohdaten in `reports/konform/issue55f/`).
Zusaetzlich ein Engine-Lauf in Raum 9 mit `JEV_CMD_FIFO`, `traceops`, HD-Framedumps
(`HD_DUMP_SEQ=1 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1`) und linkem Tasten-Halten bei
**geschlossenem** Inventar. Kein Spielcode geaendert.

## Befund

### 1. Der Coin-Actor ist Actor 50, erzeugt von Skript 65

Skript 65 ist das Coin-Skript. Es laeuft in Raum 9 in jedem Frame (VM-Slot 4; Zuordnung
durch Vergleich der im Trace ausgegebenen Opcode-Offsets mit `script-65.dmp`). Der
Coin-Zweig steht in `script-65.dmp`:

- `script-65.dmp` Offset `179`: `push 50` – Actor-Nummer **50**.
- Offset `184`: `o8_actorOps` mit Subop `0x7A` = `SO_ACTOR_INIT` (`script_v8.cpp:815-825`);
  der vorher gepushte Wert 50 wird `_curActor`.
- Offset `193`: `SO_COSTUME` (`0x64`) mit Wert 1 (`script_v8.cpp:830-831`), im Raum 58
  stattdessen Kostuem 45 (Offset `135-150`).
- Offset `202`: `SO_ALWAYS_ZCLIP` (`0x75`), Offset `209`: `SO_SCALE` (`0x73`) mit 255.
- Offset `216`: `SO_ACTOR_DEPTH` (`0x7F`) mit `-100` (`script_v8.cpp:928-929`).
- Offset `252`: `putActorAtXY(50, VAR(318), VAR(319), VAR(31))` (`script_v8.cpp` Opcode
  `0xA1`; `Actor::putActor` `actor.cpp:1768`).
- Offset `265`: `SO_ACTOR_DEPTH` mit `-1` – das ist der endgueltige negative Layer.
- Offset `282`: `SO_ACTOR_FACE` (`0x81`) mit 180; Offset `301`: `animateActor`.

Damit ist die Kette bis zur Engine-Stelle, die `_layer` negativ setzt:
`Skript 65 -> o8_actorOps(SO_ACTOR_DEPTH) -> script_v8.cpp:928-929 -> a->_layer = pop()`.
Gezeichnet wird Actor 50 von `processUpperActors()` (`actor.cpp:2556-2563`), aufgerufen
nach der Inventartruhe und vor den Blast-Texten (`gfx.cpp:662` bzw. `gfx.cpp:670`).

### 2. Bedingung: Bit-Variable 8 muss 1 sein

Skript 65 prueft vor dem Coin-Zweig:

- `script-65.dmp` Offset `109`: `push bitvar 8` (`0x80000008`).
- Offset `114`: `ifNot` springt bei `bitvar8 == 0` nach Offset `312` und ueberspringt damit
  die Actor-Erzeugung.
- Nur wenn `bitvar8 != 0` ist, laeuft der Code ab Offset `119` weiter und erreicht
  `putActorAtXY`/`SO_ACTOR_DEPTH`.

`bitvar8` wird von den Skripten **42** und **43** gesetzt:
`script-42.dmp` Offset `57` bzw. `script-43.dmp` Offset `38`: `writeVar(0x80000008, 1)`.
Skript 42/43 pruefen dabei `VAR_LEFTBTN_HOLD` (V8 Var 18, `vars.cpp:519-520`) und
`bitvar11`: bei gehaltener linker Taste (oder `bitvar11 != 0`) wird `bitvar8 = 1`.
Skript **45** loescht es wieder (`script-45.dmp` Offset `5-13`: `writeVar(0x80000008, 0)`).

Skript 42/43 werden von Skript 34 gestartet:

- `script-34.dmp` Offset `424-439`: `startScriptQuick(42, VAR(204), VAR(205))`.
- `script-34.dmp` Offset `1152-1172`: `startScriptQuick(43, local2, local3)`.

Skript 34 wird seinerseits bei **linker** Taste von Skript 32 (`VAR_VERB_SCRIPT`,
`vars.cpp:548`; Laufzeitwert 32) gestartet:
`script-32.dmp` Offset `1013-1028`: `startScript(34, flags=0)`.
Skript 32 kommt aus `checkExecVerbs()` (`verbs.cpp:721`) ueber
`runInputScript(kSceneClickArea, 0, code)` (`script.cpp:1534`) und
`runScript(verbScript, ...)` (`script.cpp:1566`).

Entscheidend ist der Modus: Der Coin-Zweig in Skript 34 liegt im Block
`VAR(312) == 1` (`script-34.dmp` Offset `18-30`: `push VAR(312); push 1; eq; ifNot -> 489`).
`VAR(312)` wird auf **3** gesetzt, wenn das Inventar geoeffnet wird
(`script-46.dmp` Offset `59-64`: `writeVar(312, 3)`), und auf 1 zurueck, wenn Skript 45
ohne Inventar laeuft (`script-45.dmp` Offset `44-50`).

Kurz: Der Coin erscheint bei **linker Taste im Normalmodus (Inventar geschlossen,
`VAR(312) == 1`)**.

### 3. Warum der 55d-Harness ihn nicht erzeugte

55d oeffnete zuerst das Inventar per rechtem Klick (`inv=1`) und hielt danach die linke
Taste. Damit war `VAR(312) == 3`; Skript 34 sprang am Modus-Test (Offset `30`) direkt nach
Offset `489` und erreichte den `startScriptQuick(42, ...)`-Zweig bei Offset `424` nicht.
Im 55d-Log fehlt folgerichtig `RUNSCRIPT n=42`
(`reports/konform/issue55d/vorher_hd_state.log`: kein `RUNSCRIPT n=42`).

Gegenprobe im 55f-Lauf mit **geschlossenem** Inventar: Skript 34 lief ueber Offset
`35 ... 277` und startete bei `F=721` Skript 42 (`RUNSCRIPT n=42`); Skript 42 schrieb
`bitvar8=1` (Trace `F=721`, `script=9 off=57 op=6d`), und Skript 65 erzeugte in `F=722`
Actor 50 inklusive `SO_ACTOR_DEPTH` (`script=4 off=216` und `off=265`).

55b scheiterte aus demselben Grund an der falschen Taste: rechte Taste startet Skript 33
(`script-32.dmp` Offset `1081-1096`), das bei `VAR(312) != 1` wieder das Inventar oeffnet
(`script-33.dmp` Offset `164-179`: `startScript(46)`), nicht den Coin.

### 4. Engine-Messung: Coin erstmals im Bild (Raum 9)

Aufbau: Slot 99, Raum 9, Cursor `(440,160)`, Inventar **zu**, linke Taste ab `F=719`
gedrueckt (`press 440 160`). HD-Frames wurden ab Raumeintritt lueckenlos gedumpt
(`HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1`).

- Frame `00051` = `F=722` (noch kein Coin) und Frame `00053` = `F=724` (Coin sichtbar)
  haben dieselbe Kamera (`cam.txt`: `0 0 640 480`).
- Pixeldifferenz `00051` gegen `00053` (nur oberer Bildbereich, y<650):
  **44.449 Pixel**, Summe der RGB-Absolutdifferenzen **12.195.401**, Bounding-Box
  `(760,138)-(1035,469)` im 1280x960-HD-Dump. Das entspricht in Spielkoordinaten
  etwa `(380,69)-(517,234)`, also genau um den Cursor/Hotspot `(440,160)`.
- Die Subtitle-Zeile erscheint bereits in Frame `00050` (unterer Bereich) und ist in
  `00051` und `00053` unveraendert; die Differenz `00051 -> 00053` ist daher der Coin,
  nicht der Text.

Damit ist der Coin erstmals in Raum 9 im Bild belegt. Die konkrete Verdeckung
„Coin + offenes Inventar“ wurde in diesem Lauf nicht erneut gemessen; dafuer muesste nach
dem Coin-Erscheinen das Inventar geoeffnet werden.

## Beleg-Tabelle

| Frage | Antwort | Beleg (Datei:Zeile / Befehl) |
|---|---|---|
| Wer ist der Coin-Actor? | Actor 50, Kostuem 1 (Raum 58: 45), erzeugt von Skript 65 | `reports/konform/issue55f/script-65.dmp` Offset 179-230; `script_v8.cpp:815-831` |
| Wer setzt `_layer` negativ? | `SO_ACTOR_DEPTH` (`0x7F`) mit -100, spaeter -1 | `script-65.dmp` Offset 211-216, 260-265; `script_v8.cpp:928-929` |
| Wo wird der Coin gezeichnet? | `processUpperActors()` fuer `_layer < 0` | `actor.cpp:2556-2563`, `gfx.cpp:662`, `gfx.cpp:670` |
| Welche Bedingung? | `bitvar8 != 0`; sonst Sprung nach Offset 312 (kein Coin) | `script-65.dmp` Offset 109-114 |
| Wer setzt `bitvar8=1`? | Skripte 42/43 | `script-42.dmp` Offset 57; `script-43.dmp` Offset 38 |
| Wer loescht `bitvar8`? | Skript 45 | `script-45.dmp` Offset 5-13 |
| Wer startet 42/43? | Skript 34 (linke Taste), Zweig `VAR(312)==1` | `script-34.dmp` Offset 18-30, 424-439, 1152-1172 |
| Wer startet Skript 34? | Skript 32 (`VAR_VERB_SCRIPT`) bei linker Taste | `script-32.dmp` Offset 1013-1028; `vars.cpp:548`; `script.cpp:1534/1566`; `verbs.cpp:721` |
| Was blockiert den Coin bei offenem Inventar? | `VAR(312)==3`; Skript 34 ueberspringt den Coin-Zweig | `script-46.dmp` Offset 59-64; `script-45.dmp` Offset 44-50; `script-34.dmp` Offset 30 -> 489 |
| Warum kein Coin in 55d? | 55d hielt links bei offenem Inventar (`inv=1`), also `VAR(312)!=1`; kein `RUNSCRIPT n=42` | `reports/konform/issue55d/vorher_hd_state.log`; 55f-Trace `F=721 RUNSCRIPT n=42` |
| Warum kein Coin in 55b? | rechte Taste startet Skript 33 -> Inventar, nicht Skript 34/42 | `script-32.dmp` Offset 1081-1096; `script-33.dmp` Offset 164-179 |
| Wurde der Coin 55f gezeichnet? | Ja, Actor-Erzeugung F=722, Pixel ab F=723 | `coin_trace_excerpt.txt` F=721/722; `coin_before.png`/`coin_after.png`; Diff 44.449 px |

## Urteil

**Die Ausloesekette ist belegt.** Der V8-Verb-Coin ist Actor 50. Skript 65 erzeugt ihn,
sobald `bitvar8 != 0` ist; `bitvar8` wird von Skript 42/43 gesetzt, die Skript 34 bei
**linker Taste im Normalmodus (`VAR(312)==1`, Inventar geschlossen)** startet. `_layer`
wird ueber `SO_ACTOR_DEPTH` (`script_v8.cpp:928-929`) auf -1 gesetzt, danach zeichnet
`processUpperActors()` (`actor.cpp:2556-2563`).

Der 55d-Harness erzeugte den Coin nicht, weil er die linke Taste bei **offenem Inventar**
hielt (`VAR(312)==3`); der 55b-Harness benutzte die rechte Taste. Die fehlende Eingabe war
also: linke Taste auf der Szene bei geschlossenem Inventar.

Der Coin wurde in Raum 9 erstmals im Bild gemessen: Frame 00051 (ohne) gegen Frame 00053
(mit Coin), gleiche Kamera, 44.449 geaenderte Pixel im Bereich um den Cursor
`(440,160)`. Die konkrete Verdeckung durch das HD-Inventarbrett ist damit noch nicht neu
gemessen; sie folgt aber aus der bereits in 55e belegten Zeichenreihenfolge
(Step 2.6c nach Step 2.6/2.6b).

## Offene Punkte

- Die Verdeckung „Coin + offenes Inventar“ wurde nicht als Pixelpaar gemessen. Dafuer
  muesste nach dem Coin-Erscheinen (F>=723) das Inventar geoeffnet und derselbe Frame
  mit/ohne Brett verglichen werden.
- Die exakten Werte von `VAR(318)/VAR(319)` (Coin-Position) wurden in diesem Lauf nicht
  separat geloggt; der Pixel-Befund zeigt den Coin aber am Cursor.
- Skript 11 startet Skript 65 statisch (`script-11.dmp` Offset 93-103); im Messlauf lief
  Skript 65 bereits als Slot 4. Ein separater Nachweis, welcher Raum-/Entry-Pfad Skript 11
  startet, wurde nicht gefuehrt.

## Artefakte

- `reports/konform/issue55f/run_55f_trace.sh`, `run_55f_coin.sh`, `run_55f_vars.sh`
- `reports/konform/issue55f/scummvm_55f_trace.ini`
- `reports/konform/issue55f/script-42.dmp`, `script-43.dmp`, `script-45.dmp`
- `reports/konform/issue55f/coin_before.png`, `coin_after.png` (Crops des Framepaars)
- `reports/konform/issue55f/coin_trace_excerpt.txt`
- Rohdaten (grosse Logs, alle PPM-Frames, FIFOs) unter
  `/opt/data/projects/comi-hd/work/dumps/issue55f_20261207/` (nicht im Repo).
