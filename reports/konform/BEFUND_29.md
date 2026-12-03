# BEFUND 29 – Schatten unter Figuren sind braun statt transparent

**Ergebnis:** In Raum 44 (Strand mit Kanone) ist der Schatten unter Guybrush ein
**Kostuem-Schatten** (`_shadowMode == 3`), kein Blast-Objekt. Im 8-Bit-Bild ist er
durchscheinend, weil der Zeichner die Palettenindizes < 8 ueber
`_shadowTable[(stufe << 8) + Hintergrundindex]` auf eine abgedunkelte Fassung des
Bodens abbildet. Die HD-Kostuemtextur enthaelt dagegen einen festen Braunwert aus der
Extraktion. Fuer Guybrush ist diese Flaeche im Pack bereits auf Alpha 0 gesetzt; die
Engine liess an diesen Stellen aber den 8-Bit-Schatten stehen (`a0keep8`). Der Fix
erkennt die Schattenpunkte exakt ueber die Schattenpalette und dunkelt stattdessen den
HD-Hintergrund mit demselben Helligkeitsverhaeltnis ab. Damit ist der Schatten
transparent und traegt keine eigene Farbe.

## 1. Raumwahl und Beleg aus dem Originalbild

Raum **44** ist der Strand mit der Kanone. Guybrush steht dort statisch auf
`x=366,y=300` (Log `JEV EGO` in jedem Frame). Im 8-Bit-Referenzbild (`r*.ppm` aus dem
Aufnahmelauf) liegt sein Schatten im Fenster `x 295..331, y 284..311`:

```
8-Bit-Schattenfenster   Mittel (167,140,74)   62 verschiedene Farben
Boden darueber          Mittel (202,174,92)   31 verschiedene Farben
```

Der Schatten ist also nicht eine deckende braune Flaeche, sondern eine dunklere,
strukturierte Fassung des Bodens. Die haeufigste Schattenfarbe `(167,151,83)` ist die
abgedunkelte Variante der haeufigsten Bodenfarbe `(231,195,79)`; daneben stehen viele
weitere abgedunkelte Bodenfarben. Genau das erwartet der Schatten-Palettenweg.

## 2. Ursache im Code

**Zeichenweg:** Die Akteure in Raum 44 tragen `_shadowMode = 3` (Log
`AKTEUR ai=1 akos=2 sichtbar=1 schatten=3`). In `base-costume.cpp:348` bis
`base-costume.cpp:369` gilt fuer COMI:

```cpp
} else if (_shadowMode == 3) {
    ...
    } else if (pcolor < 8) {
        skipColumn = (lastColumnX == compData.x);
        pcolor = (pcolor << 8) + *dst;
        pcolor = _shadowTable[pcolor];
    }
}
```

Die Schattenpunkte des Cels sind Palettenindizes `< 8`. Statt ihrer Kostuemfarbe wird
der **Hintergrundindex `*dst`** durch `_shadowTable` geschickt. Deshalb ist der
Schatten im Original halbtransparent: Der Boden bleibt als Textur sichtbar, nur
abgedunkelt. Die Deckkraft kommt also nicht aus einem Alpha-Kanal, sondern aus der
Schattenpalette (`_shadowPalette`, 8 Stufen x 256 Hintergrundfarben).

**Kein Blast-Objekt:** `blastShadowObject` wuerde ein Objekt mit Mode 3 in die
Blast-Queue legen (`script_v8.cpp:1228`). In Raum 44 ist die Blast-Queue leer; es gibt
im ganzen Lauf keine `BLAST_DUMP ... mode=3`-Zeile. Der Schatten steckt im
Kostuem-Cel.

**Warum er braun wird:** Die HD-Kostuem-PNGs wurden aus dem gerenderten 8-Bit-Bild
gewonnen. Die Schattenflaeche liegt dort als fester Braunwert `(153,52,3)` in der
Textur. Fuer Guybrush hat das Pack diese Flaeche bereits auf Alpha 0 gesetzt
(357 Frames, u. a. `aframe_0` und `aframe_22`). Die Engine behandelt Alpha 0 aber als
"hier ist das Kostuem durchsichtig": Sie liest den 8-Bit-Punkt darunter und liess ihn
stehen, wenn er sich vom sauberen Hintergrund unterscheidet. Fuer `akos=2, cel=22`
sind das je Bild **5600** Punkte (`a0keep8`), also der alte 8-Bit-Schatten in
Palettenbraun. Alternativ wurde an Stellen innerhalb des Akteursrechtecks der reine
HD-Hintergrund zurueckgeholt; dann fehlte der Schatten ganz.

## 3. Fix

