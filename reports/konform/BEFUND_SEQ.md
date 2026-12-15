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
