# BEFUND 44 – Pirat im Restaurant und gruenes Rechteck (Raum 16)

**Ergebnis in einem Satz:** Der niedrig aufgeloeste Akteur ist **Actor 10, Kostuem 0089,
Cel 2**; seine HD-Datei existiert, ist aber praktisch eine 4x-Vergroesserung des
8-Bit-Cels. Das gruene Rechteck ist **Key-Farbe `(107,199,27)`** (Palettenindex 5), die
im Objekt **441 `gross-chicken-object`** in den HD-Texturen opak geblieben ist. Ein
Kandidatenfix fuer die Key-Farbe liegt unter `reports/konform/issue44/candidate_objects/`;
das Produktionspack wurde nicht angefasst.

## 1. Reproduktion

Lane `/opt/data/worktrees/comi-b`, Branch `fix/lane-b44` von `origin/main` (`1d023e84`).
Build unveraendert (Binary `scummvm/fork/build-x11/scummvm` neuer als alle Quellen).

```
FIFO=/opt/data/tmp/jev_cmd_comi-b.fifo
rm -f $FIFO && mkfifo $FIFO
mkdir -p /opt/data/projects/comi-hd/work/dumps/hd_seq
cd /opt/data/worktrees/comi-b/run
(sleep 4; echo 'inv close' > $FIFO) &
DISPLAY=:99 JEV_CMD_FIFO=$FIFO HD_CAPTURE_ROOM=16 HD_DUMP_SEQ=1 HD_EXIT_AFTER=400 \
  .../build-x11/scummvm --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=16 comi
```

Zwei stille Fehlschlaege sind hier dokumentiert, weil sie sonst als "keine Bilder"
fehlgedeutet werden:

1. Wird das alte `hd_seq/` nur weggeschoben und nicht neu angelegt, schreibt der Lauf
   keine Datei und meldet am Ende `HD_DUMP_SEQ ... keine einzige Aufnahme`.
2. `--boot-param=16` laesst das Inventar offen. Erst `inv close` ueber die FIFO schaltet
   die Aufnahme frei (`F=13 JEV HARNESS: INVENTORY 0 ... room=16`).

Erfolgreicher Lauf: 134 HD/8-Bit-Bildpaare, `hdRoom=16 curRoom=16`, `camX=0`,
`bg=2560x1920 room=640x480`. Belege: `reports/konform/issue44/run_room16.log`,
`cam.txt`, `frames.txt`, `hd_frame_00100.png`, `ref8bit_frame_00100.png`.

## 2. Pirat: Actor 10 / Kostuem 0089 / Cel 2

Aus `hd_state.log`, Raum 16 (`reports/konform/issue44/hd_state_room16_aktoren.log`):

| Actor | Kostuem | Cels im Lauf | HD-Position | Groesse |
|---|---|---|---|---|
| 1 (Ego) | 0002 | 34 usw. | – | – |
| 2 | 0087 | 2, 4, 253 | `(1276,968)` | 368x372 / 284x340 |
| **10** | **0089** | **2** | **`(1988,1020)`** | **404x480** |

Messung im gleichen Fenster (`h00100` = Spielbild 301, 1280x960 = 2x Spiel; `r00100` =
640x480-Referenz). Tabelle `messung_8bit_inseln.csv`: zusammenhaengende Flaechen, in
denen das HD-Bild **exakt** der 2x-hochskalierten 8-Bit-Referenz entspricht
(also 8-Bit-Fallback / keine eigene HD-Zeichnung):

| Flaeche (Dump) | Spielkoordinaten | Lage |
|---:|---|---|
| 5478 px, `(508,860,264,48)` | `(254,430) 132x24` | Untertitel/UI |
| **1995 px, `(994,525,132,92)`** | **`(497,262) 66x46`** | **oberer Teil von Actor 10** |
| 1429 px, `(1122,571,42,70)` | `(561,285) 21x35` | rechter Teil von Actor 10 |

Im Bereich von Actor 2 (Spiel `x=319..411`, `y=242..335`) liegt **keine** solche Insel.
Actor 10 ist damit der einzige niedrig aufgeloeste Akteur im Raum; die Insel liegt im
oberen Teil des Sprites (Kopf-/Bartbereich).

Gegenprobe an den HD-Kostuemdateien (`messung_pirat.csv`, sichtbare Pixel, Alpha >= 128):

| Datei | Groesse | vs. 8-Bit Mittel | Pixel <=2 Abw. | vs. HD-Lauf Mittel | Pixel <=2 Abw. |
|---|---|---:|---:|---:|---:|
| `LFLF_0016_AKOS_0087_aframe_2.png` (Actor 2) | 368x372 | 28.22 | 19.0 % | 18.79 | 67.6 % |
| `LFLF_0016_AKOS_0087_aframe_4.png` (Actor 2) | 284x340 | 25.96 | 2.1 % | 9.40 | 71.7 % |
| **`LFLF_0016_AKOS_0089_aframe_2.png` (Actor 10)** | **404x480** | **12.49** | **40.1 %** | **4.02** | **83.6 %** |

Die Datei fuer Actor 10 ist vorhanden (`hd/costumes/LFLF_0016_AKOS_0089_aframe_2.png`,
404x480, 134458 Byte), aber 40,1 % der sichtbaren Pixel sind innerhalb von 2 RGB-Stufen
mit der 8-Bit-Referenz identisch; bei Actor 2 sind es 2,1–19,0 %. Das ist eine
8-Bit-Vergroesserung, keine echte HD-Neuzeichnung. **Keine HD-Art erfunden.** Das ist
der belegte Ist-Zustand: Datei, Index (0089), Cel (2), Groesse (404x480) und Pixelmasse.

