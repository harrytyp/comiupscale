# BEFUND 35 - Cursor-Glitch: vier Symbole aus einer 80x56-Surface

**Ergebnis (Stand 2026-12-04): reproduziert auf dem Linux-Build.** Der Zustand
vor dem ersten Klick zeigt nicht einen Cursor, sondern eine 80 Pixel breite
Cursor-Surface mit vier kleinen Symbolen in einer weissen 80x14-Zeile. Genau das
ist auf `cursor-glitch-report.jpg` und `cursor-glitch-zoom.png` zu sehen. Die
Surface wird in voller Breite gezeichnet.

Damit ist der Satz aus dem ersten Befund "auf dem Linux-Build nicht
reproduzierbar" widerlegt. Die dortige Messung hatte einen spaeteren Frame nach
dem Mausereignis betrachtet und den 80x14-Streifen als eine Pfeilform gedeutet.
Der Zustand davor, `h00000` ohne Klick, zeigt die vier Zellen.

Ein Fix wurde nicht eingebaut. Die Messung belegt die Ursache (Vollbreiten-Blit
einer mehrzelligen Surface), aber nicht, welche Zelle oder welches HD-Asset
stattdessen gezeichnet werden soll. Diese Stelle bleibt ausdruecklich offen.

## 1. Deterministischer Zustand vor dem ersten Klick

Eigener Xvfb `:96`, Produktionspack unveraendert (`hd` zeigt auf
`/opt/data/local/comi-hd-repo/comi-hd-final/hd`), kein Klick. Die Maus wird erst
nach der ersten Aufnahme gesetzt, deshalb steht der Cursor in `h00000` noch an
der Startposition:

```
cd /opt/data/worktrees/comi-c/run
DISPLAY=:96 JEV_CMD_FIFO=/opt/data/tmp/jev_cmd_comi-c.fifo \
  HD_CAPTURE_ROOM=9 HD_DUMP_SEQ=1 HD_MOUSE_AT=1280,960 \
  HD_CURSOR_BLIT_DUMP=/opt/data/worktrees/comi-c/reports/konform/issue35/blit_noclick \
  HD_EXIT_AFTER_SHOTS=3 \
  /opt/data/worktrees/comi-c/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=9 comi
```

Ergebnis: `rc=0`, drei HD-Aufnahmen. `h00000` ist die erste Aufnahme vor dem
ersten Klick. Erst danach steht `FRAMESTATE mx=320 my=240`; in `h00000` gilt
noch die Spielstartposition `mx=104 my=56`. Das ist der Zustand, den George22x
als Glitch beim Start meldet.

Belege im Lane-Verzeichnis:

- `reports/konform/issue35/h00000_fresh_noclick.png` (volle Aufnahme)
- `reports/konform/issue35/h00000_cursor_band_zoom.png` (Weissband 5x)
- `reports/konform/issue35/h00000_cursor_crop_zoom.png` (linke obere Ecke)
- `reports/konform/issue35/run_fresh_noclick.log` (CURSORBLIT/CURSORDATA)
- `reports/konform/issue35/run_fresh_noclick.cursor_trace.log` (FRAMESTATE,
  WAITCURSOR, CURSOR_SET der ersten Frames)

## 2. Messung der Cursor-Surface

Die Surface wurde mit dem vorhandenen `HD_CURSOR_BLIT_DUMP` als BMP je neuem
Hash abgelegt: `cursor_000001_d44230a2.bmp` und `cursor_000002_77a0f246.bmp`.
Beide sind identisch aufgebaut, nur der Farb-/Alpha-Schatten unterscheidet sich.

| Merkmal | Wert |
|---|---|
| Breite | 80 Pixel |
| Hoehe | 56 Pixel |
| Format | RGBA, 32 Bit, 4 Byte pro Pixel |
| deckende Pixel | 1098 |
| Bounding-Box der deckenden Pixel | x=0..79, y=0..13 |
| Inhalt | eine weisse Zeile 80x14 mit vier dunklen Symbolen |
| Zellen | 4, Zellbreite 20 Pixel, Zellinhalt jeweils etwa 20x14 |
| Symbolpositionen (BMP) | x=7..11, 27..31, 47..51, 67..71; y=4..8 |
| wird in voller Breite gezeichnet | ja |

Das Makro `measure_cursor35.py` gibt genau diese Zahlen aus
(`messung_cursor35.txt`):

```
cursor_000001_d44230a2.bmp size=80x56 mode=RGBA bytes_per_pixel=4 opaque=1098 bbox=(0, 79, 0, 13) components=1
cursor_000002_77a0f246.bmp size=80x56 mode=RGBA bytes_per_pixel=4 opaque=1098 bbox=(0, 79, 0, 13) components=1
```

Im Komposit `h00000` liegt das Weissband bei x=140..299, y=62..89. Die Aufnahme
ist gegenueber dem HD-Komposit halbiert (1280x960 statt 2560x1920), also sind das
nativ 80x14 Pixel, die volle Surface-Breite. Darin liegen vier dunkle
Komponenten mit 40 Pixeln Abstand im Dump, also 20 Pixel Abstand nativ:

```
h00000 band (140, 300, 62, 90) white_frac=0.946
h00000 dark components: [(234,241,70,77,48), (274,281,70,77,40),
                         (154,161,72,79,40), (194,201,72,79,44)]
```

Das sind die vier Symbole aus dem Screenshot. Ein einzelner Cursor waere eine
Zelle breit; gezeichnet werden 80 Pixel, also alle vier.

## 3. Zeichnstelle im Code

