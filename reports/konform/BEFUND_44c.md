# BEFUND 44c – Bart im HD-Pfad: Cel 4 wird von Cel 60 ueberschrieben

**Ergebnis in einem Satz:** Ab Spielbild **F=57** (nach Laden des Melder-Spielstands
Raum 16) zeichnet die 8-Bit-Ebene fuer Aktor 2 / Kostuem 0087 / Glied 1 **zwei** Cels
in derselben Frame-Reihenfolge – erst Cel 4 (Kopf mit Bart), dann Cel 60 (Hut) –,
der HD-Pfad behielt aber nur den letzten Wert (`cels=15,60`) und liess Cel 4 weg.
Deshalb blieb der Bart als 8-Bit-Rueckfall stehen.

## 1. Reproduktion und Frame

Spielstand `saves-issue44/comi.s13` (sha256
`8e58de236d975f84d6cbc51f7c24e897500def792e9b19abb307f9e782ac28f6`), Raum 16,
Laden per FIFO `load 13` nach F=55. Trace mit `HD_TRACE_DRAW=1`,
`HD_TRACE_LIMBS=1`, `HD_TINT_8BIT=1`, `--debuglevel=1`.

Der relevante Zustandswechsel liegt exakt am Laden:

| Bereich | Glied 1 im 8-Bit-AKOS | HD-Eintraege (vor dem Fix) |
|---|---|---|
| F=0..56 | nur Cel 4 | `cels=2,4` -> Cel 2 + Cel 4, korrekt |
| **F=57..266** | **Cel 4, danach Cel 60** | **`cels=15,60` -> Cel 15 + Cel 60, Cel 4 fehlt** |

Belege (jeweils F=57, gleiche Draw-Position `drawX=14 drawY=-57`):

```
HDDBG LIMB: F=57 actor=2 limb=0 subCel=15 drawX=-1 drawY=-239 w=320 h=479
HDDBG LIMB: F=57 actor=2 limb=1 subCel=4  drawX=14 drawY=-57 w=71 h=85
HDDBG LIMB: F=57 actor=2 limb=1 subCel=60 drawX=14 drawY=-57 w=57 h=43
```

Vor dem Fix stand danach im HD-Log:

```
F=57 LIMBS ai=2 akos=0087 n=2 cels=15,60 sameCel=0
F=57 DRAW kostuem actor=2 costume=0087 cel=15 hd=(1276,4) 8bit=(319,1) blit=1280x1916
F=57 DRAW kostuem actor=2 costume=0087 cel=60 hd=(1336,732) 8bit=(334,183) blit=228x172
```

Cel 4 (`284x340` HD, 8-Bit `71x85`) fehlt in der HD-Komposition, obwohl der
8-Bit-Zeichner es in genau diesem Frame malt.

## 2. Ursache im Code

`AkosRenderer::drawLimb` hatte pro Glied nur einen Cel-Platz
(`Actor::_hdLimbCel[limb]`, `_hdLimbDrawX/Y`). In der DrawMany-Schleife wurde dieser
Platz bei jedem Sub-Cel ueberschrieben (`scummvm/fork/engines/scumm/akos.cpp:456-463`
im Ausgangsstand). Bei der Folge Cel 4, Cel 60 blieb daher nur Cel 60 uebrig. Das ist
kein Sonderfall von Aktor 2: jede Figur mit mehreren Sub-Cels pro Glied verliert auf
diese Weise alle bis auf das letzte.

## 3. Fix

- `Actor` speichert jetzt alle sichtbaren Sub-Cels eines Glieds
  (`_hdLimbSubCel/DrawX/DrawY/Count`, `actor.h:123-130`).
- `drawLimb` traegt jeden tatsaechlich gezeichneten Sub-Cel ein
  (`akos.cpp:327-346`, Aufrufe `:415` und `:519`); bedingt ausgeblendete Cels
  (`displayCel == 0`) werden nicht mehr eingetragen.
- `prepareDrawActorCostume` setzt die Limb-Daten je Zeichnung vollstaendig zurueck
  (`actor.cpp:2633-2640`), damit keine Werte aus dem Vorframe stehen bleiben.
- Die HD-Eintragsschleife legt fuer jedes Sub-Cel einen Eintrag an
  (`gfx.cpp:4118-4140`), in derselben Reihenfolge wie der 8-Bit-Zeichner.

Nach dem Fix am gleichen Frame F=57:

```
F=57 DRAW kostuem actor=2 costume=0087 cel=15 hd=(1276,4) 8bit=(319,1) blit=1280x1916
F=57 DRAW kostuem actor=2 costume=0087 cel=4  hd=(1336,732) 8bit=(334,183) blit=284x340
F=57 DRAW kostuem actor=2 costume=0087 cel=60 hd=(1336,732) 8bit=(334,183) blit=228x172
```

## 4. Messung Bartpixel im 8-Bit-Rueckfall

`HD_TINT_8BIT=1` faerbt jeden 8-Bit-Rest magenta. Gezaehlt wurde im HD-Dump (2x) im
Cel-4-Rechteck `(334,183) 71x85` und im unteren Bartbereich `y=220..268`.
Die Werte sind ueber alle 70 ausgewerteten Shots (F=58..265) konstant.

| Bereich | Flaeche (Dump-px) | vorher magenta | nachher magenta | Anteil vorher | Anteil nachher | Rueckgang |
|---|---:|---:|---:|---:|---:|---:|
| Cel 4 gesamt (Kopf/Bart) | 24140 | **4272** | **23** | 17.70 % | 0.095 % | 99.46 % |
| Bart unten | 13632 | **4150** | **15** | 30.44 % | 0.110 % | 99.64 % |

Gegenprobe: Magenta im ganzen Bild faellt von **13551** auf **9302**, also um 4249
Pixel – genau die 4272 - 23 Pixel aus dem Cel-4-Rechteck. Die Aenderung liegt damit
nur dort, wo Cel 4 fehlte. Die verbleibenden 9302 Magenta-Pixel stammen aus anderem
8-Bit-Rest (u. a. Aktor 1) und sind nicht Gegenstand dieses Fixes.

## 5. Grenze

- Ein Spielstand, ein Raum (16), F=57..266. Nicht geprueft sind andere Kostueme mit
  mehr als `kHdMaxSubCels = 8` Sub-Cels je Glied; dann werden die restlichen Cels
  weiterhin nicht in HD gezeichnet.
- `hd/` und das Produktionspack wurden nicht veraendert.

## 6. Ablage

- `reports/konform/issue44c/hd_state_before_save.log`, `hd_state_after_save.log`
- `reports/konform/issue44c/run_before_save.log`, `run_after_save.log`
  (AKOS-Trace mit `HDDBG LIMB`)
- `reports/konform/issue44c/messung_bart.csv`
- `reports/konform/issue44c/measure_beard.py`
- `reports/konform/issue44c/bart_vorher_nachher.png`, `bart_vorher.png`,
  `bart_nachher.png`
- Reproduktion: `reports/konform/issue44c/run_trace_save.sh` (vorher) und
  `run_trace_save_after.sh` (nachher)
