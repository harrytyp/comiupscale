# BEFUND 53o – warum erreicht obj114 in Raum 11 hoechstens vis=43328?

Branch `fix/lane-b53o` auf `main` = `77371986`. Keine neue Spielrunde; alle
Zahlen stammen aus `reports/konform/issue53/run_53m_slot60/` (Log + Dumps) und
`/opt/data/projects/comi-hd/work/dumps/hd_heal.log`.

## 1. Zaehlstelle

`scummvm/fork/engines/scumm/gfx.cpp:3286-3304` (Objektblock, `od.fl_object_index != 0`):

- `sw = MIN(od.width, visX - sx)`, `sh = MIN(od.height, visH - sy)` (`gfx.cpp:3284-3285`)
- Quelle ist **nicht** die Objektmaske, sondern der Vergleich des aktuellen
  8-Bit-Hauptscreens gegen die Vorlage:
  `curPix = vs->getBasePtr(sdX + sx + col, sy + row + sdTop)` gegen
  `cleanPix = _hdCleanBackground.getBasePtr(sx + col, sy + row)`
  (`gfx.cpp:3295-3298`), nur wo `_hdCleanValid[pos]` gilt.
- Sparse-Sampling Schritt 4, danach `visiblePixels *= 16` (`gfx.cpp:3289-3304`).
- Gate: `visiblePixels > sw * sh / 4` (`gfx.cpp:3331` und `gfx.cpp:3365`).

`sw=640 sh=472` => `need = 640*472/4 = 75520`; im Log steht genau das.

## 2. Brettflaeche aus den Dumps

```bash
cd /opt/data/worktrees/comi-b/reports/konform/issue53/run_53m_slot60/dumps
python3 - <<'PY'
from PIL import Image
import numpy as np
def A(p): return np.asarray(Image.open(p).convert('RGB')).astype(int)
pre=A('r00025.ppm'); post=A('r00036.ppm')   # frame 78 (vor i) / frame 111 (nach i)
d=np.abs(pre-post).max(axis=2); m=d>40
ys,xs=np.nonzero(m)
print('changed>40',int(m.sum()),'of',m.size,'frac %.2f%%'%(100*m.mean()))
print('bbox x[%d..%d] y[%d..%d]'%(xs.min(),xs.max(),ys.min(),ys.max()))
r=m[:472,:640]
print('Brettrechteck 640x472: %d von %d = %.2f%%'%(int(r.sum()),r.size,100*r.mean()))
PY
```

Ergebnis:

```text
changed>40 245634 of 307200 frac 79.96%
bbox x[4..634] y[0..464]
Brettrechteck 640x472: 245634 von 302080 = 81.31%
```

Das 8-Bit-Brett fuellt das Rechteck also praktisch aus (81,31 % der Pixel
aendern sich um >40, Bounding-Box 4..634 / 0..464). Es ist **kein** Teilbild
und wird nicht durch Kamera/Close-up beschnitten: `dumps/cam.txt` zeigt in
allen Zeilen `0 0 640 480 fg=... cw=640x480 maskpx=0`, das Brettobjekt ist
640x472 an (0,0) (`INVBOARD ... sw=640 sh=472`; `sx=0`, `sy=0`).

Damit stehen sich gegenueber: tatsaechlich ~245634 geaenderte 8-Bit-Pixel
gegen `visiblePixels <= 43328` (~14,3 % von 302080). Die Zaehlung sieht also
nur rund ein Sechstel dessen, was das 8-Bit-Bild zeigt.

## 3. Woher kommen die 43328?

Nicht vom Brett. Aus `hd_state.log`:

```text
vor  Taste i (F<81):  max vis=43328 bei frame=23
nach Taste i (F>=81): max vis=13216 bei frame=93
```

