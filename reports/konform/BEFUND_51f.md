# BEFUND 51f – Raum 13: Framesprung aus Inhalt/Alpha oder aus Bewegung/Groesse?

**Status:** vollstaendig ausgewertet aus den vorhandenen 200 Dumps (Lauf f, nach SIGKILL
rc=137). Keine Engine gestartet, kein neuer Lauf, `hd/` unveraendert.

Reproduktion im Lane-Verzeichnis:

```
python3 reports/konform/issue51f/measure.py   # -> frames.csv, measure_summary.json
python3 reports/konform/issue51f/analyze.py   # -> analysis.json
```

## 1. Datenpruefung und Messaufbau

- **200 PPMs**, `h00000.ppm` … `h00199.ppm`, alle lesbar (PIL `verify()`), **0 unlesbar**.
- **Abweichung zur Auftragsangabe:** gemessene Groesse ist **1280x960** (alle 200), nicht
  2560x1920 (`measure_summary.json:sizes`). Der Ordner belegt 563 MB (`du -sh`). Die
  Messflaeche `(608,455)-(736,591)` liegt damit – wie schon in BEFUND_51b – im
  1280x960-Dumpraum; sie ist halboffen als 128x136 Pixel umgesetzt.
- `frames.txt` hat 200 Zeilen, `dump 00000 -> frame=1` bis `dump 00199 -> frame=200`
  (`dumps/frames.txt:1`, `:200`).
- `hd_state.log` hat 2880 Zeilen; Raum 13 ist geladen (`run/hd_state.log:11`
  `lade hintergrund room=13`, `:12` `room=13 hdRoom=13`).
- **Actor 17 / Kostuem 0063:** `grep -c "DRAW kostuem actor=17"` = **400 Zeilen fuer
  F=0…399**, also **genau eine DRAW-Zeile pro Frame** (nicht zwei pro Frame). Zusaetzlich
  14 `costume HIT`-Zeilen (F=0,30,…,390); deren `cel`/`pos` sind mit der DRAW-Zeile
  desselben F identisch (`analysis.json:asset`-Vorlauf, `draw_hit_cel_or_pos_diff = []`),
  also **keine Abweichung**.

## 2. Zuordnung Dump -> Spiel-Frame

Die Zuordnung aus `frames.txt` ist 1:1 und vollstaendig: 200 Dumps, 200 Zeilen, jeder
Dump-Index genau einmal, `F = dump + 1` fuer alle 200 (`measure_summary.json`:
`mapping_ok_1to1_F_equals_dump_plus_1 = true`, `missing_draw_for_dumps = []`).

**Inhaltsoffset (gemessen, nicht geraten):** `frames.txt` nummeriert die Dumps 1-basiert,
die Zustandsspur beginnt bei `F=0`. Der Bildinhalt von Dump `d` passt zur Log-Zeile
`F=d`: Korrelation `luma_fix` gegen Nebel-Praesenz (`blit_w>1000`) ist bei Lag 0
**0,9418**, bei Lag +1 nur 0,6249, bei Lag −1 0,5818 (`analysis.json:
content_alignment_corr_luma_vs_fog_presence`). Beispiel: Dump 5 (= frames.txt frame 6)
hat Luma 119,33 und zeigt noch `F=5 cel=67 blit=2516x1288`
(`run/hd_state.log:143`); erst Dump 6 (frame 7) zeigt `F=6 cel=19 blit=40x32`
(`:155`) und faellt auf Luma 93,83.

Deshalb traegt `frames.csv` in `F` die frames.txt-Nummer (1…200), die Zustands-/Luma-Spalten
aber den Zustand des **abgebildeten** Frames `F=dump` (also die erste Log-Zeile zum
Inhalt). So beschreiben `cel,pos,blit` und `luma_*` derselben Zeile dasselbe Bild.

## 3. Luma pro Frame

Definition (in `measure.py`): Luma = Mittel von `0.299R+0.587G+0.114B`; Weissanteil =
Anteil Pixel mit `min(R,G,B)>200`, in **Prozent**. Feste Flaeche `(608,455)-(736,591)`;
mitwandernde Flaeche um `(pos - pos_ref)/2` verschoben (Log-`pos` ist 2560x1920,
Dump 1280x960) und am Bildrand geklippt.

| Groesse | Wert |
|---|---:|
| `luma_fix` Mittel / Std / Min / Max | 117,31 / 6,80 / 93,83 / 123,60 |
| mittlerer Framesprung `mean abs(diff luma_fix)` ueber 199 Kanten | 1,759 |
| `weiss_fix` Mittel / Std / Min / Max (%) | 2,79 / 1,25 / 0,0115 / 5,96 |
| `luma_mit` Mittel / Std (n=186) | 88,75 / 27,62 |
| `luma_mit` nicht messbar (`nan`) | 14 Frames, weil `pos=(568,1884)` die Flaeche aus dem 1280x960-Bild schiebt |

