# BEFUND 31c – HD-Dumps in Raum 25

Stand: 2026-12-04

## Ergebnis in Kurzform

- Die alte Vermutung ist widerlegt: `hasBackground(25)` und `loadBackground(25)` sind
  wahr, `room == ziel` ist wahr und `_hdCaptureArmed` wird gesetzt. Raum 25 laedt
  `5120x1920` (Raum `1280x480`, Skalierung 4).
- Der Aufnahmepfad scheitert am Gate `HD_DUMP_SEQ && (HD_CAPTURE_INV || !_hdInventoryOpen)
  && _hdCaptureArmed`: `_hdInventoryOpen` ist im boot-param-Lauf `1`, `HD_CAPTURE_INV`
  ist ungesetzt. Das Gate steht in `scummvm/fork/engines/scumm/gfx.cpp` (um Zeile 5059).
- Das Flag wurde nur auf `true` gesetzt und nie zurueckgesetzt (`gfx.cpp:3174`,
  `gfx.cpp:4599`; Kommentar in `scummvm.h:703` sagt dagegen "in der letzten
  Vollbildkomposition"). Einmal Inventar = dauerhaft keine Aufnahme. Diese eine Zeile
  ist korrigiert: `_hdInventoryOpen = false;` am Anfang von `renderHDComposite`
  (`gfx.cpp:1836`). Das betrifft nur das Aufnahme-Gate und die Diagnose, nicht das Bild.
- Mit dieser Korrektur und `HD_SCROLL_TEST=1` entstehen **36 h/r-Paare** in Raum 25 mit
  `inv=0` (Trace: `capture ... inv=0 ... shots=1` bis `shots=36`). Sie sind aber **nicht
  scharf**: Korrelation nach der Formel aus `sicht.sh` ist hoechstens `-0.019` (erste
  20 Paare), das beste Paar `h00000/r00000` liegt bei Kamera `x=0`.
- Der FIFO-Weg aus Raum 40/41 nach Raum 25 erzeugt kein Paar: `inv` ist schon im
  Ausgangsraum `1`, und der Raumwechsel bricht mit
  `object.cpp:1831: Assertion 'idx >= 0' failed` ab (`scummvm: ... Aborted`, rc=134).

## Trace (env-gated, Produktionspfad unveraendert)

`HD_TRACE_ARM=1` loggt in `room.cpp` Raumeintritt/Laden/Zielvergleich/Scharfschalten
und in `gfx.cpp` das Aufnahme-Gate (`armed`, `inv`, `capInv`, `hdCur`, Kompositgroesse,
geschriebene Aufnahmen).

### Direktlauf `--boot-param=25` (ohne Korrektur, Beweis der Ursache)

```
DISPLAY=:99 timeout -k 5 40 env HD_TRACE_ARM=1 HD_DUMP_SEQ=1 HD_CAPTURE_ROOM=25 \
  HD_DUMP_DIR=.../issue31c/probe/dumps \
  scummvm --config=.../scummvm_video.ini --path=game --boot-param=25 comi
```

`reports/konform/issue31c/probe_run.log`:

```
hd_trace-arm: enter room=25 hasBg=1 ziel=25 armed=0 inv=0 hdCur=-1
hd_trace-arm: loaded room=25 ziel=25 match=1 armed=0 inv=0 hdCur=25
hd_trace-arm: after-arm room=25 ziel=25 armed=1 armFrame=0 inv=0 hdCur=25
HD: loaded bg for room 25 (5120x1920) scale=4 (room 1280x480)
hd_trace-arm: capture room=25 armed=1 inv=1 capInv=0 hdCur=25 comp=2560x1920 shots=0
...
```

0 Aufnahmen (`h=0 r=0`), rc=124. `_hdCaptureArmed` ist also gesetzt; das Gate faellt
allein an `_hdInventoryOpen=1` bei `HD_CAPTURE_INV=0`.

### FIFO aus Raum 40 und 41 nach Raum 25

```
FIFO=/opt/data/tmp/jev_cmd_comi-c.fifo; rm -f "$FIFO"; mkfifo "$FIFO"
DISPLAY=:99 JEV_CMD_FIFO=$FIFO HD_TRACE_ARM=1 HD_CAPTURE_ROOM=25 HD_DUMP_SEQ=1 \
  HD_DUMP_DIR=.../issue31c/fifo41/dumps HD_EXIT_AFTER_SHOTS=20 \
  scummvm --config=.../scummvm_video.ini --path=game --boot-param=41 comi \
  > .../issue31c/fifo41/run.log 2>&1 &
sleep 5; exec 3>"$FIFO"; echo "room 25" >&3; sleep 4; exec 3>&-
```

`reports/konform/issue31c/fifo41_run.log`:

```
hd_trace-arm: enter room=41 hasBg=1 ziel=25 armed=0 inv=0 hdCur=-1
hd_trace-arm: loaded room=41 ziel=25 match=0 armed=0 inv=0 hdCur=41
hd_trace-arm: after-arm room=41 ziel=25 armed=0 armFrame=-1 inv=0 hdCur=41
hd_trace-arm: capture room=41 armed=0 inv=1 capInv=0 hdCur=41 comp=2560x1920 shots=0
hd_trace-arm: enter room=25 hasBg=1 ziel=25 armed=0 inv=1 hdCur=-1
hd_trace-arm: loaded room=25 ziel=25 match=1 armed=0 inv=1 hdCur=25
hd_trace-arm: after-arm room=25 ziel=25 armed=1 armFrame=28 inv=1 hdCur=25
WARNING: JEV HARNESS: ROOM 25!
scummvm: ../engines/scumm/object.cpp:1831: ... Assertion `idx >= 0' failed.
```

Gleiches Bild mit `--boot-param=40` (`fifo40_run.log`, `armFrame=27`, rc=134,
`h=0 r=0`). Der Raumwechsel selbst ist hier der zweite Blocker.

## Aufnahmeversuche

### `boot-param=25`, `HD_CAPTURE_INV=1` (20 Paare, nicht inv=0)

```
HD_CAPTURE_INV=1 HD_CAPTURE_ROOM=25 HD_DUMP_SEQ=1 HD_EXIT_AFTER_SHOTS=20
```

Ergebnis `h=20 r=20`, rc=0 (`reports/konform/issue31c/cap25_run.log`). Beste
Korrelation der 20 Paare nach `sicht.sh`-Formel: `h00017/r00017`, `0.025`, `x0=488`.
`r` ist hier nur `296x480` breit (Kamera `x=344`), `h` ist `1280x960`.

### `boot-param=25`, `HD_SCROLL_TEST=1` (36 Paare, inv=0)

```
HD_SCROLL_TEST=1 HD_TRACE_ARM=1 HD_CAPTURE_ROOM=25 HD_DUMP_SEQ=1 \
  HD_EXIT_AFTER=200
```

Ergebnis `h=36 r=36`, rc=0 (`reports/konform/issue31c/scroll25_run.log`). Trace:

```
capture room=25 armed=1 inv=1 ... shots=0
capture room=25 armed=1 inv=0 ... shots=0
capture room=25 armed=1 inv=0 ... shots=1
capture room=25 armed=1 inv=0 ... shots=21
capture room=25 armed=1 inv=1 ... shots=36
```

Die 36 Aufnahmen entstanden also vor dem letzten `inv=1`-Umschlag; `cam.txt` nennt
durchgehend `x=0`, `r` ist `640x480`, `h` `1280x960`. Beste Korrelation der ersten 20
Paare: `h00000/r00000`, `-0.019`, `x0=0`. Kein scharfes Paar.

Sichtbarer Unterschied der Ebenen: `h00000` ist hell/gruen (Mittelwert RGB ca.
`184,208,166`) und passt zum HD-Hintergrund `bg_0025.png` (ca. `174,213,180`), nicht zu
`0025_banjo.png` (ca. `26,39,32`). `r00000` liegt bei ca. `131,131,107`. Warum HD und
8-Bit in Raum 25 inhaltlich auseinanderliegen, ist mit diesem Lauf nicht geklaert.

## Offen

1. Warum `h` und `r` in Raum 25 bei gleicher Kamera inhaltlich nicht korrelieren.
2. Warum der FIFO-Raumwechsel nach 25 mit `enqueueObject`-Assertion abbricht.
3. Ob `HD_SCROLL_TEST` fuer die #31/#27-Sichtfreigabe zulaessig ist (es setzt
   `_userPut=0` im Renderpfad, `gfx.cpp:1991`) oder ob ein regulaerer Spielstand noetig ist.

## Dateien

- Trace: `scummvm/fork/engines/scumm/room.cpp`, `gfx.cpp`
- Ein-Zeilen-Korrektur: `gfx.cpp:1836` (`_hdInventoryOpen = false;`)
- Logs/Bilder: `reports/konform/issue31c/`
