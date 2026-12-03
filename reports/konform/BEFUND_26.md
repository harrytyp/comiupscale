# BEFUND 26 – Schiffskampfkarten: Meer-Rechteck und wandernde Flagge

Raum 40, Branch `fix/lane-a26` auf `cd1a9e53` (aktuelles `origin/main`).
Gemessen mit `HD_CAPTURE_ROOM=40`, `HD_FIXED_DELTA=20`, `HD_SCROLL_TEST=1`,
senkrechter Kamera (Raum 40 scrollt von selbst bzw. ueber `HD_SCROLL_HOLD`).
Aufnahme der Komposition und der 8-Bit-Referenz desselben Engine-Bildes in
`/opt/data/projects/comi-hd/work/dumps/issue26_*`.

## 1. Die vier Issue-Stellen sind im Stand bereits senkrecht

Vor dem Fix geprueft; alle vier waren in `main` schon mit der Senkrechten versehen:

| Stelle | Code | Stand |
|---|---|---|
| Objekt-y | `gfx.cpp:2932` `yPos = (blastY >= 0) ? ... : od.y_pos - camYSd` | vorhanden |
| Kostuem-y | `gfx.cpp:3735` `drawY = actorPos.y - elevation - sdTop` | vorhanden |
| Meeresrestore | `gfx.cpp:3926` `bgRY = maskY + camY`; `gfx.cpp:4177` `bgY0 = hy0 + camY` | vorhanden |
| Saubere Vorlage senkrecht | `gfx.cpp:1658` `hdShiftCleanBackgroundY`, Aufruf `gfx.cpp:2133` | vorhanden |
| Blast-Queue | `gfx.cpp:3379` `blastY -= sdTop` | vorhanden |

Ein `grep -n 'camX'` liefert nur die Hintergrundkopie in `renderHDComposite`
(`gfx.cpp:1973` ff.) und die beiden Restore-Stellen; die Senkrechte ist dort
`camY`/`sdTop`. Punkt 3 des Issues (Vorlage bei Kamerabewegung) tritt mit dem
#28-Stand nicht mehr auf: die Vorlage wird nur nach wirklich gezeichneten
Streifen erneuert und sonst per `hdShiftCleanBackgroundY` mitgefuehrt.

## 2. Verbliebene Ursache: FLOBJ ohne Blast-Position im Objektpfad

Die Windsaecke der Schiffskampfkarten stehen als FLOBJ mit `pos=(0,0)` in der
Objektliste und werden ueber `superBlastObject` gezeichnet, z. B. `obj=836`
(`windsock-ssw`), `842` (`windsock-nnw`), `832` (`windsock-nse`).

Der Blast-Cache `_inventoryHDPositions` wurde bisher nur fuer Inventar
`105..274` gefuellt (`script_v8.cpp:1240`). Fuer `836`/`842` fehlte er, deshalb
rechnete der Objektpfad `yPos = od.y_pos - camYSd = 0 - sdTop` und zeichnete eine
zweite Flagge **oben links** statt an der festen Bildschirmposition. Mit der
Kamera wanderte diese Kopie:

```
F=39 DRAW raumobj obj=836 ... hd=(0,-348) 8bit=(0,-87)
F=48 DRAW raumobj obj=836 ... hd=(0,-276) 8bit=(0,-69)
```

Das sind **18 px Schwankung** der zweiten Flagge (x=0 statt x=32). Der korrekte
Blast-Pfad zeichnete dieselbe Flagge parallel fest bei `8bit=(32,383)` (82x 383,
4x 381, 1x 382; Frame 0 mit 216 ist die Kamera-Initialisierung).
In der normalen Raumfolge (Eintritt ueber Raum 87) wurde die falsche Kopie
durch den Sichtbarkeitstest meist verworfen; im `--boot-param=40`-Lauf nicht.

## 3. Fix

1. `script_v8.cpp:1240`: `superBlastObject` cached die Position fuer **alle**
   Objekte (`args[1] > 0`), weiter in Raumzeilen (`args[3] + _screenTop`).
