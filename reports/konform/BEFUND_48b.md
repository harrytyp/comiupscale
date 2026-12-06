# Befund 48b - Systemcursor 105 zeigt ueber Hotspot jetzt Rot (HD-Pfad)

Lane: `comi-c` (`/opt/data/worktrees/comi-c`), Branch `fix/lane-c48b`,
Basis `875d2d62`. Kein Push, kein Merge, kein Issue-Kommentar, kein Schliessen.
Nur der Punkt "The cursor does not turn red when hovering over a hotspot".
Flimmern, Crash am oberen Rand und OpenGL-Streifen sind nicht Teil dieses Laufs.

## Ergebnis (ein Satz)

**Behoben:** Ueber einem Hotspot setzt das Spiel `img=105 room=3 idx=2`; der
HD-Zweig leitet den Pack-Zustand fuer Objekt 105 jetzt aus `_hdCursorImage` ab
(`hdPackState(2)=1`) und zeichnet `0003_system-cursor-icon_0001.png` (rot).
Vorher kam der Zustand aus `getState(105)=0`, also immer `_0000.png` (weiss).

## 1. Beleg, was das Spiel beim Hover setzt

Messlauf: Raum 9, `--boot-param=9`, Maus per FIFO auf den bekannten Hotspot
`(260,70)` (Raumobjekt 286), `HD_TRACE_CURSOR_RGB=1`, `HD_CAPTURE_ROOM=9`,
`HD_DUMP_SEQ=1`. Skript `reports/konform/issue48/c48b/measure_hotspot.sh`.
Rohlog `reports/konform/issue48/c48b/proof/before_hotspot/hd_state_before_hotspot.log`.

```
CURSOR_SET img=105 room=3 idx=1 mouse=(104,56)
CURSOR_SET img=105 room=3 idx=2 mouse=(260,70)
```

Also `img=105` (system-cursor-icon, Raum 3). Der Bildindex wechselt beim Hover
von `1` auf **`2`**, nicht auf 1. Mit `hdPackState` (v8: `idx != 0 -> idx-1`)
ist `idx=2` der Pack-Zustand 1 = das rote Asset. `idx=1` (ohne Hover) ist
Pack-Zustand 0 = weiss.

## 2. Ursache im HD-Zweig

`gfx.cpp` holte den Zustand fuer jedes Cursorobjekt aus `getState(cursorObj)`.
Objekt 105 ist kein Raumobjekt; `getState(105)` blieb 0. Vorher:

```
F=600 CURSOR_HD obj=105 mpos=(260,70) hotspot=(34,25) imgPos=(226,45) hdPos=(904,180) sz=(320x224)
F=600 CURSOR_TRACE obj=105 state=0 pack=0 img=2 hd=1 rect=(904,180,320x224) ... red=507 redPct=0.71
```

`img=2` liegt vor, aber `state=0 pack=0` waehlt Weiss.

## 3. Aenderung (nur `engines/scumm/gfx.cpp`)

Genau eine Verhaltensaenderung, eng auf `cursorObj == 105` begrenzt:

- Probe vor dem Blanken, Zeichenzweig und CURSOR_TRACE benutzen fuer 105
  `hdPackState(_hdCursorImage)`.
- Alle anderen Objekte (Inventar > 105, Ausgangspfeile 106..113, Ladecursor
  257) laufen unveraendert ueber `getState(obj)`/`hdPackState`.

```cpp
if (cursorObj == 105) {
    objState = hdPackState(_hdCursorImage);   // idx=2 -> 1 (rot)
} else {
    objState = getState(cursorObj);
    if (objState < 0) objState = 0;
    objState = hdPackState(objState);
}
```

## 4. Vorher/Nachher am selben Frame und derselben Mausposition

Beide Laeufe: Raum 9, Hotspot `(260,70)`, Dump `h00199`, Frame `F=600`,
identische Cursorposition und identisches HD-Rechteck. Gemessen wird der
Cursor-Ausschnitt `(904,180,320x224)` im HD-Komposit; die Dumps entstehen mit
`hdWriteCompositeShotScaled(..., 2)`, also 2:1 ohne Interpolation. Die exakte
Grundfarbe `(255,18,0)` ueberlebt nur in 2x2-Bloecken, die vollstaendig diese
Farbe tragen; deshalb ist die exakte Zahl klein, aber eindeutig 0 gegen >0.
Zusaetzlich steht der breite Rotanteil (`R>150 && 2R>3G`) im selben Ausschnitt.

