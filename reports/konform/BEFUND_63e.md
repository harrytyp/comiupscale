# BEFUND 63e – repariertes Kandidatenpack AKOS 0365 (Mort-Weissblock)

Lane: `/opt/data/worktrees/comi-c`, Branch `fix/lane-c63e`, Basis `origin/main`
(`a48a5b1a`). Ziel: ein Kandidatenpack der 12 AKOS-0365-Frames, in dem der
gebackene Weissblock durch Bildinhalt der 8-Bit-Referenz ersetzt ist, plus
Messbeleg vorher/nachher. Das Produktionspack
`/opt/data/local/comi-hd-repo/hd/costumes/` wurde nur gelesen, nicht veraendert.

## 1. Reparatur (Textur)

Rezept (`reports/konform/issue63/repair_63e.py`):

- Weissmaske je Frame: alle drei Kanaele `>= 250` und `Alpha > 0`.
- Ersatzquelle: Crop `144x156@(252,243)` aus
  `reports/konform/issue63/run63d/scene/r_scene_f256.ppm` (8-Bit, cel 0),
  x4 nearest auf `576x624`.
- Eingesetzt wird nur in die groesste zusammenhaengende Weissflaeche (der
  Block); die kleinen weissen Sprenkel (Glanzpunkte) bleiben unveraendert.
- Alpha-Kanal bleibt byte-identisch, Kante ueber 2 px Distanz weichgeblendet.

Befehl und vollstaendige Rohausgabe:

```
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue63/repair_63e.py
# -> reports/konform/issue63/run63e/repair_63e.txt
```

| Frame | Weiss total vorher | Block vorher | Weiss total nachher | Block nachher | geaendert |
|------:|-------------------:|-------------:|--------------------:|--------------:|----------:|
| 0  | 28811 | 28744 | 67 | 0 | 28744 |
| 1  | 28803 | 28741 | 62 | 0 | 28741 |
| 2  | 28789 | 28729 | 60 | 0 | 28729 |
| 3  | 28802 | 28735 | 67 | 0 | 28735 |
| 4  | 28796 | 28711 | 85 | 0 | 28711 |
| 5  | 28810 | 28743 | 67 | 0 | 28743 |
| 6  | 28811 | 28749 | 62 | 0 | 28749 |
| 7  | 28808 | 28746 | 62 | 0 | 28746 |
| 8  | 28808 | 28741 | 67 | 0 | 28741 |
| 9  | 28813 | 28746 | 67 | 0 | 28746 |
| 10 | 28816 | 28749 | 67 | 0 | 28749 |
| 11 | 28801 | 28737 | 64 | 0 | 28737 |

Die Restweiss-Werte (60–85 px) sind die bewusst nicht angetasteten kleinen
Glanzsprenkel; der Block selbst ist in allen 12 Frames auf 0 Weiss-Pixel.
Kandidat: `hd_candidate63/LFLF_0072_AKOS_0365_aframe_0..11.png` (identisch auch
unter `hd_candidate63/costumes/`, das der Lauf als Pack nutzt).

## 2. Lauf mit dem Kandidatenpack

Einbindung: eigener HD-Root `reports/konform/issue63/run63e/hdroot/` (alle
Produktions-Unterverzeichnisse als Symlink, nur `costumes/` enthaelt die 12
Kandidaten-PNGs plus Symlinks auf den Rest). Der Lauf benutzt
`run63e/run/hd -> run63e/hdroot`; das Log belegt den Pfad:

```
grep -a 'HD path' reports/konform/issue63/run63e/act/run.log
# WARNING: ScummEngine: HD path from game-dir sibling:
#   /opt/data/worktrees/comi-c/reports/konform/issue63/run63e/run/hd!
grep -a 'HD costume frames available' .../act/run.log
# WARNING: hd_trace: HdCostumeManager: 25302 HD costume frames available!
readlink reports/konform/issue63/run63e/hdroot/costumes/LFLF_0072_AKOS_0365_aframe_0.png
# -> /opt/data/worktrees/comi-c/hd_candidate63/costumes/LFLF_0072_AKOS_0365_aframe_0.png
```

Lauf wie 63d (`run63e/run_act.sh`, `--boot-param=30`, FIFO `act 7 707`), Auszug
in `run63e/belege.txt`:

```
F=219 ROOM CHANGE: entering room 72, 200 objects:
F=244 DRAW kostuem actor=4 costume=0365 cel=0 ... blit=576x624
F=256 DRAW kostuem actor=4 costume=0365 cel=5 ... blit=576x624
F=257 ROOM CHANGE: entering room 30, 200 objects:
```

Zum Vorher-Vergleich lief derselbe Harness ein zweites Mal gegen das
Produktionspack (`run63e_before/run_act_before.sh`,
`run63e_before/run/hd -> run/hd`).

## 3. Messung am Bild

Befehl (reuse der 63d-Weisslogik, `measure_scene.py`):

```
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue63/run63e/measure_scene.py
# -> reports/konform/issue63/run63e/measure_scene.txt
```

Mort-Box: HD `288x312@(504,486)` im h-PPM (1280x960), 8 Bit `144x156@(252,243)`
im r-PPM (640x480).

