# Befund 48b - Cursor ueber Hotspot wird nicht rot (HD-Pfad)

Stand 2026-12-06, Branch `fix/lane-b48b` von `origin/main` (`60b01f3a`).
Auftrag: belegen, welche Cursor-Oberflaeche ueber einem Hotspot gezeichnet
wird und warum die 8-Bit-Rotfaerbung im HD-Pfad verloren geht. Kein Fix.

## Ergebnis (ein Satz)

**Belegt:** Ueber dem Hotspot fordert das Skript ueber
`SO_CURSOR_IMAGE` Bildindex **2** an (`CURSOR_SET img=105 ... idx=2`); der
HD-Cursorzweig merkt sich diesen Index zwar in `_hdCursorImage`
(`cursor.cpp:819`), waehlt die HD-Flaeche aber ausschliesslich ueber
`getState(105)`/`hdPackState` (`gfx.cpp:5173-5178`). `getState(105)` ist in
allen gemessenen Frames **0**, `hdPackState(0)` ist **0**, also wird immer
das weisse `0003_system-cursor-icon_0000.png` gezeichnet. Das rote
`_0001.png` (36,89 % Rotanteil) wird nie ausgewaehlt, obwohl der Engine-Index 2
ueber `hdPackState(2)=1` genau darauf zeigen wuerde.

## Codebeleg (datei:zeile)

| Schritt | Stelle | Inhalt |
|---|---|---|
| Skript setzt Cursor-Bild | `engines/scumm/script_v8.cpp:639-645` | `case SO_CURSOR_IMAGE:` liest `idx` und ruft `setCursorFromImg(obj, room, idx)` |
| Engine setzt SD-Cursor | `engines/scumm/cursor.cpp:787-789` | `ScummEngine_v7::setCursorFromImg` -> `ScummEngine_v6::setCursorFromImg(img, room, imgindex)` |
| HD merkt Bildindex | `engines/scumm/cursor.cpp:817-820` | `_hdCursorObject = img; _hdCursorImage = imgindex;` (Index **2** = roter Zustand) |
| HD waehlt Flaeche | `engines/scumm/gfx.cpp:5173-5178` | `int objState = getState(cursorObj); ... hdPackState(objState); getObjectSurface(cursorObj, objRoom, objState)` - `_hdCursorImage` kommt hier nicht vor |
| Zustandsabbildung | `engines/scumm/gfx.cpp:2037-2044` | `hdPackState`: v8, `objState != 0` -> `objState - 1`; d. h. Engine-Index 2 -> Pack-Zustand 1 |
| Pack-Zustaende | `hd/object_map.json:3070-3084` | Objekt 105: Zustand 0 = `0003_system-cursor-icon_0000.png` (weiss), Zustand 1 = `0003_system-cursor-icon_0001.png` (rot) |

Der Zweig `_hdCursorImage` wird an keiner anderen Stelle zum Laden der
Cursorflaeche benutzt; `grep -n "_hdCursorImage"` liefert nur Deklaration,
Zuweisung und die Trace-/Diagnoseausgaben.

## Assets (offline gemessen, Alpha > 128)

```
0003_system-cursor-icon_0000.png  320x224  deckend 2768  Mittel (98.1, 98.2, 97.5)  Rotanteil  0.00 %
0003_system-cursor-icon_0001.png  320x224  deckend 2768  Mittel (98.0,  7.0,  1.0)  Rotanteil 36.89 %
```

Die rote Variante existiert also im HD-Pack und ist eindeutig rot.

## Messung im Engine-Lauf

Raum 9 (`--boot-param=9`), ein Lauf, FIFO `gmove`; sicherer grosser Hotspot
ist Raumobjekt **286** (`pos=(240,48) sz=(224x80)`, Log
`sweep_hd_state.log`). Drei Positionen auf dem Hotspot und drei daneben.
Trace-Schalter `HD_TRACE_CURSOR_RGB=1` schreibt je Frame eine Zeile
`CURSOR_TRACE` (Default unveraendert). Messung des Cursorrechtecks im
fertigen HD-Komposit; Rotanteil = `R > 150 && R > 1.5*G`.

Rohzeilen: `reports/konform/issue48/issue48b/hd2_hd_state.log`

| Position (SD) | Frames | `img` | `state/pack` | mittleres RGB | Rotanteil Ø/max |
|---|---:|---:|---|---|---:|
| (260,70) Hotspot | 24 | 2 | 0/0 | 63,2 / 52,1 / 16,8 | 0,71 / 0,71 % |
| (300,90) Hotspot | 25 | 2 | 0/0 | 66,5 / 63,8 / 26,0 | 0,00 / 0,00 % |
| (340,70) Hotspot | 24 | 2 | 0/0 | 65,0 / 61,7 / 25,1 | 0,00 / 0,00 % |
| (20,80) daneben | 26 | 1 | 0/0 | 35,1 / 20,1 / 4,7 | 0,00 / 0,00 % |
| (20,100) daneben | 27 | 1 | 0/0 | 39,2 / 22,0 / 4,7 | 0,00 / 0,00 % |
| (20,140) daneben | 672 | 1 | 0/0 | 50,1 / 26,6 / 4,7 | 0,00 / 0,00 % |

