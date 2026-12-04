# BEFUND 31c – HD-Dumps in Raum 25

Stand: 2026-12-04 (Zwischenstand, Lauf noch offen)

## Trace

Neu, nur mit `HD_TRACE_ARM=1` aktiv:
- `room.cpp`: Raumeintritt, `hasBackground`, `loadBackground`, Zielvergleich und
  `_hdCaptureArmed` vor/nach dem Scharfschalten.
- `gfx.cpp`: Aufnahmepfad, Zustand von `_hdCaptureArmed`, `_hdInventoryOpen`,
  `HD_CAPTURE_INV`, `_hdCurrentRoom`, Kompositgroesse und geschriebene Aufnahmen.

## Erster Direktlauf (boot-param 25)

```
DISPLAY=:99 timeout -k 5 40 env HD_TRACE_ARM=1 HD_DUMP_SEQ=1 HD_CAPTURE_ROOM=25 \
  HD_DUMP_DIR=.../issue31c/probe/dumps \
  scummvm --config=.../scummvm_video.ini --path=game --boot-param=25 comi
```

Log (`reports/konform/issue31c/probe/probe.log`):

```
hd_trace-arm: enter room=25 hasBg=1 ziel=25 armed=0 inv=0 hdCur=-1
hd_trace-arm: loaded room=25 ziel=25 match=1 armed=0 inv=0 hdCur=25
hd_trace-arm: after-arm room=25 ziel=25 armed=1 armFrame=0 inv=0 hdCur=25
HD: loaded bg for room 25 (5120x1920) scale=4 (room 1280x480)
hd_trace-arm: capture room=25 armed=1 inv=1 capInv=0 hdCur=25 comp=2560x1920 shots=0
...
```

Ergebnis: 0 Aufnahmen. Damit ist die alte Vermutung widerlegt: Hintergrund wird
geladen, Zielvergleich stimmt, `_hdCaptureArmed` wird gesetzt. Der Aufnahmepfad
scheitert an `_hdInventoryOpen=1` bei `HD_CAPTURE_INV` ungesetzt (Gate in
`gfx.cpp`). Offen: warum steht das Inventar im boot-param-Lauf offen und ob der
FIFO-Weg aus Raum 40 ein inv=0-Paar liefert.