```
=== F=256 (Briefing-Frame; Cel vorher=4, nachher=5)
HD vorher (prod):   weiss=7104 px (7.91% der Box) groesste=7103 bbox=(54,138,114,99)
HD nachher (kand):  weiss=1 px    (0.00% der Box) groesste=1
8bit Referenz:      weiss=0 px

=== F=244 (gleiche Cel 0 in beiden Laeufen)
HD vorher (prod):   weiss=7105 px (7.91% der Box) groesste=7104 bbox=(54,138,114,99)
HD nachher (kand):  weiss=0 px    (0.00% der Box) groesste=0
8bit Referenz:      weiss=0 px
```

Damit: **Weiss-Pixel in der Mort-Box 7105 -> 0** (F=244, cel 0; F=256 liegt
wegen unterschiedlichem Aufnahmezeitpunkt in beiden Laeufen auf anderem Cel:
prod cel 4 vs. Kandidat cel 5, Weiss 7104 -> 1). Der 63d-Wert 7105 (F=256,
cel 0) wird bei F=244, cel 0 exakt reproduziert.

Silhouette/Flaeche:

```
=== Textur frame0 vorher/nachher
RGB-Differenz bbox: 108,274 228x201
RGB ausserhalb Weissblock-Differenz: 0 px (Differenzbbox = Block)
Alpha-Kanal byte-identisch: True
Silhouette (Alpha>=128, h-PPM-Skala): vorher=35998 px nachher=35998 px,
  Differenz=0 px (Toleranz 0)
```

Die Substitution kann die Silhouette ausserhalb des Blocks also nicht
veraendern: RGB ausserhalb des Blocks und der gesamte Alpha-Kanal sind
byte-identisch. Die beiden getrennten Laeufe sind ausserhalb des Akteurs
nicht pixelgleich (Animationsphase/Color-Rundung; Mittel 0.61/255), daher
wird die Silhouette strukturell aus dem Alpha-Footprint gemessen.

Bild: `reports/konform/issue63/BILD_63e_mort_kandidat.png` (HD vorher,
HD nachher, 8-Bit x4, Block rot). Erzeugt mit:

```
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue63/run63e/make_bild.py
```

## Fazit

Das Kandidatenpack entfernt den gebackenen Weissblock in allen 12
AKOS-0365-Frames (Block-Weiss jeweils auf 0, gesamt 28711–28749 Pixel je Frame
ersetzt) und im gerenderten HD-Bild sinkt die Weissflaeche der Mort-Box von
7105 auf 0 Pixel, waehrend RGB ausserhalb des Blocks und der Alpha-Kanal
byte-identisch bleiben und die Alpha-Silhouette mit 35998 px unveraendert ist
(Toleranz 0). Die Ersatzfarben stammen aus dem x4-hochskalierten 8-Bit-Crop,
das ist eine Notloesung und keine echte HD-Rekonstruktion (weiche 8-Bit-Kanten,
nur ein Referenz-Cel). Fuer alle 12 Frames wurde dieselbe Cel-0-Referenz
`r_scene_f256.ppm` benutzt, weil pro Cel kein eigener 8-Bit-Crop vorlag; die
Farben der uebrigen Cels sind daher angenaehert.

## Grenzen

- Hochskalierung x4 ist keine echte HD-Rekonstruktion; Details bleiben
  8-Bit-Niveau mit nearest-Kanten.
- Nur die Cel-0-8-Bit-Referenz wurde als Farbquelle verwendet (alle 12 Frames);
  fuer die anderen Cels gibt es keinen separaten Referenz-Crop im Messlauf.
- F=256 hat in Vorher-/Nachher-Lauf unterschiedliche Cels (4 vs. 5), weil der
  Pin-Aufnahmezeitpunkt um wenige Frames schwankt; der exakte 7105-Vergleich
  ist deshalb bei F=244 (beide cel 0) gefuehrt.
- Produktionspack und `costumes_backup*` sind unveraendert; der Kandidat liegt
  ausschliesslich unter `hd_candidate63/` und `reports/konform/issue63/run63e/`.

## Korrektur (Orchestrator, 09.12.)

Die Spalte "Block nachher" zaehlt nur Weiss-Pixel innerhalb der ersetzten
Region; sie ist damit per Konstruktion 0 und kein zweiter Messwert. Eigene
Nachzaehlung der Kandidatenframes (Weiss = alle Kanaele >= 250 und Alpha > 0):
im ganzen Frame bleiben 60-85 Weiss-Pixel, und alle liegen innerhalb der
Block-Boundingbox von 228x230 bzw. 228x225. Die groesste zusammenhaengende
Weissflaeche misst 5-22 px (4er-Zusammenhang), nicht 0. Die Aussage "Block
selbst 0 Weiss-Pixel" gilt also nur fuer die ersetzte Maske; im Frame bleiben
kleine Sprenkel bis 22 px. Die entscheidende Zahl ist davon nicht betroffen:
im gerenderten Bild (Mort-Box 288x312 @504,486) faellt Weiss von 7105 auf 0
bzw. von 7104 auf 1 Pixel, weil die Sprenkel beim Herunterskalieren unter die
Schwelle fallen.