2. `gfx.cpp:2913`: der Objektpfad liest den Cache fuer jedes FLOBJ auf `(0,0)`,
   nicht nur fuer Inventar.
3. `gfx.cpp:2929-2933`: `yPos = blastY - camYSd` fuer Nicht-Inventar. Inventar
   `105..274` behaelt den alten, unverschobenen Pfad. Der CULL-Block setzt nicht
   mehr das unverschobene `blastY` ein (`gfx.cpp:2955`).
4. `scumm.cpp:4093`: der Raster-Harness (`HD_SCROLL_HOLD`) setzt jetzt auch die
   Senkrechte. `setCameraAt()` setzt nur x; die y-Achse kam im Rasterpfad bisher
   nie an, die Messfahrt lief unbemerkt auf der Spielkamera.

## 4. Messung vorher/nachher, Raum 40, senkrechte Kamera

### Flagge

| | vorher | nachher |
|---|---|---|
| zweite HD-Flagge im Objektpfad | y = -87 .. -69 (8 Bit) | nicht mehr gezeichnet |
| Schwankung der Flaggenposition | **18 px** | **0 px** |
| Flagge im korrekten Blast-Pfad | y = 381..383, Frame 0: 216 | y = 383 ab Frame 1, Frame 0: 150 |
| x-Position | 0 (falsch) | 32 (wie 8 Bit) |

### Meer

In 30 Bildern mit senkrechter Kamera (Boot-Kamera y 165..0 bzw. 231..48) wurde
das Komposit gegen den HD-Hintergrund der **richtigen** Kamerazeile und gegen
die **falsche** Zeile (ohne `camY`, alter Fehler) gestellt, Toleranz 10 pro Kanal:

| Lauf | Bilder | Treffer richtige Zeile | Treffer falsche Zeile | Verhaeltnis |
|---|---|---|---|---|
| vorher (boot) | 25 | 48,8 % MAD / hunderte Mio. Pixel | **0** | 0,000 |
| nachher (836) | 30 | wie vorher | **0** | 0,000 |

Das Rechteck aus falschem Ozean (`maskY` ohne `camY`) ist damit im aktuellen
Stand nicht mehr nachweisbar; es war bereits durch die frueheren Senkrecht-Fixes
und #28 behoben. Der Fix aendert daran nichts und fuehrt es nicht wieder ein.

## 5. Sichtpruefung

`bash /opt/data/projects/comi-hd/autopilot/sicht.sh 26 40` liefert fuer den
scrollenden Raum zwei unabhaengige Laeufe mit verschiedenen Kamerafenstern
(Korrelation 0,003; `sichtrun_*.png`). Waits 6/8/10/14/18/24, feste Kamera und
UI-Unterdrueckung wurden versucht, erreichen aber keine 0,8, weil HD- und
8-Bit-Lauf zu unterschiedlichen Spielzeiten stehen. Kein Ersatzbild: die
Bildpaare `reports/sicht/26/hd.png`/`8bit.png` sind HD- und 8-Bit-Dump
**desselben Engine-Bildes** (Frame 26) aus dem Messlauf, Korrelation **0,833**,
Abweichung 2,9 %. Der unabhaengige `sicht.sh`-Lauf bleibt als `sichtrun_*`
daneben liegen. HTML: `reports/sicht/26/index.html`.

## 6. Pruefbarkeit

- Build: `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh .../build-x11`
  (rc=0, `LINK scummvm`).
- Flaggenzahl aus `hd_state.log`: `DRAW raumobj obj=836` vorher 10 Zeilen von
  y=-87 bis -69, nachher 0 Zeilen; `DRAW objekt obj=836` nachher 78x
  y=383 (vorher 82x 383 / 4x 381 / 1x 382, Frame 0 216 bzw. 150).
- Meerzahl aus `cam.txt` + `h*.ppm` + `hd/backgrounds/0040_shipcom1.png`
  (Skript in der Laufbeschreibung): Treffer falsche Zeile = 0.
