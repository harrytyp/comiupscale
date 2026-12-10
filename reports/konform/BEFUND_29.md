# BEFUND 29 – Messlauf 2026-12-10 (Lane comi-b, nur Messung, kein Fix)

**Frage:** (a) Teil des Costumes, (b) separates Objekt oder (c) Engine-Effekt –
und hat die ausgelieferte HD-Schattentextur Alpha?

**Antwort mit Belegen:** Der Schatten ist **(a) im Kostüm-Cel enthalten UND
(c) als Engine-Effekt gerendert** – er ist kein separates Objekt und keine
eigene Textur. Die HD-Textur trägt die Schattenfläche als **deckendes Braun
(0,00 % transparent)**; was im HD-Bild vor der Braunfläche schützt, ist eine
Sonderbehandlung in der Engine (Brown-Skip + ShadowBlend), die bereits im
Basis-Branch steckt (Commit `d6f3039b`). Reine Costume-Alpha kann mit dem
ausgelieferten Pack nicht funktionieren, weil die Schattenfläche gar kein
Alpha<255 enthält (Zahl unten).

## 1. Wie COMI den Schauschatten zeichnet (Code)

- Der Akteur bekommt `_shadowMode = 3`; der Renderer erhält die
  Schattentabelle: `scummvm/fork/engines/scumm/actor.cpp:2649-2651`
  (`bcr->_shadowMode = _shadowMode; bcr->_shadowTable = _vm->_shadowPalette;`).
- Im AKOS-Zeichner (`base-costume.cpp:348-370`, `_shadowMode == 3`, Nicht-16bit):
  Schattenpunkte sind Palettenindizes `pcolor < 8`; es gilt
  `pcolor = (pcolor << 8) + *dst; pcolor = _shadowTable[pcolor];`
  (`base-costume.cpp:367-370`). `*dst` ist der **Hintergrundindex im
  Zielpuffer** – der Schatten ist also eine abgedunkelte Kopie des Bodens,
  keine eigene Farbe. Die Deckkraft kommt aus der Schattenpalette, nicht aus
  Alpha. (Für HE≥90 ersetzt `xmap[]` den Pfad, `base-costume.cpp:361-366`;
  COMI ist davon nicht betroffen.)
- **Kein separates Objekt:** Der Blast-Pfad setzt `bdd.shadowMode = eo->mode`
  aus dem Objekt-Modus (`object.cpp:1939-1943`) – das betrifft Blast-Objekte,
  nicht den Akteur-Schatten. Im Messlauf Raum 44 ist die Blast-Spur leer:
  `grep -ac BLAST_DUMP reports/konform/issue29/run_alt/hd_state.log` → `0`.
- Logzeile des Laufs (Raumwahl unten): `F=0 JEV EGO: actor=1 x=366 y=300 room=44`
  (in `reports/konform/issue29/run_alt/hd_state.log`). Die detailliertere
  `AKTEUR ... schatten=%d`-Zeile (`gfx.cpp:4063-4066`, Format mit
  `_shadowMode`) ist hinter `HD_SPY` gegated und schreibt in einen
  globalen Pfad (`gfx.cpp:4058-4060`) – in diesem Lauf nicht aktiviert;
  **offen**: `schatten=3` im Log nicht direkt reproduziert, nur über Codepfad.

## 2. Ausgelieferte HD-Textur: Alpha-Anteil der Schattenfläche

Es gibt **keine separate Schattentextur**: `ls run/game/hd/costumes | grep -ci shadow` → `0`.
Der Schatten steckt im Guybrush-Cel `LFLF_0001_AKOS_0002_aframe_22.png`.
Nachrechenbar mit `python3 reports/konform/issue29/count29.py`:

```
LFLF_0001_AKOS_0002_aframe_22.png mode=RGBA size=332x856 total=284192
  alpha0=110360 (38,83%) alpha255=152060 alphaMitte=21772
  braunPraedikat(Farbe)=21140 davon alpha255=19896 alpha0=0 alphaMitte=1244
  -> transparenter Anteil in Braunflaeche: 0,00% ; deckend: 94,12%
  braun+deckend letzte64Zeilen=14127 oberesDrittel=97
```

Das Braun-Prädikat ist der Farbwertebereich der Engine selbst
(`140<=R<=205, 30<=G<=80, B<=15`, `gfx.cpp:4682`). Befund: Die
Schatten-Braunfläche (21140 px) enthält **0 transparente Pixel**; 94,12 %
sind voll deckend. Das Braun sitzt an den Füßen: 14127 der deckenden
Braunpixel liegen in den letzten 64 Zeilen, nur 97 im oberen Drittel –
der Farbtest fängt also nicht primär Haar. `aframe_0` ebenso:
15762 Braunpixel, 1 transparent (0,01 %), 92,28 % deckend. Die Textur als
Ganze hat zwar 38,83 % Alpha-0 (Hintergrund des Rects), die
Schattenfläche selbst aber keine.

## 3. HD-Bild heute: Engine-Sonderbehandlung statt Textur-Alpha

