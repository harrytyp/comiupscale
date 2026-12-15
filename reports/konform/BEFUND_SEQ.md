# BEFUND SEQ: Sequenz-Pruefstand Flimmern und Streifenversatz (S1, Vorarbeit)

Stand 2026-12-15, Lane `/opt/data/worktrees/comi-b`, Branch `seq-pruefstand` von
`origin/main` `7e815ea5`. Kein Code in `gfx.cpp`, kein neuer `getenv`-Schalter,
`grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` = 21 unveraendert.
Kein Merge, kein Push, Score 14 / 982 / 0 unveraendert (nur Vorarbeit).

## Aufruf

Folgen mit unveraendertem `autopilot/sicht.sh` aufgenommen (Dump-Ordner unter
`/opt/data/local/comi-hd-repo/reports/sicht/`, uncommittet):

```
bash autopilot/sicht.sh seq-40 40
HD_DEBUG=1048576 bash autopilot/sicht.sh seq-40bit20 40
bash autopilot/sicht.sh seq-14 14
python3 harness/seq_metrics.py /opt/data/local/comi-hd-repo/reports/sicht/seq-40
python3 harness/seq_metrics.py /opt/data/local/comi-hd-repo/reports/sicht/seq-40bit20
python3 harness/seq_metrics.py /opt/data/local/comi-hd-repo/reports/sicht/seq-14
```

`harness/seq_metrics.py` schreibt `seq_metrics.csv` und `seq_metrics.json`.
Methode: Pixelvergleich `|Delta|>25` zwischen `h[i-1]` und `h[i]` an Stellen mit
`r[i]==r[i-1]` (auf 640er-Breite heruntergenommen, wie `dumps.scale_to`); je
horizontalem Streifen (16 Zeilen) bester `dx` gegen `r` mit Luma-Mittelabstand
und Suchraster aus `harness/shift_probe.py` (`dx` -24..24, Schritt 2).

## Kontrolle Raum 40 (Kriterium 2: gesperrt)

| Lauf | Frames | `flicker_px` Summe | `flicker_px` Maximum | Soll |
|---|---:|---:|---:|---|
| `seq-40` Standard | 34 | **7100** | 604 | <= 20 |
| `seq-40bit20` `HD_DEBUG=1048576` | 34 | **2790** | 604 | > 200 |
| Gegenprobe laenger: Standard `seq-40lang` | 113 | 21205 | 625 | - |
| Gegenprobe laenger: Bit20 `seq-40bit20lang` | 115 | 11508 | 625 | - |

Bit20 liegt mit 2790 px ueber 200, Standard liegt mit 7100 px ueber der Schwelle
20. **Kontrolle nicht bestanden, Thema gesperrt** (offene Stelle
`harness/seq_metrics.py:105-110`). Die gemessene Zahl ist nicht die
`changed_ohne_strip_summe` aus `BEFUND_WASSER28.md` (6 608 242 vs 0): im
Bildfolgen-Pixelvergleich aendert sich im fruehen Raum-40-Ablauf auch der
HD-Anteil dort, wo das 8-Bit-Bild flach/unveraendert ist, und Bit20 zeigt in
dieser kurzen Folge weniger statt mehr solcher Wechsel. Laengere Folgen (t bis
1,7 s) drehen das Vorzeichen nicht.

## Raum 14 (Huhn-Szene #41)

Folge `seq-14`: 33 Frames, `flicker_px` Summe **83634**, Maximum **3529**
(alle 30 Streifen bester `dx` = 0, Streuung 0). Damit ist #41-Flimmern mit
diesem Mass sichtbar: **83634 px** Summe (Zahl, kein Urteil).

