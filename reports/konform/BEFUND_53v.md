# BEFUND 53v – Fass bei Feld 52 vor/nach dem Oeffnen des HD-Bretts

Branch `fix/lane-b53v`, Basis `origin/main` = `8c09d6e7`. Gemessen wird nur der
erste Teil des Melder-Befunds (George22x, 2026-12-06T01:46): Bei Feld 52
verschwindet beim Oeffnen des Inventars ein Fass im Bild. Der zweite Teil
(Feld 51, keine Items) ist mit 53u auf `main` erledigt. Kein Code geaendert,
kein Build noetig; der Lane-Build steht bereits auf `8c09d6e7`.

## Frage

Aendert sich der Fassbereich bei Feld 52 zwischen "Brett zu" und "Brett offen"
im HD-Bild anders als im 8-Bit-Bild? Urteil a/b/c nach Vorgabe.

## Messort

- Feld 51: `walk 380 420` (belegt aus 53t/53u).
- Feld 52: `walk 600 380`, Nachbar rechts von Feld 51. Die Koordinate stammt aus
  `run_53s2.sh`/`run_53s3.sh`/`run_53s4.sh` (dort als Feld 52 mit
  `rclick 320 2` und `inv_after=1`). Die Zuordnung "Feld 52" stammt aus dem
  Melderbild; die Gitterkoordinate `600,380` ist ueber diese Laeufe belegt.
- Lauf `reports/konform/issue53/run_53v.sh`: Spielstand 99, Brett in Raum 14 mit
  `key i` schliessen, `room 22`, Feld 52, `dump`, `rclick 320 2`, warten,
  `dump`; danach Brett mit `key i` schliessen, Feld 51, `dump`, `rclick`,
  `dump`. `HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=2`.
- Ego im Lauf: Feld 52 `x=600 y=380`, Feld 51 `x=380 y=420` (summary.txt).
- Dumps/Logs unter `reports/konform/issue53/run_53v/` (`messung.txt`,
  `summary.txt`, `frames.txt`, `cam.txt`).

## Fassbereich (aus dem Lauf, nicht geraten)

`hd_state.log`, `F=127 ROOM OBJ: oi=44 obj=587 fl=0 state=1 pos=(472,176)
sz=(160x96) name=clring-a-keg-gone`. Das ist das einzige Objekt mit "keg" in
Raum 22; im Objekt-Mapping (`hd/object_map.json`, id 587,
`clring-a-keg-gone`) sind nur die Zustaende 0/1 hinterlegt. Bei Feld 52 ist
`sdX=280`, also Bildschirm `x=472-280=192..352, y=176..272` (8-Bit) bzw.
`x=384..704, y=352..544` (HD, 2x logisch). Die 8-Bit-Referenz beginnt am
selben Kameraanfang wie HD, daher gilt `hd_x=2*r_x` (an den Item-Kaesten aus
53u nachgeprueft).

## Laeufe / Vorher-Nachher

| Feld | Zustand | Dump | Frame | inv/active |
|---|---|---|---|---|
| 52 | Brett zu | `00041` | 251 | 0/0 |
| 52 | Brett offen | `00056` | 296 | 1/1 |
| 51 | Brett zu | `00085` | 383 | 0/0 |
| 51 | Brett offen | `00099` | 425 | 1/1 |

## Messung Fassbereich (Befehl: `run_53v/messung.txt`)

Kasten Feld 52: 8-Bit `x=192 y=176 w=160 h=96`; HD `x=384 y=352 w=320 h=192`.

| Ebene | `mean_abs` | `pixels_gt40` | Mittel VORHER -> NACHHER |
|---|---|---|---|
| 8-Bit Fass | 80.28 | 97.9 % (15032/15360) | 91.3 -> 80.3 |
| HD Fass | 83.02 | 97.8 % (60097/61440) | 89.5 -> 79.1 |

Vollbild Feld 52: 8-Bit `mean_abs=82.28, pixels_gt40=82.0 %`; HD
`mean_abs=77.97, pixels_gt40=82.6 %`. Beide Ebenen aendern sich also fast
gleich stark; die HD-Aenderung ist die Brettflaeche, kein HD-Sonderfall.

Systematische Suche nach "in 8 Bit unveraendert, in HD veraendert" (Maske
`dh>40 & dr<=20`, nur der von der 8-Bit-Referenz abgedeckte Bereich `x<720`):
6682 Pixel in 1207 kleinen Komponenten. Groesste Komponente 327 Pixel bei
`x=30..89, y=14..51` (weit weg vom Fass). Im Fasskasten liegen davon nur
**127 Pixel** (0.2 % der 61440 HD-Pixel), also keine zusammenhangende
Fass-Flaeche, die in 8 Bit stehen bliebe.

## Urteil: (a)

Das Fass verschwindet auch im 8-Bit-Bild, wenn das Brett aufgeht. Im
Fassbereich aendern sich 8-Bit 97.9 % und HD 97.8 % der Pixel (Differenz
0.1 Prozentpunkte); Mittelwerte und `mean_abs` liegen auf demselben Niveau.
Das Brett deckt die Szene in beiden Ebenen ab, es gibt keinen HD-spezifischen
Fehler in diesem Bereich. Keine Code-Aenderung. Beleg: das Inventarbrett ist
`obj=114` mit `sz=(640x472)` bei `(0,0)` (`ROOM OBJ`), deckt also den
Fasskasten `y=176..272` vollstaendig; `step2.6c inv-board: deferred=1
pos=(0,0) surf=2560x1888 drawn=4137910` steht bei `F=270`, also zwischen den
beiden Feld-52-Dumps.