Alle 200 Werte stehen in `reports/konform/issue51f/frames.csv` (200 Datenzeilen, geforderte
Kopfzeile).

## 4. Sprungzuordnung (cel vs. pos/blit)

Schwelle explizit: **Median + 3·MAD** der Frame-Differenz von `luma_fix`
(199 Differenzen). Ergebnis: Median **0,4436**, MAD **0,3276**, Schwelle **1,4264**
(`analysis.json:jump_threshold_median_plus_3mad`).

| Kategorie | Anzahl |
|---|---:|
| Spruenge ueber Schwelle | **21** |
| davon mit `cel`-Wechsel | **21** |
| davon mit `pos`- oder `blit`-Aenderung | **21** |
| davon mit beidem | **21** |
| nur `cel` / nur `pos|blit` / keines | 0 / 0 / 0 |

`cel`-Nummern an den Spruengen: **[2, 19, 57, 60, 64, 67, 75, 77, 83]**.

Die dominanten Spruenge (|Δluma| > 25) sind genau **5× `cel 67 -> 19` (|Δ| = 25,50)** und
**4× `cel 19 -> 57` (|Δ| = 26,79)**, jeweils im 48-Frame-Raster (F 6/9, 54/57, 102/105,
150/153, 198). Dabei aendern sich `pos` und `blit` **im selben Schritt** – aber die
`blit`-Groesse ist die intrinsische Asset-Groesse des jeweiligen Cels: `_aframe_19.png`
ist **40x32**, `_aframe_67.png` **2516x1288**, `_aframe_57.png` **2528x1396**, exakt die
Log-`blit`-Werte. Die Groessenaenderung ist also Folge der Cel-Auswahl, keine
eigenstaendige Bewegung. Es gibt **keinen** Sprung ueber Schwelle ohne Cel-Wechsel.

Gegenprobe mitwandernde Flaeche: `luma_mit` hat bei eigener Schwelle (0,533) sogar
**66** Spruenge und Std 27,62 statt 6,80 – das Mitfuehren der Position beruhigt den
Sprung nicht (14 Frames sind dort wegen der Off-Canvas-Position gar nicht messbar).
Das stuetzt „Inhalt“, nicht „Bewegung“.

## 5. Asset-Gegenprobe (alle 84 Frames, ohne Engine)

`analyze.py` liest alle `hd/costumes/LFLF_0013_AKOS_0063_aframe_*.png`
(Alpha-0-Anteil; Weissanteil der **Alpha-0**-Pixel; mittlere RGB der **Alpha-255**-Pixel).

| Kennzahl ueber 84 Frames | Mittel ± Std | Min … Max |
|---|---:|---:|
| Breite / Hoehe (px) | 1483,7 ± 1180,0 / 702,0 ± 564,5 | 16…2536 / 8…1396 |
| Alpha-0-Anteil (%) | 79,67 ± 18,23 | 0,00…92,02 |
| Alpha-255-Anteil (%) | 5,41 ± 11,31 | 1,19…100,00 |
| Alpha 1–254 (%) | 14,93 ± 12,53 | 0,00…55,55 |
| transparente Pixel weiss (%) | 96,39 ± 15,41 | 0,00…100,00 |
| deckende Pixel Mittel RGB | 100,8/140,9/154,0 ± 39,7/47,7/47,8 | R 25…201 |
| Frame 19 (40x32) | Alpha0 13,36 %, Alpha255 31,09 %, transparent-weiss 90,06 %, deckend 55,2/130,4/195,9 | — |

Die 84 Frames schwanken **stark, nicht gleichmaessig**: 48 Frames sind ~2500 px breit,
23 Frames < 100 px, dazwischen **0** Frames (500–2000 px). Nur 3 Frames haben
transparent-weiss < 50 % (8, 23, 29); alle anderen tragen die aus BEFUND_51 bekannte
Weisskontamination im Alpha-0-Bereich (Gesamtmittel 96,39 %). Frame 19 ist mit 40x32
ein kleiner Cel und liegt damit im Groessen-Muster der 23 Klein-Cels, nicht als
einmaliger Ausreisser.

## 6. Urteil

**Der Sprung ist Frameinhalt (`cel`), nicht Bewegung:** Alle 21 Schwellen-Spruenge gehen
mit einem Cel-Wechsel einher (kein Sprung ohne Cel-Wechsel); die grossen Spruenge sind
`cel 67 -> 19` mit |Δluma| 25,50 und `cel 19 -> 57` mit 26,79, wobei die gleichzeitige
`blit`-Aenderung nur die Asset-Groesse des gewaehlten Cels ist (40x32 gegen 2516x1288 /
2528x1396) und `pos` nicht unabhaengig springt.

**Fix-Richtung (nur benannt):** an der Cel-Auswahl/Exportfolge von Kostuem 0063 ansetzen
(Cel 19 bzw. die kleinen Cels im 48-Frame-Loop, die den Vollbild-Nebel kurz ersetzen),
nicht an `pos`/`blit` oder an der Engine.
