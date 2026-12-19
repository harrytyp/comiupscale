# Issue #35 – Cursorzelle: vier Zellen sind kein Zustands-Sheet

Stand 2026-12-19, Rolle coder, Branch `fix35-cursorzelle` von `origin/main`
(`25f1def6`). Kein Build, kein Emulator-/Sichtlauf, kein Vision-Gate in dieser
Rolle; die Pruefzeilen fuer die Build-Lane stehen unten. Fremde
Arbeitsbaum-Aenderungen (`scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat`,
`opencode.json`, `run/`) blieben unberuehrt und sind nicht im Commit.

## Ergebnis

Die 80x56-Cursorflaeche ist **kein vierzelliges Zustands-Sheet**. Die vier
20-px-Zellen sind die vier Quellzeilen eines 8-Bit-Cursor-Puffers, die im
HD-Modus durch einen Formatfehler zu je einer 32-Bit-RGBA-Zeile gefaltet
werden. Eine Zuordnung "Zelle 0..3 -> Cursorzustand" existiert in der Engine
nicht; ein Zuschneiden auf eine Zelle waere deshalb ein Zufallspatch und
wuerde nur ein Viertel eines gefalteten Zeilenblocks zeigen.

Behoben ist die Ursache an der Quelle: `ScummEngine_v7::updateCursor()` meldet
den 1-Byte-Cursor (`_grabbedCursor`, Palettenindizes) im HD-Modus als
`CLUT8` statt als 32-Bit-Screenformat. Zusaetzlich nutzt der HD-Cursor-Fallback
in `gfx.cpp` die aktuelle Spielpalette, wenn keine Cursor-Palette gestapelt ist.

## 1. Cursorzustaende aus den Spieldaten (zwei Zustaende)

Offline aus `release/linux/game/COMI.LA0`, Raum 3, Objekt 105
`system-cursor-icon` (IMHD 80x56, `image_count=2`; BOMP-Bild 1 bei OFFS 16,
BOMP-Bild 2 bei OFFS 482; `hdPackState(1)=0`, `hdPackState(2)=1`):

| Cursorzustand | Skript-Index | HD-Pack | Groesse | deckende Pixel | Bbox deckend | Farbe |
|---|---:|---:|---|---:|---|---|
| Hand weiss | 1 | `_0000` | 80x56, 1 Byte/px CLUT8 | 173 | x=27..42, y=16..34 | Index 15 (+ Index 0 Kontur) |
| Hand rot | 2 | `_0001` | 80x56, 1 Byte/px CLUT8 | 173 | x=27..42, y=16..34 | Index 9 (+ Index 0 Kontur) |

Beide Zustaende sind je **ein** zusammenhaengendes Hand-Symbol in der Mitte
des 80x56-Feldes; Hotspot laut Spur/IMHD `(34,25)`. Die frueheren Dumps
`reports/konform/issue35/cursor_000001_d44230a2.bmp` und
`cursor_000002_77a0f246.bmp` sind dagegen je 80x56 **RGBA (4 Byte/px)** mit
vollem Inhalt nur in y=0..13 und vier Zellen a 20 px:

| Zelle | Spalten im Dump | Glyph-Bbox lokal | Zustand |
|---:|---|---|---|
| 0 | 0..19 | x=7..10, y=4..8 | keiner; gefaltete Quellzeile |
| 1 | 20..39 | x=7..10, y=4..8 | keiner; gefaltete Quellzeile |
| 2 | 40..59 | x=7..10, y=4..8 | keiner; gefaltete Quellzeile |
| 3 | 60..79 | x=7..10, y=4..8 | keiner; gefaltete Quellzeile |

Beide Dumps zeigen dasselbe Zellraster; sie unterscheiden sich nur in 37
Pixeln (Farb-/Alpha-Schatten aus Index 15 vs. 9, max. Summe 24).

## 2. Messbeleg fuer die Faltung

Der Cursorpuffer ist 80x56 Bytes = 4480 Bytes. `ScummEngine_v7::updateCursor`
uebergab ihn mit `_system->getScreenFormat()`. Im HD-Modus ist das nach
`scumm.cpp:1599` 32-Bit-RGBA (4 Byte/px). `CursorMan.replaceCursor` liest
damit 80 Pixel * 4 Byte = 320 Byte je Zeile:

