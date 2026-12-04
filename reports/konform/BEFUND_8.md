# BEFUND 8 – Schatten sind deckend statt transparent

**Ergebnis:** Auf `origin/main` `d68ecd9f` ist der Guybrush-Schatten in Raum 44
**nicht deckend**. Er ist genauso weich wie die 8-Bit-Vorlage: Helligkeitsverhaeltnis
Schatten/Boden **0,789** (HD, HEAD) gegen **0,787** (8-Bit-Original). Ein deckender
Schatten laege nahe 0. Die Ursache des gemeldeten Verhaltens ist der in #29
(`d6f3039b`) behobene Kostuemschatten-Pfad; auf HEAD ist er bereits transparent.
**Kein erzwungener Codefix** – Beleg mit Zahl, Befehl und Bild.

> Branch-Hinweis: `origin/main` ist inzwischen `d68ecd9f` (enthaelt #35), nicht mehr
> `bfb6a792`. `bfb6a792` und der #29-Merge `d6f3039b` sind Vorfahren von HEAD
> (`git merge-base --is-ancestor ... HEAD`).

## 1. Reproduktion und Messkriterium

Raum **44** (Strand mit Kanone), statische Kamera, Guybrush-Schatten. Aufnahme auf
eigenem Display `:95` aus einem Lauf mit HD_DUMP_SEQ, damit HD-Komposit `h*.ppm` und
8-Bit-Vorlage `r*.ppm` **denselben Frame** zeigen:

```
cd /opt/data/worktrees/comi-b/run
DISPLAY=:95 JEV_CMD_FIFO=/opt/data/tmp/jev_cmd_comi-b.fifo \
  HD_CAPTURE_ROOM=44 HD_DUMP_SEQ=1 \
  HD_DUMP_DIR=/opt/data/worktrees/comi-b/reports/konform/issue8/run_head/dumps \
  HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=10 HD_FIXED_DELTA=20 HD_EXIT_AFTER=120 \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=44 comi
```

Alter Zustand als A/B (vor #29): derselbe Lauf mit `HD_NO_SHADOWBLEND=1` und
`HD_DUMP_DIR=.../run_head_old/dumps`.

**Messfenster** (aus BEFUND_29, 8-Bit-Koordinaten x 295..331, y 284..311):
- HD-Komposit `h*.ppm`: **x 590..662, y 568..622** (Faktor 2, `r` ist 594x480, `h` 1280x960, Kamera sdX=46/sdTop=0)
- Schattenpixel: 4088
- Bezugsflaeche “Boden ohne Schatten”: gleiches x, **y 624..679** direkt unter dem Schatten
- HD-Boden ohne Akteur: `hd/backgrounds/0044_armsdlr.png`, HD-Pixel `(hx,hy)` entspricht
  `bg(2*hx+184, 2*hy)` (184 = 46*4 aus `cam.txt`)

Alle Zahlen nachrechenbar mit:

```
cd /opt/data/worktrees/comi-b
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue8/mess_schatten.py
```

## 2. Messung

Repraesentativer Frame 10 (die 12 aufgenommenen Frames 0..11 liefern im Schattenfenster
dieselben Werte; volle Rohbilder im Archiv, siehe Abschnitt 6):

```
Fenster                       x 590..662, y 568..622      (4088 HD-Pixel)
Schattenpixel dunkler >20     2339 / 4088
Mittel / Median / MAD         139,17 / 146,83 / 33,04 Luma
Boden ohne Schatten           x 590..662, y 624..679      177,73 Luma
HD-Boden (Hintergrunddatei)   176,31 Luma im Schattenfenster

Verhaeltnis Schatten/Boden
  HD HEAD (Fix #29)            0,789
  8-Bit-Original               0,787   (Fenster 295..331 / 284..311, Boden 312..341)
  HD alt (HD_NO_SHADOWBLEND=1) 0,826
```

Das Verhaeltnis liegt klar ueber 0 und trifft die 8-Bit-Vorlage auf 0,002 genau. Der
Schatten ist also durchscheinend, kein deckendes Schwarz.

A/B auf genau den Pixeln, die der #29-Fix veraendert (Differenz > 25 Summe der
Kanaldifferenzen): **1108** Punkte je Frame im Schattenfenster, Verhaeltnis dort
**0,732** mit Fix gegen **0,869** ohne Fix (Boden scheint mit Fix deutlich durch).
Ausserhalb des Fensters aendern die 12 Frames 12765 Punkte (andere Figuren/Objekte).

## 3. Ursache im Code

Der Schatten unter Guybrush ist ein **Kostuemschatten** (`Actor::_shadowMode == 3`),
kein Blast-Objekt.

| Pfad | Datei:Zeile | Verhalten |
|---|---|---|
| 8-Bit-Cel-Schatten | `engines/scumm/base-costume.cpp:348-369` | Punkte mit Palettenindex < 8 werden zu `_shadowTable[(stufe<<8)+Hintergrundindex]`, also eine abgedunkelte Fassung des Bodens. Das ist die weiche Originaldarstellung. |
| HD-Kostuem, Alpha-0-Zweig | `engines/scumm/gfx.cpp:4090-4145` | Erkennt `_shadowPalette[(stufe<<8)+cleanP] == curP` und schreibt statt des 8-Bit-Brauns den HD-Hintergrund mit demselben Helligkeitsverhaeltnis (Fix #29). |
| HD-Objektpfad | `engines/scumm/gfx.cpp:3369` | `if (eo.mode == 3) continue;` – Blast-Schatten werden NICHT als HD-Textur gezeichnet; der weiche 8-Bit-Blit bleibt stehen. Kein HD-Objekt mit deckendem Alpha. |
| Blast-Schatten zeichnen | `engines/scumm/object.cpp:1865-1925` + `script_v8.cpp:1228` | `blastShadowObject` setzt mode 3; `drawBlastObject` zeichnet ihn ueber die Schattenpalette in die 8-Bit-Ebene. |

Damit gibt es fuer diesen Schatten keinen deckenden HD-Pfad: entweder er kommt als
8-Bit-Schattenpalette (weich) oder als transparente Abdunklung des HD-Bodens (#29).

## 4. Sichtpruefung

Vorgeschrieben ausgefuehrt (aber :99 war durch fremde Fenster belegt):

```
SICHT_BIN=/opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  bash /opt/data/projects/comi-hd/autopilot/sicht.sh 8 44
```

Ergebnis: Korrelation **0,082** (8bit 640x480 / hd 1600x1200), also unsicher; Logs
liegen als `reports/konform/issue8/sicht99_messung.txt` und `reports/sicht/8/*.run.log`.

Deshalb eigenes Paar auf `:95` aus **einem** HD_DUMP_SEQ-Lauf (h00010 + r00010,
gleicher Frame), HD auf das 8-Bit-Fenster beschnitten (1188x960):

```
Korrelation 0,911  (> 0,8)   Abweichung 423668 Pixel (37,1 %)
```

Abgelegt in `reports/sicht/8/` (`hd.png`, `8bit.png`, `diff.png`, `messung.txt`,
`meta.json`, `index.html`) und als Kopie in `reports/konform/issue8/`.
Der Schatten ist klein; zusaetzlich gibt es den NEAREST-Zoom
`schatten_zoom.png` (8-Bit | HD vor #29-Fix | HD HEAD) sowie
`schatten_vorher_zoom.png` / `schatten_nachher_zoom.png`.

## 5. Ergebnis / Entscheidung

Das gemeldete deckende Schwarz ist auf HEAD nicht reproduzierbar. Der Schatten ist
transparent und trifft die 8-Bit-Helligkeit. Damit ist Issue #8 nach heutigem Stand
durch #29 (`d6f3039b`) behoben. Die konkrete Frage mit drei Optionen steht in
`reports/sicht/8/meta.json` / `index.html`.

## 6. Dateien

- `reports/konform/issue8/mess_schatten.py` – Messung (reproduzierbar)
- `reports/konform/issue8/messung.txt`, `messung.json` – Zahlen
- `reports/konform/issue8/run_head/` – repr. Frame 10 (HEAD) + Log
- `reports/konform/issue8/run_head_old/` – repr. Frame 10 (HD_NO_SHADOWBLEND=1) + Log
- `reports/konform/issue8/{hd,8bit,diff,schatten_zoom}.png` – Sichtbelege
- Vollstaendige 12-Frame-Rohbilder: `/opt/data/projects/comi-hd/work/dumps/hd_seq.laneB8_issue8_20261203/` (verschoben, nicht geloescht)

---

# Runde 5 – HD-Schatten genau einmal anwenden

**Ergebnis Raum 28:** Auf `origin/main` (`6299a2ac`) ist der Mode-3-Kostuemschatten
unter Guybrush als deckender Braunwert im HD-Bild (Luma 76,5; Verhaeltnis zum
8-Bit-Boden **0,410**). Der Fix ueberspringt genau diesen Braunwert, setzt die
Alpha-Maske und laesst den bereits im Zielpuffer stehenden 8-Bit-Schatten stehen.
Danach: Luma **163,1**, Verhaeltnis **0,875** (Ziel 0,89 +- 0,03), also im Band.
Kontrollflaeche 435000 Punkte: **0 Aenderungen**, gleicher SHA256.

## 1. Baseline auf `origin/main`

Frischer Lauf auf dem Lane-Binärbaum (`6299a2ac`), Raum 28, `HD_CAPTURE_ROOM=28
HD_DUMP_SEQ=1 HD_EXIT_AFTER=140`, Dumps in `reports/konform/issue8/run28_r5_before/`.

```
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue8/mess_schatten_r5.py
```

```
Raum 28: feste Familienmaske aus Vorher-Frame, n=1976
  8-Bit-Schatten an den Familienpixeln 166.3 Luma
  8-Bit-Boden (Runde-4-Referenz)       186.4 Luma  8bit-Schatten/Boden 0.892
  Frame 0: Vorher 76.5 (0.410)  Nachher 163.1 (0.875)
  Frame 46: Vorher 76.5 (0.410)  Nachher 163.1 (0.875)
Kontrollflaeche 435000 px: geaendert 0, sha256 vorher 83b8abf5f6c40b5d nachher 83b8abf5f6c40b5d
Gesamt geaendert 5234 von 1228800; Schattenfamilie vorher 4910 nachher 158
```

Fenster wie Runde 3/4: HD `x 969..1055, y 650..726` (Skala 2), 1976 Familienpixel,
8-Bit-Schatten `x 484..527, y 325..362`, 8-Bit-Boden `x 484..527, y 323..361`
(Runde-4-Referenz, Luma 186,4). Die feste Maske stammt aus dem Vorher-Frame; beide
Frames (0 und 46) sind punktgleich.

## 2. Fix

Nur `scummvm/fork/engines/scumm/gfx.cpp`, im Alpha-255-Zweig des Kostuempfads
(vor dem Schreiben `dstRow[ox] = pix`): Fuer `_shadowMode == 3` und die gemessene
Braunfamilie (`R 140..205, G 30..80, B <= 15`) wird der HD-Braunpunkt nicht
geschrieben. Stattdessen wird `hdAlphaMask = 1` gesetzt und der Punkt per
`continue` uebersprungen. Damit bleibt der 8-Bit-Schatten im Zielpuffer stehen
und wird weder ein zweites Mal abgedunkelt noch vom spaeteren `rest8`-Durchlauf
durch HD-Hintergrund ersetzt. Runde 2/3 hatten den Punkt noch mit Alpha 140
schwarz geblendet; das war der Faktor 2,5 zu dunkel (`c0f3abb1`, nicht in main).

## 3. Nachher-Messung und Abnahme

Lauf mit demselben Befehl wie Baseline, Dumps in
`reports/konform/issue8/run28_r5_after/`.

| Kriterium | Soll | Ist |
|---|---|---|
| Raum 28 Luma(Schatten)/Luma(8-Bit-Boden) | 0,89 +- 0,03 | **0,875** (163,1 / 186,4) |
| Kontrollflaeche 435000 px | 0 Aenderungen | **0** (SHA256 `83b8abf5f6c40b5d` vor == nach) |
| Raum 40 Wasser | unveraendert | **unklar** (siehe 4) |

Zusatz: 5234 von 1228800 Pixeln aendern sich, alle in der Schattenfamilie
(4910 -> 158 Brauntreffer). Die 1976 Familienpixel bleiben an derselben Stelle.

## 4. Raum 40 Wasser: nicht sauber A/B messbar

Zwei getrennte Laeufe (Vorher-Binary und Fix-Binary, je `HD_CAPTURE_ROOM=40
HD_DUMP_SEQ=1 HD_CAPTURE_INV=1 HD_EXIT_AFTER=220`) erreichen unterschiedliche
Szenenstaende: Kamera `cw=468x480` im Vorher-Lauf gegen `cw=640x480` im
Nachher-Lauf, dazu animiertes Wasser zwischen den Prozessen. Ein pixelweiser
Vergleich ergibt 165267 geaenderte Punkte und ist damit **kein Beleg** fuer oder
gegen einen Fix-Effekt. Ein zweiter Versuch mit `HD_CAPTURE_FRAME=1
HD_CAPTURE_STEP=40 HD_FIXED_DELTA=20` (Dumps `run40_r5b_before/`,
`run40_r5b_after/`) ergab erneut verschiedene Staende (`cw=640x480` gegen
`514x480`, offenbar offenes Inventar im Nachher-Lauf), also weiterhin nicht
A/B-faehig. Messbar ist nur: die Braunfamilie in Raum 40 hat vorher
und nachher je **130** Punkte; der Codezweig greift ausschliesslich bei
`_shadowMode == 3`. Das Kriterium "Wasser unveraendert" bleibt in dieser Runde
**offen/unklar**, nicht abgenommen. Fuer einen belastbaren A/B muesste derselbe
Frame deterministisch (gleicher Szenenstand) aus beiden Binaerstaenden kommen.

## 5. Nachrechnen

```
cd /opt/data/worktrees/comi-b
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue8/mess_schatten_r5.py
```

Skriptpfad: `reports/konform/issue8/mess_schatten_r5.py` (skriptrelativ, direkt
erneut startbar). Belege: `reports/konform/issue8/run28_r5_before/` und
`run28_r5_after/` (Frames 0 und 46 sowie `cam.txt`/`frames.txt`/`run.log`),
`run40_r5_before/` und `run40_r5_after_inv/` (Frame 0).
