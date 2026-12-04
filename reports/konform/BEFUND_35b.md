# BEFUND 35b - Welche Cursor-Zelle ist die richtige

**Ergebnis:** Keine der vier Zellen des 80x56-Dumps ist eine Zelle des
320x224-HD-Assets. Das HD-Asset ist **keine 4x4-Kachel** (320x224 = 4x4 a
80x56), sondern **eine einzige 4x-hochskalierte Hand** (deckend bbox
x=108..171, y=64..139; /4 = SD-Hand x=27..42, y=16..34). Der 80x56-Dump ist
eine eigene, aus vier 20px-Zellen bestehende SD-Surface von obj 105
(`system-cursor-icon`). `hdDrawCursorInto` und der SDL-Cursor zeichnen sie in
voller Breite; damit erscheinen alle vier fremden Glyphen.

Der HD-Pack enthaelt fuer obj 105 nur die beiden **gueltigen** Hand-Zustaende
0/1. Der Trace fordert dagegen `img=105 room=3 idx=2`; die OBIM-Bildtabelle
hat aber nur `image_count=2` (Indizes 0..1). Der Code liess obj 105 bisher
bewusst am HD-Pfad vorbei (alter Magenta-Kommentar), deshalb wurde die
fehlerhafte 80x56-SD-Surface gezeichnet.

## 1. Gelesene Stellen

| Stelle | Inhalt |
|---|---|
| `scummvm/fork/engines/scumm/gfx.cpp:1372-1423` | `hdDrawCursorInto`; `ox=(mx-hsx)*k`, Schleifen `x<cw`, `y<ch`; keine Zellauswahl |
| `gfx.cpp:4714-4736` | `_hdCursorObject==0` -> `hdDrawCursorInto(&_hdComposite, _hdScale, ...)` |
| `scummvm/fork/engines/scumm/cursor.cpp:787-819` | `setCursorFromImg`; `istCursor` schloss obj 105 aus |
| `cursor.cpp:736-783` | v8: `w=IMHD.width/8`, `h=IMHD.height/8`, `useBompCursor(..., w, h)`; Bildindex ist `imgindex` |

`_hdCursorObject` wird nur gesetzt, wenn `istCursor` wahr ist. Fuer obj 105 war
es falsch, also blieb es 0 und der 80x56-Dump wurde gezeichnet. Die Surface ist
zu diesem Zeitpunkt bereits 80x56 (nicht 320x224); das HD-Asset wird in diesem
Pfad gar nicht geladen.

## 2. Offline-Messung Zelle x Asset

Befehl (kein Spielstart):

```
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue35b/measure_cells35b.py
```

Ausgabe: `reports/konform/issue35b/messung_cells35b.txt`. Metrik:
`|dR|+|dG|+|dB| > 25` auf der Vereinigung der Pixel mit alpha>0.

### 2.1 Die BMP-Surface

Beide BMPs sind 80x56 RGBA, `opaque=1098`, `bbox=(0,79,0,13)`. Inhalt: eine
weisse Zeile y=0..13 mit vier Glyphen im 20px-Raster:

| Zelle | Spalten | opaque | dunkle Glyph-Pixel | Glyph-bbox lokal |
|---|---|---|---|---|
| 0 | 0..19 | 272 | 10 | x=7..10, y=5..8 |
| 1 | 20..39 | 276 | 14 | x=7..10, y=4..8 |
| 2 | 40..59 | 274 | 12 | x=7..10, y=4..8 |
| 3 | 60..79 | 276 | 11 | x=7..10, y=4..7 |

Die Zellbreite ist **20** Pixel, nicht 80. Vier Zellen a 20 px = 80 px
Gesamtbreite.

### 2.2 Die 320x224-Assets

Beide PNGs: `size=320x224`, `opaque=2768`, `bbox=(108,171,64,139)`. Es gibt
keine 4x4-Verteilung: alle deckenden Pixel liegen in **einer** zusammenhaengenden
Hand, die die Kachelgrenzen kreuzt (Zellen r1c1, r1c2, r2c1, r2c2). 12 der 16
80x56-Kacheln sind komplett leer.

Kachel-Vergleich (vollstaendige Tabelle in `messung_cells35b.txt`):

| Kachel | opaque | diff vs BMP1 | diff vs BMP2 | union |
|---|---|---|---|---|
| r1c1 | 1488 | 1804 | 1796 | 2539 |
| r1c2 | 192 | 1145 | 1137 | 1290 |
| r2c1 | 912 | 892 | 887 | 1413 |
| r2c2 | 176 | 1061 | 1052 | 1138 |
| alle leeren | 0 | 1091 | 1083 | 1098 |

**Keine Kachel passt.** Die beste Kachel (r2c1) hat immer noch 887 von 1413
Pixeln ueber der Schwelle. Das ganze Asset auf 80x56 heruntergerechnet
(`GANZES ASSET /4`) ergibt `opaque=173 bbox=(27,42,16,34)` - genau die
SD-Hand aus der Quelldatei (dort x=27..42, y=16..34) - und `diff1=1167`,
`diff2=1159` gegen die BMPs. Das Asset ist also die Hand, der Dump sind vier
fremde Glyphen.

