# Befund 48b - Systemcursor 105 zeigt ueber Hotspot kein Rot (HD-Pfad)

Lane: `comi-c` (`/opt/data/worktrees/comi-c`), Branch `fix/lane-c48b`,
Basis `875d2d62`. Kein Push, kein Merge, kein Issue-Kommentar, kein Schliessen.

## Auftrag

Nur der Punkt aus dem Melderkommentar: "The cursor does not turn red when
hovering over a hotspot". Flimmern, Crash am oberen Rand und OpenGL-Streifen
sind nicht Teil dieses Laufs.

## Stand der Messung (Befundanfang)

Messlauf: Raum 9, `--boot-param=9`, Maus per FIFO auf den bekannten Hotspot
`(260,70)` (Raumobjekt 286), `HD_TRACE_CURSOR_RGB=1`, `HD_CAPTURE_ROOM=9`,
`HD_DUMP_SEQ=1`. Skript:
`reports/konform/issue48/c48b/measure_hotspot.sh`.
Rohlog: `reports/konform/issue48/c48b/proof/before_hotspot/hd_state.log`.

Beleg, was das Spiel beim Ueberfahren setzt:

```
CURSOR_SET img=105 room=3 idx=1 mouse=(104,56)
CURSOR_SET img=105 room=3 idx=2 mouse=(260,70)
```

Also `img=105` (system-cursor-icon, Raum 3); der Bildindex wechselt beim Hover
von `1` auf **`2`** (nicht auf 1). `hdPackState(2) = 1`, das ist der rote
Pack-Zustand `0003_system-cursor-icon_0001.png`.

Der HD-Zweig zeichnet trotzdem Zustand 0:

```
F=899 CURSOR_HD obj=105 mpos=(260,70) hotspot=(34,25) imgPos=(226,45) hdPos=(904,180) sz=(320x224)
F=899 CURSOR_TRACE obj=105 state=0 pack=0 img=2 hd=1 rect=(904,180,320x224) ... red=507 redPct=0.71
```

`state=0 pack=0 img=2`: der Bildindex 2 liegt vor, `getState(105)` liefert 0,
der HD-Zweig waehlt deshalb weiter `_0000.png` (weiss).

## Vorher-Zahl (Basis, vor dem Fix)

Zaehlung der roten Grundfarbe exakt `(255,18,0)` in allen 200 HD-Komposit-Dumps
(`count_red.py`):

```
dateien=200 mit_exact=0 max_exact=0
```

VORHER also **0** Pixel mit der roten Grundfarbe. Der breite Rotanteil in
`CURSOR_TRACE` (`red=507`) ist Hintergrund im Cursorrechteck, nicht das Asset.

## Naechster Schritt

Eine Aenderung in `gfx.cpp`: fuer `cursorObj == 105` den Pack-Zustand aus
`_hdCursorImage` ableiten (`hdPackState(_hdCursorImage)`), damit `idx=2` den
roten Zustand 1 waehlt. Objekte > 105 und die Pfeile 106..113 bleiben bei
`getState()`. Danach Vorher/Nachher-Zaehlung und Gegenproben.