| Frame | `flicker_px` | Frame | `flicker_px` | Frame | `flicker_px` |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 11 | 2446 | 22 | 2497 |
| 1 | 2451 | 12 | 2469 | 23 | 2561 |
| 2 | 2474 | 13 | 3424 | 24 | 3522 |
| 3 | 2516 | 14 | 2427 | 25 | 2591 |
| 4 | 2432 | 15 | 2580 | 26 | 2550 |
| 5 | 2583 | 16 | 2560 | 27 | 2594 |
| 6 | 2544 | 17 | 3529 | 28 | 2337 |
| 7 | 2893 | 18 | 3247 | 29 | 3314 |
| 8 | 2643 | 19 | 2460 | 30 | 2115 |
| 9 | 2241 | 20 | 2116 | 31 | 2454 |
| 10 | 2115 | 21 | 2466 | 32 | 2483 |

Streifen-Vektor (Median je 16-Zeilen-Streifen, 30 Streifen):
- `seq-40`: `4 3 1 0 0 1 3 2 0 0 0 0 0 0 0 0 0 0 -2 -2 0 0 0 0 0 0 0 2 3 4`,
  Streuung der Vektorwerte 1,4716.
- `seq-40bit20`: `4 3 1 0 0 1 3 2 0 0 0 0 0 0 0 0 0 -2 -20 0 0 0 0 0 0 0 0 2 3 4`,
  Streuung 3,9706 (Ausreisser -20 im Streifen 18 = Bit20-Streifenversatz).
- `seq-14`: alle 30 Streifen `0`, Streuung 0.

## Determinismus und Waechter

- Derselbe Ordner zweimal ausgewertet: bytegleiches CSV, md5
  `seq-14` `f429c8f900ce6be8f7194ae91a55e483` zweimal,
  `seq-40` `d3a8b62879290f1996c2dac435ecf98b` zweimal.
- `python3 /opt/data/projects/comi-hd/harness/regress.py
  /opt/data/projects/comi-hd/harness/baseline.json`: Exit 0,
  `33 Baseline, 38 jetzt, 5 neu (19, 30, 65, 66, 67), keine Regression`.
- Kein `gfx.cpp`, `hd/`, `config/object_map.json`, `state.json`, `release/`,
  `docs/` geaendert; Dumps nicht geloescht.

Naechster Schritt: Kontrollschwelle in `seq_metrics.py:105-110` gegen die
BEFUND_WASSER28-Trace-Zahl klaeren (geeignete Raum-40-Folge/Phase oder
HD-Rand-/Animationsfilter), danach S2 #41 Huhn mit dem Flimmer-Mass messen.

## 2026-12-15 S1b: Kontrolle Raum 40 nicht bestanden, Thema gesperrt (Abbruch)

Branch `seq-kontrolle` von `origin/main` `5e16bae7`. Kein Code in `gfx.cpp`,
kein neuer `getenv`-Schalter (`grep -c getenv scummvm/fork/engines/scumm/gfx.cpp`
= 21), Score unveraendert 14 / 982 / 0. Die vorhandenen Folgen wurden
nach `_measure_archive/seq_kontrolle_alt/` gesichert (nichts geloescht);
alle neuen Versuchsaufnahmen liegen unter
`_measure_archive/seq_kontrolle_versuche/`.

### Aufruf

```
python3 harness/seq_metrics.py /opt/data/local/comi-hd-repo/reports/sicht/seq-40
python3 harness/seq_metrics.py /opt/data/local/comi-hd-repo/reports/sicht/seq-40bit20
python3 harness/seq_metrics.py /opt/data/local/comi-hd-repo/reports/sicht/seq-14
```

### Zahlen mit unveraendertem Mass