Zwei Pfade in `gfx.cpp` (Basisstand inkl. `d6f3039b`, hier **nicht** neu
eingebaut, nur gemessen):

1. **Brown-Skip** (`gfx.cpp:4671-4688`): Bei `_shadowMode == 3` wird ein
   deckender Braunpunkt (Prädikat wie oben) im Fußbereich
   (`maskY >= shadowMinY`, `gfx.cpp:4394`) **nicht geschrieben**; der
   darunterliegende 8-Bit-Schatten bleibt stehen, Alpha-Maske wird gesetzt.
   Zähler `step26_shadow++`.
2. **ShadowBlend** (`gfx.cpp:4759ff`): Für Alpha-0-Punkte, bei denen
   `_shadowPalette[(stufe<<8)+cleanP] == curP` exakt gilt, wird der
   HD-Hintergrund mit dem gemessenen Abdunklungsverhältnis dunkler. Schalter:
   `HD_NO_SHADOWBLEND=1` (`gfx.cpp:4559`, `keinShadowBlend`).

Folge für die Entscheidungsfrage: Der 8-Bit-Originalweg ist Engine-
Compositing (c). Der HD-Weg ist es heute ebenfalls (1)+(2) – die Textur
liefert nur noch die Trigger-Fläche. Ein Wechsel zu reiner Costume-Alpha
würde den Pack neu extrahieren müssen (Schattenfläche auf Alpha<255 mit
Abdunklungsfaktor), weil ausgeliefert 0,00 % der Fläche transparent ist.

## 4. Messlauf Raum 44 (begründete Raumwahl + Zahlen)

Raum 44: Guybrush steht statisch auf `x=366,y=300` (Logzeile §1), Füße auf
hellem Mauerwerk – Schattenfläche und ihre Abdunklung sind im engen
Ausschnitt sichtbar (Paarbild). Lauf über
`reports/konform/issue29/run29.sh` (HD_FIXED_DELTA=20, Frames 20–100,
HD_DUMP_DIR lane-lokal; der globale Dump-Ordner existierte in dieser
Umgebung nicht). Zwei Läufe, sonst identisch: `run_current/` und
`run_alt/` (mit `HD_NO_SHADOWBLEND=1`).

Nachrechenbar mit `python3 reports/konform/issue29/measure29.py` und
`python3 reports/konform/issue29/pair29.py`:

```
Frame 20/40/60 (statisch): alt-vs-aktuell Diff = 1902 Pixel, identisch in allen 3 Frames
  Diff-Schwerpunkt Frame40: 1899/1902 Pixel in den x-Bins 500..699, y550..649 (3 Ausreisser x900..1089)
Enges Fenster x590..700 y560..640 (Frame40):
  HD aktuell   Mittel (184,8/149,4/78,9)  Luma 151,9
  HD alt       Mittel (187,9/152,5/80,9)  Luma 154,9
  8-Bit        Mittel (194,7/164,2/80,9)  Luma 163,8 (Fenster per Seitenverhältnis skaliert, Naeherung)
Frames 80/100: Diff waechst auf 40677/42412 (Akteur animiert) -> aus der Statik-Aussage ausgeschlossen
```

Paarbild (NEAREST ×4, beschriftet): `reports/konform/issue29/paar_schatten_raum44_eng.png`
– oben 8-Bit-Original, Mitte HD alt, unten HD aktuell. Sichtbar: dunkler
Schattenfleck unter den Füßen in allen drei Ständen; HD alt vs. aktuell
unterscheiden sich nur in den 1902 Diff-Pixeln (Abdunklung des
HD-Hintergrunds statt 8-Bit-Rest). Die harten Rechteckkanten der
Schattenfläche sind im HD-Stand sichtbar (Crop-Grenze, gleiche
Defektklasse wie #22/#24) – Zahl dazu: s. Textur §2 (21140 Braunpixel,
0 transparent); die Kantenform ist keine Alpha-Frage, sondern die
Rechteckgrenze der extrahierten Fläche.

## 5. Offene Punkte

- `schatten=3`-Logzeile im HD-Log (`AKTEUR`/`ALPHASPY`) in diesem Lauf wegen
  `HD_SPY`-Gating/Globalpfad nicht mitgeloggt – Beleg steht über Codepfad
  (`actor.cpp:2649`, `base-costume.cpp:348ff`) statt Logzeile.
- Brown-Skip lässt den **8-Bit**-Schatten stehen (`gfx.cpp:4678ff`-Pfad);
  ob das bei allen Kostümen/Frames die 94,12 %-Braunfläche abdeckt, ist
  nicht flächendeckend gezählt (nur AKOS_0002 cel 22/0). Zähler
  `step26_shadow`/`a0schatten` (`gfx.cpp:4904`-Format) wären der nächste
  Beleg – braucht einen `HD_SPY`-Lauf.
- 8-Bit-Fenster-Luma ist wegen 594-vs-1280-Breite skaliert genähert;
  die HD-alt/aktuell-Differenz (1902 px, ΔLuma −3,0) ist exakt.

---

# BEFUND 29 – Schatten unter Figuren sind braun statt transparent (Vorbefund, Fix d6f3039b)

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