## Kontrolle Feld 51 (Items aus 53u)

HD-Item-Kaesten `x=200/380/560/740, y=360, 160x112`, leerer Slot `x=920`;
8-Bit `x=100/190/280/370, y=180, 80x56`, leer `x=460` (wie `BEFUND_53u.md`).

| Ebene | paarweise `mean_abs` | paarweise `pixels_gt40` |
|---|---|---|
| HD NACHHER | **36.34** | **39.3 %** |
| 8-Bit NACHHER | 33.77 | 37.0 % |

`mean_abs` je Item gegen den leeren Slot: HD `21.9 / 40.1 / 26.5 / 16.0`,
8-Bit `20.4 / 37.2 / 23.7 / 15.1`. Die vier HD-Item-Kaesten sind damit klar
voneinander und vom leeren Slot unterscheidbar.

Gegenprobe 8-Bit: unser Feld-51-NACHHER-Dump `r00099` ist gegen den
53u-NACHHER-Dump `run_53u/dumps/r00044.ppm` **pixelgleich** (Vollbild
`pixels_gt40=0.0 %`, in den vier Item-Kaesten ebenfalls 0.0 %). Das 8-Bit-Bild
ist im Item-Bereich also unveraendert; die 53u-Items sind mit dem neuen Stand
weiter da.

## Vergleichsbild

`reports/konform/issue53/53v_vergleich.png`: NEAREST-Zoom auf den Fassbereich,
VORHER/NACHHER, oben 8-Bit (`r00041`/`r00056`, Faktor 4), unten HD
(`h00041`/`h00056`, Faktor 2), beide Ebenen beschriftet. Man sieht, dass in
beiden Ebenen dieselbe Brettflaeche an die Stelle der Szene tritt.

## Grenzen

- Nur ein Lauf je Zustand, ein ScummVM-Prozess.
- Die 8-Bit-Referenz deckt bei Feld 52 nur die linken `640-280=360` logischen
  Spalten ab (`seqW=MIN(640, vs->w-sdX)`); der Fasskasten `x=192..352` liegt
  vollstaendig darin, der rechte Fensterteil ist nicht vergleichbar.
- Der Fassbereich ist ueber den einzigen Keg-Raumobjekt-Eintrag (obj=587,
  `clring-a-keg-gone`, `pos=(472,176)`) bestimmt. Der Lauf zeigt `state=1`;
  das VORHER-Bild in diesem Kasten korreliert mit `bg_0022`/`state0`
  (0.70/0.73), nicht mit `state1` (0.52), also steht dort die Szene und nicht
  bereits das Brett.
- PPM-Dumps werden nicht committet, nur Textlogs, Befund und Vergleichsbild.

## Orchestrator-Gegenprobe (2026-12-06, eigener Lauf)

Selbst nachgerechnet an `run_53v/dumps` (die PPMs liegen ungetrackt im
Lane-Verzeichnis), Metrik wie `pixels_diff.py`: `mean_abs` = Mittel der
Kanalbetraege, `pixels_gt40` = Anteil Bildpunkte mit groesster Kanaldifferenz
ueber 40.

- 8-Bit Fass `x=192 y=176 160x96`: `mean_abs=80.28`,
  `pixels_gt40=15032/15360` (97.9 %), Mittel 91.3 -> 80.3. Deckungsgleich.
- HD Fass `x=384 y=352 320x192`: `mean_abs=83.02`,
  `pixels_gt40=60097/61440` (97.8 %), Mittel 89.5 -> 79.1. Deckungsgleich.
- Vollbild Feld 52: 8-Bit 82.28 / 82.0 %, HD 77.97 / 82.6 %. Deckungsgleich.
- Systemsuche `dh>40 & dr<=20`, 8-Bit-Referenz auf `x//2, y//2`, nur `x<720`:
  6682 Pixel, 1207 Komponenten (8-Nachbarschaft), groesste 327 Pixel bei
  `x=30..89 y=14..51`, danach 162, 154, 131. Deckungsgleich.
- Abweichung: die Maske im Fasskasten zaehle ich mit 106 Pixeln (halboffener
  Kasten, 0.17 %) oder 112 Pixeln (rechte und untere Kante eingeschlossen),
  nicht mit 127. Am Urteil aendert das nichts (rund 0.2 % in beiden
  Rechnungen, keine zusammenhaengende Fassflaeche), die Zahl 127 ist mit
  meiner Kastenrechnung aber nicht reproduzierbar.
- Zitate geprueft: `hd_state.log:1355` "F=127 ROOM OBJ: oi=44 obj=587 fl=0
  state=1 pos=(472,176) sz=(160x96) name=clring-a-keg-gone",
  `hd_state.log:2997` "F=270 step2.6c inv-board: deferred=1 pos=(0,0)
  surf=2560x1888 drawn=4137910" (liegt zwischen F=251 und F=296), `frames.txt`
  Zeilen 42/57/86/100 = Frames 251/296/383/425, `cam.txt` sdX 280/280/60/60.