| Lauf | Frames | `flicker_px` Summe | `flicker_px` Maximum | Soll |
|---|---:|---:|---:|---|
| `seq-40` Standard | 34 | **7100** | 604 | <= 20 |
| `seq-40bit20` `HD_DEBUG=1048576` | 34 | **2790** | 604 | > 200 |
| `seq-14` (#41) | 33 | **83634** | 3529 | - |

### Warum kein Filter die Sollwerte auf dieser Folge liefert

Offene Stelle bleibt `harness/seq_metrics.py:105-110` (`same_r` und
`flicker = ((delta > 25) & same_r).sum()`). Auf den vorhandenen Folgen ist
die Bit20-Flickermenge fast vollstaendig in der Standard-Menge enthalten:
Summen 7100 (Standard) bzw. 2790 (Bit20), gemeinsame Pixel-Frames 2766,
nur Bit20 24, nur Standard 4334. Jeder punktweise Filter auf `(h[i-1], h[i],
r[i-1], r[i])` zaehlt die gemeinsamen Ereignisse in beiden Laeufen gleich;
Bit20 braucht > 200, Standard muesste <= 20 bleiben, dafuer reichen die 24
Bit20-eigenen Pixel nicht. Geprueft wurden Einschraenkungen auf stabile
8-Bit-Kanten (`grad(r) > 25`, auch > 60/100/200), 3-Frame-stabile Kanten,
Flachbereiche, Rahmen ohne `h`-Naehe zu `r` (`non_non`), Rueckkehr-Muster,
Schwellen 25..150 und volle 2x-Aufloesung: Standard blieb stets groesser
als Bit20 bzw. ueber 20 (z. B. Kante `grad(r)>25`: 2658 vs. 1806;
`non_non`: 426 vs. 422; 3-Frame-Kante: 1512 vs. 682).

Gegenproben mit neuen, deterministischen Raum-40-Aufnahmen (alle ueber
`autopilot/sicht.sh`, `HD_FIXED_DELTA=5`, `random-seed=12345`):
- `seq-40late`/`seq-40bit20late` mit `HD_SCROLL_TEST=1 HD_CAM_FREEZE=1`
  (ruhige Kamera, `HD_CAPTURE_TIME=1`, 33 Frames): Standard 4428, Bit20
  4428 — `h` bytegleich, `redrawBGAreas` wird ohne Kamerabewegung nicht
  aufgerufen, Bit20 wirkt nicht.
- `seq-40frozent2`/`seq-40bit20frozent2` ab Save16 (35 Frames, gleiche
  `r`-Folge): 2326 vs. 2395, `h` bytegleich.
- `seq-40pant`/`seq-40bit20pant` ab Save16 (35 Frames): 2368 vs. 2368,
  `h` bytegleich.
- `seq-40pany`/`seq-40bit20pany` mit horizontalem Testantrieb (38 Frames,
  gleiche `r`-Folge): 6019 vs. 6179; Bit20 hat hier nur 55 Pixel-Frames
  exklusiv, Standard-Fehler aus Kamera-/HD-Bewegung ueberwiegen.

Damit ist die Kontrolle Raum 40 mit dem Sequenz-Pruefstand **gesperrt**:
die Ursache liegt nicht in einem zu breiten Filter allein, sondern in der
vorliegenden Bildfolge (Standard zeigt 8-Bit-Fallback-Flecken staerker als
Bit20; Bit20 zeigt in `seq-40` weniger statt mehr Wechsel). Die frueheren
Waechter bleiben gruen: derselbe Ordner zweimal ergibt bytegleiches CSV
(`seq-40` md5 `d3a8b62879290f1996c2dac435efc98b`, `seq-14` md5
`f429c8f900ce6be8f7194ae91a55e483`), `regress.py` Exit 0
(`33 Baseline, 38 jetzt, 5 neu (19, 30, 65, 66, 67), keine Regression`).
`seq-14` bleibt beim alten Mass bei Summe 83634 / Maximum 3529; #41-Flimmern
ist mit diesem Mass sichtbar (Zahl, kein Urteil).

Naechster Schritt: Eine Raum-40-Folge aufnehmen, in der die Kamera stillsteht
und `redrawBGAreas` ohne Streifenzeichnung durch animierte Raumobjekte
ausgeloest wird, oder die Messung auf die `hd_anim.log`-Groesse
`changed_ohne_strip` (`measure_refresh.py`) stuetzen; danach Filter in
`harness/seq_metrics.py:108-110` festlegen und S2 #41 messen.