Der einzige Rotwert auf dem Hotspot (0,71 % an (260,70)) ist Hintergrund im
Cursorrechteck: 507 Pixel, in allen 24 Frames konstant; die anderen beiden
Hotspot-Positionen haben 0,00 %. Das gezeichnete Cursorobjekt bleibt in allen
Frames `obj=105 state=0 pack=0 hd=1` (also `_0000` weiss), obwohl `img=2`
anliegt. Die Umschaltung selbst ist sauber: `CURSOR_SET img=105 idx=2` bei
(260,70), `idx=1` bei (20,80).

## Gegenprobe 8-Bit-Cursorflaeche

Lauf mit `HD_SD_CURSOR_ONLY=1` (zwingt `hdDrawCursorInto`, zeichnet die
CursorMan-Flaeche statt des HD-Objekts; Maus/Hotspot unveraendert).
Rohzeilen: `reports/konform/issue48/issue48b/sd2_hd_state.log`

| Position | Frames | `img` | Cursorflaeche n | surfMean RGB | surfRotanteil |
|---|---:|---:|---:|---|---:|
| (260,70) Hotspot | 24 | 2 | 4480 (80x56) | 61,2 / 61,2 / 61,5 | 0,20 % |
| (20,80) daneben | 26 | 1 | 4480 (80x56) | 61,2 / 61,2 / 61,5 | 0,20 % |
| (20,100) daneben | 27 | 1 | 4480 (80x56) | 61,2 / 61,2 / 61,5 | 0,20 % |

**Wichtig fuer die Einordnung:** Die von der Engine an `CursorMan` gegebene
Flaeche ist bei `img=1` und `img=2` byte- und farbgleich (grau/weiss, 0,20 %
Rot). Die gemessene "8-Bit-Rotfaerbung" tritt in diesem Build also nicht in
der CursorMan-Flaeche auf; rot ist allein die HD-Pack-Variante `_0001`, die
dem Engine-Index 2 zugeordnet ist. Der Meldereindruck "muesste rot werden"
passt damit zum HD-Asset, nicht zur hier gemessenen SD-Cursorflaeche.

## Antwort auf die Auftragsfrage

1. **Welche Oberflaeche wird ueber dem Hotspot gezeichnet?**
   `hd/objects/0003_system-cursor-icon_0000.png` (weiss), geladen ueber
   `getObjectSurface(105, room=3, state=0)` in `gfx.cpp:5178`.
2. **Warum geht die Rotfaerbung verloren?**
   Der rote Zustand steckt im Bildindex 2, den `setCursorFromImg` in
   `_hdCursorImage` ablegt (`cursor.cpp:819`). Der HD-Zweig ignoriert dieses
   Feld und leitet den Pack-Zustand aus `getState(105)` ab
   (`gfx.cpp:5173-5175`); `getState(105)` bleibt 0, daher immer Zustand 0 =
   weiss. Mit `_hdCursorImage` (2) und `hdPackState(2)=1` waere es `_0001`
   (rot).
3. **Gibt es ueberhaupt eine rote Cursorvariante?**
   Ja, als HD-Asset `_0001` mit 36,89 % Rotanteil. In der gemessenen
   SD-Cursorflaeche ist sie jedoch nicht sichtbar (surface identisch zu
   `img=1`).

## Grenzen

- Nur Raum 9, ein Hotspot (Objekt 286) und drei+Neben-Positionen; kein
  `--boot-param`-Einfluss auf den Cursorzustand nach dem Laden beobachtet
  (Umschaltung `idx=2`/`idx=1` folgt der Mausposition).
- Kein Fix eingebaut; `gfx.cpp` erhielt nur den env-gesteuerten Trace
  (`HD_TRACE_CURSOR_RGB`, Default aus). Die uebrigen Instrumentierungsschalter
  bleiben unveraendert.

## Artefakte

- `reports/konform/issue48/issue48b/measure_hotspot.sh` - Messlauf
- `reports/konform/issue48/issue48b/hd2_hd_state.log` - HD-Lauf (Tabelle 1)
- `reports/konform/issue48/issue48b/sd2_hd_state.log` - SD-Cursor-Gegenprobe
- `reports/konform/issue48/issue48b/sweep_hd_state.log` - Hotspot-Suche