| Aufgabe | Datei:Zeile | Befund |
|---|---|---|
| Cursor ins HD-Komposit | `engines/scumm/gfx.cpp:4666-4667` | ruft `hdDrawCursorInto(&_hdComposite, _hdScale, _mouse.x, _mouse.y)` |
| Cursor-Zeichner, volle Breite | `engines/scumm/gfx.cpp:1384-1392` | `ox=(mx-hsx)*k`, `oy=(my-hsy)*k`; Schleifen `y<ch`, `x<cw` malen die ganze Surface, keine Zellauswahl |
| Engine setzt Cursor-Surface | `engines/scumm/cursor.cpp:557-582` | `CursorMan.replaceCursor(cursor, width, height, ...)` mit `width=_cursor.width`, `height=_cursor.height` |
| Backend blittet volle Breite | `backends/graphics/surfacesdl/surfacesdl-graphics.cpp:2360-2379` | `w=_mouseCurState.w`, `rW=w*cursorScale`; die ganze Surface wird skaliert und geblittet |
| HD-Wartesymbol 320x224 | `engines/scumm/gfx.cpp:2672-2678` | nur fuer Objekt 257, ersetzt die Surface durch `system-wait-icon` |
| HD-Cursor-Filter | `engines/scumm/cursor.cpp:804-812` | nur `img==257` oder Inventarobjekte werden HD-Cursor; Objekt 105 faellt bewusst heraus |

Der Cursor-Trace der ersten Frames zeigt die Reihenfolge:

```
F=0 WAITCURSOR an frame=0 room=9 t=2305 sz=320x224
F=0 WAITCURSOR aus frame=0 room=9 t=2846 bleibt=0
FRAMESTATE t=3241 mx=320 my=240 ...
F=1 CURSOR_SET img=105 room=3 idx=2 mouse=(320,240)
```

Vor dem ersten Klick setzt das Spiel also das Wartesymbol 257, danach den
Systemcursor 105. Beim Start ist das Wartesymbol laut `run_fresh_noclick.log`
aber nicht die 320x224-HD-Fassung, sondern die 80x56-Surface aus dem
8-Bit-Pfad: `CURSORDATA w=80 h=56 bpp=4`, `CURSORBLIT 1 ... w=80 h=56`.
Objekt 105 wird wegen des Filters in `cursor.cpp:804` nicht durch das HD-Asset
ersetzt. Deshalb erreicht die 80x56-Surface den Systemcursor und wird dort
vollbreit gezeichnet.

## 4. Ursache und offene Stelle

**Belegte Ursache:** Die sichtbare Cursor-Surface ist eine 80x56-Surface mit vier
horizontalen Zellen zu je 20 Pixeln. Sowohl der HD-Zeichner
(`gfx.cpp:1386-1392`) als auch der SDL-Cursor (`surfacesdl-graphics.cpp:2360-2379`)
arbeiten mit der vollen Breite 80. Es gibt in diesem Pfad keine Auswahl einer
einzelnen Zelle. Damit erscheinen alle vier Symbole nebeneinander, genau wie im
Screenshot.

**Nicht belegt und deshalb kein Fix:** Welche der vier Zellen die richtige ist
oder ob stattdessen das HD-Asset 105 gezeichnet werden soll, folgt aus dieser
Messung nicht. Das HD-Asset `hd/objects/0003_system-cursor-icon_0000.png` ist
320x224 und wird vom Code wegen des Kommentars in `cursor.cpp:797-803` bewusst
nicht verwendet; ob es inzwischen brauchbar ist und welcher Hotspot gilt, wurde
hier nicht gemessen. `hd/` wurde nicht angefasst.

## 5. Verhaeltnis zum ersten Befund

Der erste Befund bleibt in seinen Einzelmessungen gueltig (37 Pixel Differenz,
maximal 6 Stufen je Kanal, Summe 24 zwischen den beiden Hashes). Seine Deutung
war falsch:

- `h00000` ist nicht sauber. Im Zustand vor dem ersten Mausereignis enthaelt es
  das 80x14-Weissband mit vier Symbolen.
- Der Inhalt ist keine einzelne Pfeilform, sondern vier Zellen einer
  Sprite-Zeile.
- Die Aussage "nicht reproduzierbar" gilt nur fuer die spaeteren Frames nach
  dem Mausereignis, nicht fuer den Startzustand aus dem Screenshot.

## 6. Reproduktion und Nachrechnen

```
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue35/measure_cursor35.py

grep -E 'CURSORDATA|CURSORBLIT' reports/konform/issue35/run_fresh_noclick.log | head
grep -E 'FRAMESTATE|CURSOR_SET|WAITCURSOR' reports/konform/issue35/run_fresh_noclick.cursor_trace.log
```

Packstand vor und nach dem Lauf, ohne Umhaengen:
`readlink hd` = `/opt/data/local/comi-hd-repo/comi-hd-final/hd`, drei md5
unveraendert:

```
a0ba42835021acf1a56f8ffb9f9c3ad7  hd/objects/0069_guybrushs-animation-coffin_0003.png
1dc45664c68ead9db08e997a04f8129f  hd/objects/0082_snow-dia-fuse_0000.png
666db76fd045b725850b335479009d68  hd/objects/0015_town-flyer_0001.png
```

## 7. Dateien

- `reports/konform/issue35/cursor_000001_d44230a2.bmp`
- `reports/konform/issue35/cursor_000002_77a0f246.bmp`
- `reports/konform/issue35/h00000_fresh_noclick.png`
- `reports/konform/issue35/h00000_cursor_band_zoom.png`
- `reports/konform/issue35/h00000_cursor_crop_zoom.png`
- `reports/konform/issue35/run_fresh_noclick.log`
- `reports/konform/issue35/run_fresh_noclick.cursor_trace.log`
- `reports/konform/issue35/measure_cursor35.py`
- `reports/konform/issue35/messung_cursor35.txt`