Folge: Die Frage "welche der vier PNG-Zellen ist die richtige" ist mit diesem
Asset nicht beantwortbar, weil es keine vier Zellen hat. Die richtige
Cursorgrafik von obj 105 ist die ganze Hand (Zustand 0/1), nicht eine der vier
Glyph-Zellen.

## 3. Gegenprobe am gerenderten Band (ohne neuen Lauf)

`h00000_fresh_noclick.png` ist 1280x960, also das halbierte 2560x1920-Komposit.
Band `x=140..300, y=62..90`, `white_frac=0.946`. Rechnung:

- nativ: `k=_hdScale=4`, `hs=(34,25)`, `mx=104` -> `ox=(104-34)*4=280`.
- im 1280x960-Dump wird durch 2 geteilt: `ox=280/2=140`, effektives `k=2`.
- Zellbreite 20 SD-Pixel -> 20*2 = **40** Bildpixel Abstand.
- Bandbreite 160 Bildpixel = 80 SD-Pixel * 2 = die **volle Surface**, nicht
  2 Zellen. Die Annahme "Zellbreite 80*k=4=320" gilt fuer das HD-Asset, nicht
  fuer diese SD-Surface.

Die vier dunklen Komponenten treffen die vier 20px-Zellen exakt:

| Zelle | erwartetes Bild-x | gemessene dunkle bbox | Pixel |
|---|---|---|---|
| 0 | 140..179 | 154..161, y=72..79 | 44 |
| 1 | 180..219 | 194..201, y=72..79 | 44 |
| 2 | 220..259 | 234..241, y=70..77 | 48 |
| 3 | 260..299 | 274..281, y=70..77 | 44 |

Damit ist belegt: es werden alle vier Zellen der 80x56-Surface gezeichnet; die
Abstaende sind 40 Bildpixel = 20 SD-Pixel.

## 4. Belegte Ursache

`reports/konform/issue35b/probe_obj105.py` liest die SD-Vorlage aus COMI.LA0
(Raum 3):

```
OBIM name=system-cursor-icon version=801 image_count=2 pos=(0,0) w=80 h=56
OFFS len=8 values=[16, 482]
gueltige Bildindizes: 0..1
```

Der Trace (`reports/konform/issue35b` verweist auf
`reports/konform/issue35/run_fresh_noclick.cursor_trace.log`) loggt
`CURSOR_SET img=105 room=3 idx=2`. Fuer obj 105 sind aber nur die Indizes 0 und
1 vorhanden; idx=2 liegt ausserhalb der Bildtabelle. Die vier Glyphen sind
somit keine gueltige Cursorzelle, sondern das Ergebnis des ungueltigen
Bildindex. Das HD-Asset fuer obj 105 ist dagegen gueltig: die Magenta-Maske aus
`docs/issue-magenta-mask.md` ist inzwischen Alpha, deckend bleibt die Hand
(`bbox 108..171/64..139`, 2768 Pixel).

## 5. Fix

`scummvm/fork/engines/scumm/cursor.cpp`, in `ScummEngine_v7::setCursorFromImg`:
obj 105 wird wieder als HD-Cursor zugelassen:

```cpp
bool istCursor = (img == 105 || img == 257);
```

Damit laedt der bestehende HD-Objektsatz (`object_map.json` obj 105, Raum 3,
Zustaende 0/1) die Hand; der 80x56-SD-Streifen wird nicht mehr gezeichnet.
Kein Asset getauscht, `hd/` unberuehrt, nicht env-gated. Der alte
Magenta-Kommentar wurde durch die Messwerte ersetzt.

Build:

```
bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-b/scummvm/fork/build-x11
rc=0
```

Log: `reports/konform/issue35b/build_lane35b.log`.

## 6. Offen

- **Kein Spielstart in diesem Lauf** (Lane comi-c haelt den Slot). Damit ist
  nicht am laufenden Bild belegt, dass obj 105 in allen Raeumen als Hand
  erscheint und der Streifen verschwindet. Das ist der naechste Schritt, wenn
  der Slot frei ist: gleiche Aufnahme wie `h00000` mit dem Fix.
- Die Sichtfrage aus #42 (Cursor lassen / heller umranden / in statischen
  Dialogen ausblenden) bleibt unberuehrt.
- Ob die vier Glyphen im SD-Original eine legitime Animation oder nur die
  Folge des ungueltigen Index 2 sind, ist offline nicht abschliessend geklaert;
  fuer den HD-Pfad ist es ohne Belang, weil dort die Hand gezeichnet wird.

## 7. Dateien

- `reports/konform/BEFUND_35b.md`
- `reports/konform/issue35b/measure_cells35b.py`
- `reports/konform/issue35b/messung_cells35b.txt`
- `reports/konform/issue35b/probe_obj105.py`
- `reports/konform/issue35b/probe_obj105.txt`
- `reports/konform/issue35b/build_lane35b.log`
- `reports/konform/issue35b/vergleich_bmp4x_png0_png1.png`
- `scummvm/fork/engines/scumm/cursor.cpp`