| Groesse (F=600, Dump h00199) | VORHER (Basis) | NACHHER (Fix) |
|---|---:|---:|
| `CURSOR_SET` | `img=105 room=3 idx=2` | `img=105 room=3 idx=2` |
| `CURSOR_TRACE` | `state=0 pack=0 img=2` | `state=2 pack=1 img=2` |
| Pixel exakt `(255,18,0)` im Cursor-Rechteck | **0** | **12** |
| Rotanteil breit im Cursor-Rechteck | 105 | **356** |
| Rotanteil breit laut `CURSOR_TRACE` (ganzes Komposit) | 507 / 0,71 % | **1528 / 2,13 %** |

Rohausgabe: `reports/konform/issue48/c48b/messung.txt`, Bilder:
`reports/konform/issue48/c48b/proof/{before_hotspot,after_hotspot}/cursor_rect.png`.
Vergleich mit NEAREST-Zoom und Beschriftung VORHER/NACHHER:
`reports/konform/issue48/c48b/VORHER_NACHHER_cursor_hotspot.png`.

## 5. Gegenproben

Eigene Laeufe nach dem Fix (`measure_hotspot.sh` mit `(20,140)` bzw.
`measure_inventory.sh` mit Slot 99):

| Fall | Frame / Dump | `CURSOR_SET` | `CURSOR_TRACE` | exakt `(255,18,0)` |
|---|---|---|---|---:|
| weisser Cursor, kein Hover | F=600 h00199 | `img=105 idx=1` | `state=1 pack=0 img=1`, `red=0` | **0** |
| Inventarobjekt 118 | F=285 h00065 | `img=118 room=3 idx=1` | `obj=118 state=0 pack=0 img=1` | **0** |
| Hotspot (Fix) | F=600 h00199 | `img=105 idx=2` | `state=2 pack=1 img=2` | **12** |

Der Inventar-Cursor 118 laeuft also weiter ueber `getState(118)`, der Fix greift
nicht. Die Ausgangspfeile 106..113 werden im selben `istCursor`-Zweig gesetzt,
aber im Zeichenzweig nicht von der neuen Bedingung erfasst (`cursorObj == 105`);
ihr Zustand kommt unveraendert aus `getState()`.

## 6. Reproduktion

```
# Bau (Wrapper, globaler Slot + ccache)
bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-c/scummvm/fork/build-x11

# Messlauf Hotspot (vorher mit Basis-Build, nachher mit Fix)
reports/konform/issue48/c48b/measure_hotspot.sh after_hotspot 260 70 HD_DUMP_SEQ=1

# Gegenproben
reports/konform/issue48/c48b/measure_hotspot.sh after_white 20 140 HD_DUMP_SEQ=1
reports/konform/issue48/c48b/measure_inventory.sh after_inventory2

# Ausschnitte erzeugen und rote Pixel zaehlen
python3 reports/konform/issue48/c48b/make_proof.py
python3 reports/konform/issue48/c48b/count_crops.py
```

Die Rohdumps (200 bzw. 66 PPM je Lauf) liegen nur im Lane-Verzeichnis unter
`work/c48b_dumps/` (nicht eingecheckt); eingecheckt sind Ausschnitte, Logs,
`frames.txt`, `cam.txt`, Messausgabe und das Vergleichsbild.

## 7. Artefakte

- `reports/konform/issue48/c48b/measure_hotspot.sh`, `measure_inventory.sh` - Messlaeufe
- `reports/konform/issue48/c48b/make_proof.py`, `count_red.py`, `count_crops.py` - Auswertung
- `reports/konform/issue48/c48b/proof/before_hotspot/` - Rohlog, frames/cam, Cursor-Ausschnitt
- `reports/konform/issue48/c48b/proof/after_hotspot/` - dito nach dem Fix
- `reports/konform/issue48/c48b/proof/after_white/` - Gegenprobe weiss
- `reports/konform/issue48/c48b/proof/after_inventory2/` - Gegenprobe Inventarobjekt
- `reports/konform/issue48/c48b/messung.txt` - Zaehlung der Cursor-Ausschnitte
- `reports/konform/issue48/c48b/VORHER_NACHHER_cursor_hotspot.png` - Vergleichsbild
