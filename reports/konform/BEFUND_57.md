# BEFUND 57 – Absturz, wenn der Cursor an den oberen Bildrand kommt

Lane: `/opt/data/worktrees/comi-c`, Branch `fix/lane-c57a`, Basis `a40b9c96`.
Kein Push, kein Merge, kein Issue-Kommentar. Nur #57; #58 (Flimmern) ist nicht Teil
dieses Laufs.

## Ergebnis in einem Satz

Der Absturz kommt vom HD-Cursorobjekt-Pfad: bei negativem `hdY` (Cursor oberhalb
`hotspotY=25`) wurde `_hdComposite.getBasePtr(hdX, hdY+oy)` **vor** dem Pufferanfang
angesprochen und die Zeilenschleife schrieb dort hinein. Der Fix beschneidet jetzt
Quelle und Ziel links/oben und rechts/unten; bei Cursor am oberen Rand wird aus
`dst=(184,-100), 320x224` das beschnittene `src=(0,100), dst=(184,0), 320x124`.
Sichtbare Pixel bleiben unveraendert.

## Schreibstelle mit Zahlen

Datei `scummvm/fork/engines/scumm/gfx.cpp`, HD-Cursorobjekt-Zweig
`CURSOR_HD` (vor dem Fix bei ~5264, jetzt 5256 ff.).

Randfall `HD_MOUSE_AT=320,0` (Engine-Maus nach `/4`: `mpos=(80,0)`), Raum 87,
`scale=4` (`hdW=2560, hdH=1920`, `visW=640, visH=480`), Hotspot `(34,25)`:

| Groesse | Vorher | Nachher |
|---|---|---|
| `imageX/imageY` | `(46,-25)` | `(46,-25)` |
| `hdX/hdY` | `(184,-100)` | `(184,-100)` |
| Quellrechteck | `src=(0,0)`, `320x224` | `src=(0,100)`, `320x124` |
| Zielrechteck | `dst=(184,-100)`, `320x224` | `dst=(184,0)`, `320x124` |

Vorher zeigte der linkeste Zielpunkt auf
`-100*10240 + 184*4 = -1.023.264 Byte` vor `_hdComposite`-Pixel(0,0)
(Pitch `2560*4=10240`). 100 Zeilen lagen vor dem Puffer. Auf Windows trifft das
eine nicht zugeordnete Seite -> `0xc0000005`; auf Linux/X11 blieb der Prozess am
Leben (siehe Ehrlichkeit unten).

Horizontale Kante, `HD_MOUSE_AT=0,960` (`mpos=(0,240)`), `hdX=-136`:
Nachher `src=(136,0), dst=(0,860), 184x224` statt 136 Spalten vor dem Puffer.

## Zweiter Cursorpfad geprueft: nicht betroffen

`hdDrawCursorInto` (`gfx.cpp:1534`) rechnet ebenfalls `ox=(mx-hsx)*k`,
`oy=(my-hsy)*k`, klemmt aber bereits jeden Zielpunkt:
`if (ty < 0 || ty >= surf->h) continue;` (`gfx.cpp:1612` bzw. `1631`) und
`if (tx < 0 || tx >= surf->w) continue;` (`gfx.cpp:1636`). Negative `ox/oy`
werden dort also nur uebersprungen, nicht geschrieben. Nur der Objektzweig
(`_hdCursorObject > 0`) war ungeschuetzt.

## Fix

Minimal, nur dieser Zweig. `srcX/srcY` verschieben den Quellausschnitt, wenn
`dstX/dstY` negativ waeren; danach wird wie bisher an `hdW/hdH` beschnitten.
Kein Umbau des Cursorsystems, keine neuen Schalter. Die `CURSOR_HD`-Logzeile
gibt zusaetzlich `src=` und `dst=` aus, damit der beschnittene Randfall belegbar
ist.

```c
int srcX = 0, srcY = 0;
int dstX = (int)hdX, dstY = (int)hdY;
int hdObjW = (int)hdObjSurfPtr->w;
int hdObjH = (int)hdObjSurfPtr->h;
if (dstX < 0) { srcX = -dstX; hdObjW -= srcX; dstX = 0; }
if (dstY < 0) { srcY = -dstY; hdObjH -= srcY; dstY = 0; }
hdObjW = MIN<int>(hdObjW, (int)hdW - dstX);
hdObjH = MIN<int>(hdObjH, (int)hdH - dstY);
```

## Reproduktion (Linux/X11, ehrlich)

Laeufe mit `reports/konform/issue57/run_edge.sh`, Raum 87, `HD_TRACE_CURSOR_RGB=1`.
`HD_MOUSE_AT` ist in HD-Pixeln; die Engine-Maus ist der Wert `/4`
(`1280,960 -> 320,240`).

- `y=0` (`HD_MOUSE_AT=320,0`): **kein Absturz auf Linux**, `rc=0`,
  `HD_EXIT_AFTER` wird erreicht. Die `CURSOR_HD`-Zeile belegt aber die
  OOB-Rechnung (`hdPos=(184,-100)`, `sz=(320x224)`).
- `y=2`, `y=10`: ebenfalls `rc=0`, `my` landet durch das Warp bei 0 bzw. 2,
  `hdPos` bleibt negativ (`-100` bzw. `-92`).
- `x=0` (`HD_MOUSE_AT=0,960`): `rc=0`, `hdPos=(-136,860)`.

Linux stuerzt also nicht ab; der Beleg ist die Adresse vor dem Puffer, nicht ein
Crash. Windows ist der gemeldete Fall.

## Vorher/Nachher

- Cursor am oberen Rand, Ausschnitt NEAREST-4x, beschriftet:
  `reports/konform/issue57/BILD_57_vorher_nachher_rand.png`
- Cursor in Bildmitte, Ausschnitt NEAREST-2x:
  `reports/konform/issue57/BILD_57_mitte_vorher_nachher.png`

Pixelvergleich aus `make_bilder.py`:

| Vergleich | Ergebnis |
|---|---|
| Rand, sichtbarer Cursorbereich (Dump y=0..70) | `diffpix=0`, `bbox=None` |
| Mitte, ganze 1280x960-Flaeche, h00000..h00003 | je `diffpix=0`, `bbox=None` |

Der Fix entfernt nur die Schreibvorgaenge vor dem Puffer; das sichtbare Bild ist
am Rand und in der Mitte pixelgleich. Zusaetzlich weicht im VORHER-Lauf ein
32x18-Bereich am unteren Rand `(148,942)-(180,959)` ab (387 Pixel, fast schwarz
0..2 gegen 28,39,44), in allen vier Aufnahmen gleich; im Mittel-Lauf nicht. Das
passt zu einem Speicherschaden durch den unbeschnittenen Schreibvorgang, wird
aber nicht als alleiniger Beweis gewertet.

## Belege

- Messung/Zahlen: `reports/konform/issue57/messung.txt`
- Rohlogs: `reports/konform/issue57/raw/<tag>/{run.log,hd_state.txt}`
- Skripte: `reports/konform/issue57/run_edge.sh`, `make_bilder.py`
- Dumps: `reports/konform/issue57/{before,after_edge2,before_center,after_center}/`