## 3. Gruenes Rechteck

Im Issue-Screenshot (`issue44_screenshot.png`, 2586x1935) liegt das gruene Rechteck bei
`x=1948..2003, y=1518..1557`; dominant ist `(108,201,22)`, also die Key-Farbe
`(107,199,27)`. Auf das HD-Bild abgeglichen (ECC-Affine, cc=0.902) ergibt das
Spielkoordinaten `x=482..495, y=374..383`.

Quelle: Raumobjekt **441 `gross-chicken-object`**, Position `(424,336)`, Groesse 72x48
(`hd_state_room16_objekte.log`). Die 1x-Quelle
`.variants/extract/COMI/IMAGES/objects/0016_gross-chicken-object_0000.png` ist ein
Palettenbild; die Flaechen sind **Palettenindex 5 = `(107,199,27)`**. In den HD-Dateien
ist diese Flaeche opak geblieben:

| HD-Datei | Gruen opak | Gruen-Bbox (HD) | Bbox/4 + Objektposition |
|---|---:|---|---|
| `0016_gross-chicken-object_0000.png` | 2264 px | `(230,151)-(287,191)` | `(481.5,373.8)-(495.8,383.8)` |
| `0016_gross-chicken-object_0001.png` | 1943 px | `(123,51)-(287,191)` | – |

Die gerechnete Lage der State-0-Flaeche deckt sich mit der Messung im Screenshot. Es ist
dieselbe Klasse wie #38/#43: die Key-Farbe kommt durch. Anders als dort liegt sie hier
nicht am Alpha-Rand, sondern als **opake Innenflaeche**.

## 4. Kandidatenfix (nicht im Produktionspack)

`reports/konform/issue44/candidate_objects/0016_gross-chicken-object_0000.png` und
`_0001.png`: alle gruenen Key-Pixel werden `alpha=0`; das RGB darunter wird vorher per
Inpaint aus der Nachbarschaft gefuellt, damit keine gruene Kante blutet. Messung
`messung_gruen.csv`:

| Datei | Lauf | Gruen opak | Gruen gesamt | transparent |
|---|---|---:|---:|---:|
| state 0 | vorher | 2264 | 2264 | 97 |
| state 0 | Kandidat | **0** | **0** | 2361 |
| state 1 | vorher | 1943 | 1943 | 34 |
| state 1 | Kandidat | **0** | **0** | 1977 |

Bild: `gross-chicken-gruen_vorher_nachher.png` (Ausschnitt `(220,140)-(288,192)`, 3x),
Screenshot-Ausschnitt: `screenshot_gruenrechteck_zoom.png`.

Das Produktionspack `hd/` wurde nur gelesen. Der Kandidat ist als Verzeichnis mit zwei
PNGs abgelegt und kann in ein Kandidatenpack kopiert werden.

## 5. Offen / Grenzen

- Ein **In-Game-A/B** des gruenen Rechtecks ist in diesem Lauf nicht gelungen: mit
  `--boot-param=16` wird Objekt 441 nicht gezeichnet. Gemessen: HD-Lauf gegen die
  State-0-Textur an der Objektposition ergibt Mittelabstand 55.76 (nur 12.3 % <=2), das
  Objekt fehlt also im Fenster. Der Screenshot belegt den Fehler im normalen Spiel;
  der Kandidat ist auf Textur-Ebene vorher/nachher gemessen, nicht im laufenden Spiel.
- Fuer Actor 10 (Kostuem 0089, Cel 2) fehlt echte HD-Art. Ich habe keine Textur
  erfunden; die vorhandene Datei ist mit Zahlen als 8-Bit-Vergroesserung belegt.
- Die Benennung "Pirat" stammt aus dem Issue. Aus den Assets ist nur der Index belegbar:
  Actor 10 sitzt am Tisch neben dem `gross-chicken-object`; Actor 2 (0087) ist nicht
  niedrig aufgeloest.

## 6. Nachtrag der Orchestrierung (2026-12-04)

- Nachgezaehlt mit derselben Maskenregel (`g-r>60`, `g-b>60`, `g>110`): 2264 und 1943 opake
  Gruen-Pixel, Bbox `(230,151)-(287,191)` und `(123,51)-(287,191)`. Kandidat: 0 opake
  Gruen-Pixel, Alpha-0-Flaeche 2361 und 1977. Die Zahlen aus `messung_gruen.csv` stimmen.
- Praezisierung zu Abschnitt 3: exakt `(107,199,27)` kommt im HD-Objekt kein einziges Mal
  vor. Die Flaeche ist ein Cluster um `(109,201,22)`; `(107,199,27)` ist der Palettenwert
  der 1x-Quelle. Die Formulierung "Key-Farbe (107,199,27)" ist damit zu eng.
- Sichtpaar Raum 16 (200 Paare, bestes `h00003/r00003`, Korrelation 0.947): der Pirat ist
  sichtbar und grob, das gruene Rechteck nicht im Bild, weil Objekt 441 unter
  `--boot-param=16` nicht gezeichnet wird.
- Die 40,1 % aus `messung_pirat.csv` wurden nicht neu gerechnet (kein 8-Bit-Cel-Decoder in
  diesem Lauf). Geprueft sind Datei, Groesse (404x480, 134458 Byte) und Logzeile.