In `gfx.cpp` im Alpha-0-Zweig des Kostuempfads (`gfx.cpp:3916` bis `gfx.cpp:3968`):

1. Der aktuelle 8-Bit-Punkt `curP` und der saubere Hintergrundpunkt `cleanP` werden
   verglichen.
2. Es wird geprueft, ob `curP` exakt ein Schatten von `cleanP` ist:
   `_shadowPalette[(stufe << 8) + cleanP] == curP` fuer eine Stufe 0..7.
3. Nur im unteren Kostuemrand nahe der Fusslinie (`maskY >= shadowMinY`,
   `gfx.cpp:3593`, 16 Achtbitpunkte Toleranz) und nur wenn kein fremder Akteur den
   Punkt besitzt, wird der Punkt als Schatten behandelt.
4. Statt den 8-Bit-Punkt stehen zu lassen, wird der **HD-Hintergrund** an dieser Stelle
   mit demselben Helligkeitsverhaeltnis abgedunkelt und in die Komposition
   geschrieben. Der Punkt wird in der Alpha-Maske markiert, damit ihn der 8-Bit-Rest
   nicht wieder ueberschreibt.

Schalter fuer den A/B-Vergleich: `HD_NO_SHADOWBLEND=1` stellt das alte Verhalten her.
Der Fix aendert nichts am 8-Bit-Puffer (`r*.ppm` vorher/nachher punktgleich).

Zusatz fuer reproduzierbare Aufnahmen: `HD_DUMP_DIR` wird jetzt tatsaechlich
ausgewertet (`gfx.cpp:4702`). Der Schalter steht bereits in
`docs/DEBUG-FEATURES.md`, fehlte aber im Code; ohne ihn schreiben parallele Laeufe in
denselben globalen Ordner.

## 4. Messung

Aufnahmelauf Raum 44, `HD_FIXED_DELTA=20`, `HD_CAPTURE_FRAME=1`,
`HD_CAPTURE_STEP=20`, `HD_EXIT_AFTER=110`, gleiche Frame-Nummern in beiden Laeufen
(`frames.txt`: 20, 40, 60, 80, 100). Vergleich der `h*.ppm` (Komposit/2):

```
Vergleich alt (HD_NO_SHADOWBLEND=1) gegen Fix:
  ausserhalb des Schattenfensters   0 Pixel
  im Schattenfenster              1530 Pixel
Fenster                     x 590..663, y 568..623 (nur der Schatten)
Luma vorher (alt)           146,7
Luma nachher (Fix)          129,5
8-Bit-Vorlage               150,7
```

Ausserhalb des Schattenfensters aendert sich nichts (ein einzelner Ausreisser bei
`x=942,y=506` in zwei Frames, ausserhalb des Schattens). Die Zahl der als Schatten
erkannten Punkte im Lauf:

```
ai=1 akos=2 cel=22   a0=29620
  alt:  a0bg=24014  a0keep8=5600  a0schatten=0
  neu:  a0bg=21634  a0keep8=605   a0schatten=7375
```

`a0keep8` faellt also von 5600 auf 605; die verbleibenden 605 sind keine
Schattenpunkte (Palettenpruefung greift dort nicht).

## 5. Sichtpruefung

```
SICHT_BIN=/opt/data/worktrees/comi-c/scummvm/fork/build-x11/scummvm \
  bash /opt/data/projects/comi-hd/autopilot/sicht.sh 29 44 350,90 14
```

Erzeugt `reports/sicht/29/{8bit,hd,diff}.png` und `index.html`. Im HD-Bild liegt das
Schattenfenster (`x 1180..1327, y 1136..1199`; das Sichtfenster zeigt den oberen
linken Ausschnitt des 4x-Komposits):

```
               Mittel              Luma
8-Bit-Original (181,150,75)         151
HD vor Fix     (199,161,82)         163
HD nach Fix    (185,150,76)         152
```

Der HD-Schatten trifft damit die Helligkeit des Originals, statt heller (Fix fehlt)
oder braun (8-Bit-Flaeche) zu sein.

## 6. Grenzen

- Der Fix setzt voraus, dass die HD-Textur an der Schattenstelle durchsichtig ist
  (Alpha 0), wie im ausgelieferten Guybrush-Pack. Eine HD-Textur, die den Braunwert
  noch **deckend** enthaelt, wird weiterhin deckend gezeichnet; solche Assets muessen
  wie in `hd/costumes` auf Alpha 0 gesetzt werden.
- Die Erkennung ist auf den unteren Kostuemrand begrenzt. Das ist Absicht: Nur dort
  ist ein Bodenschatten zu erwarten, und grosse transparente Flaechen (Segel, Hand in
  Raum 89) werden nicht zufaellig abgedunkelt.