- 320 Byte/Zeile = 4 Quellzeilen * 80 Byte -> aus 56 Quellzeilen werden
  56 / 4 = **14 Ausgabezeilen** (Inhalt y=0..13, wie gemessen).
- Innerhalb einer Ausgabezeile wird jede Quellzeile zu 80/4 = **20
  Ausgabepixeln** -> vier Zellen a 20 px (vier gefaltete Quellzeilen).
- Die Hand liegt in der Quelle bei x=28..41, y=17..32; /4 ergibt die
  beobachtete Glyph-Lage x=7..10, y=4..8 in jeder Zelle.

Gegenprobe: Faltet man Bild 2 (CLUT8 80x56) genauso als 80x56-RGBA mit
Zeilenpitch 80*4, stimmen **1119 von 1120** Pixeln der genutzten 14x80-Flaeche
exakt mit `cursor_000002_77a0f246.bmp` ueberein (einzige Abweichung ein
Randbyte an x=7,y=8 aus dem Pufferrand). Fuer die Vermutung "vier Frames"
gibt es damit keinen Beleg; die Zellen sind Positionsartefakte derselben
Quellzeilen.

## 3. Codeaenderung

- `scummvm/fork/engines/scumm/cursor.cpp`, `ScummEngine_v7::updateCursor`:
  `format = (_bytesPerPixel == 1) ? createFormatCLUT8() : _system->getScreenFormat()`.
  Damit bleibt der 8-Bit-Cursor im HD-Modus 1 Byte/px und wird nicht mehr als
  RGBA gefaltet. Hotspot und Cursorposition bleiben unveraendert.
- `scummvm/fork/engines/scumm/gfx.cpp`, `hdDrawCursorInto`: nimmt
  `_currentPalette` als Fallback, wenn `CursorMan` keine Cursor-Palette
  liefert (COMI V8). Sonst wuerde der korrekte 1-Byte-Cursor im Fallback
  magenta (0xFF00FF) statt in Palettenfarbe gezeichnet.

Kein neuer `getenv`-Name, kein neues `-D`, keine Aenderung in `hd/`, kein
`fix35-cursorblank`-Commit angefasst.

`grep -c 'getenv' scummvm/fork/engines/scumm/gfx.cpp` vorher: `21`, nachher:
`21`.

## 4. Sollwerte fuer die Build-/Sichtlane (nicht in der Coder-Rolle gelaufen)

1. Build-Wrapper bauen (`rc=0`), `harness/regress.py` (`Exit 0`).
2. Frischer Sichtlauf Raum 9 ohne Klick mit
   `SICHT_OUT="$PWD/reports/sicht/35-cursorzelle" bash /opt/data/projects/comi-hd/autopilot/sicht.sh 35 9`.
3. Cursor-Dump (vor/nach A/B) muss fuer die beiden Zustaende 80x56 mit
   **1 Byte/px CLUT8** zeigen (nicht 4 Byte/px RGBA, nicht 4 Zellen a 20 px);
   die Hand ist je Zustand ein einzelnes Symbol, Bbox x=27..42, y=17..32.
4. Im Fenster `110,40,240,150` erwartet: dunkle Komponenten im weissen Band
   4 -> 1 (Hand bei Hotspot `(34,25)`; im 1280x960-Dump bei `mx=104,my=56`
   unveraendert `(140,62)` wie vorher, erwartete Verschiebung 0 px).
5. Vision-Gate ist bis `2026-12-21T10:30:40Z` `RATE_LIMITED`; Aufruf auslassen
   oder Exit 2 dokumentieren, keine Abnahme behaupten.
6. Falls `fix35-cursorblank` (`showMouse`-Guard) parallel relevant ist: er
   bleibt ungemergt/ungeschrieben; dieser Fix behebt die Sheet-Ursache
   unabhaengig davon, weil der gezeichnete Cursorinhalt jetzt korrekt ist.

## 5. Naechste Messung

Falls nach dem Fix im Sichtlauf noch mehr als ein Symbol im Cursorfenster
steht: `HD_CURSOR_BLIT_DUMP` erneut mit beiden Zustaenden (Hand weiss Index 1,
Hand rot Index 2) aufnehmen und `CURSORDATA`/`CURSORBLIT` mit `bpp` und
`w/h` vergleichen. Erwartet wird `w=80 h=56 bpp=1`; steht dort wieder `bpp=4`,
ist der Puffer erneut im Screenformat statt CLUT8 registriert.