Der Spitzenwert 43328 tritt **vor** dem Oeffnen auf (frame 23 und 79), wenn
das Brett noch geschlossen ist. Die Werte zyklisch 24752..43328 in F=14..80
sind die Animation des Raums 11 gegen die ruhende Vorlage (Periode ca. 28
Bilder, F=14..41 identisch zu F=42..69). Nach dem Oeffnen (Taste F=81,
`vis=0`) faellt der Wert auf 1664..13216 und bleibt dort – das Brett selbst
traegt **null** bei.

Der Mechanismus steht im Log `hd_heal.log` (Ende, unser Lauf):

```text
heal? geprueft=4800 anders=4136 (86.2%) top=0 cTop=0
heal? geprueft=4800 anders=22 (0.5%) top=0 cTop=0
heal? geprueft=4800 anders=48 (1.0%) top=0 cTop=0
```

Genau im Bild, in dem das Brett erscheint, meldet die Selbstheilung 86,2 %
Abweichung. Die Bedingung `anders * 10 > geprueft * 6` (>60 %) in
`gfx.cpp:2171` ruft `hdRefreshCleanBackground("heal")` (`gfx.cpp:2172`) auf.
Diese Funktion kopiert den **aktuellen** Hauptscreen – der das offene
8-Bit-Brett bereits enthaelt – in `_hdCleanBackground` (`gfx.cpp:1850-1888`).
Ab dem naechsten Bild vergleicht der Zaehler bei `gfx.cpp:3298` das Brett mit
sich selbst; die 86,2 % fallen auf 0,5 %. Deshalb kann `visiblePixels` nach
dem Oeffnen die 75520 nie mehr erreichen.

## 4. Urteil (eine Antwort)

**(a) Die Zaehlung ist falsch.** Nicht die Schwelle `sw*sh/4` ist fuer Raum 11
zu hoch, sondern ihre Bezugsgroesse `_hdCleanBackground` ist kontaminiert:
die Selbstheilung `gfx.cpp:2171-2172` uebernimmt genau in dem Bild, in dem das
Brett aufgeht (86,2 %>60 %), den Screen samt offenem Brett in die Vorlage, so
dass `curPix != cleanPix` (`gfx.cpp:3298`) fuer die Brettflaeche zu 0 wird.
Stattdessen muss die Vorlage bretfrei bleiben (Heilung nicht aus einem Bild
mit sichtbarem Inventarbrett aufnehmen bzw. das Brett vor dem Vergleich
ausblenden).

## 5. Kein Fix in diesem Lauf

Die Ursache ist belegt, aber die Aenderung ist kein Einzeiler mit
Vorher/Nachher-Zahl im selben Lauf: der Selbstheilungsblock kennt keinen
verlaesslichen "Inventar offen"-Zustand (`_hdInventoryOpen` wird in
`gfx.cpp:2101` jeden Frame auf `false` gesetzt und erst vom selben Zaehler
gesetzt, den er retten soll – zirkulaer).

Kandidat: in `gfx.cpp:2143-2172` die Heilung ueberspringen, solange der
8-Bit-Hauptscreen das Inventarbrett traegt (z. B. Heil-Vergleich auf die
Region ausserhalb des obj114-Rechtecks beschraenken, oder den echten
Inventar-Offen-Zustand des Scripts/`_userPut` statt der Pixeldifferenz
verwenden), damit `_hdCleanBackground` bretfrei bleibt und `gfx.cpp:3331`
das offene Brett tatsaechlich sieht. Ohne Messlauf keine Aenderung
eingecheckt.

## Belege

- `reports/konform/issue53/run_53m_slot60/hd_state.log` (INVKEY F=81, INVBOARD vis-Verlauf)
- `reports/konform/issue53/run_53m_slot60/dumps/{r,h}00025.ppm` (vor), `{r,h}00036.ppm` (nach)
- `reports/konform/issue53/run_53m_slot60/dumps/cam.txt`
- `/opt/data/projects/comi-hd/work/dumps/hd_heal.log` (letzte Zeilen: 86.2 % -> 0.5 % -> 1.0 %)
- Messausgabe: `reports/konform/issue53/run_53o_board_area.txt`
