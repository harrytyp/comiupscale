# BEFUND Issue #60 – Grafik-Glitch beim Raumwechsel

Lane `comi-c`, Branch `fix/lane-c60c` (Basis `origin/main`), 2026-12-08.
Kein Fix, keine Code- oder Asset-Aenderung; `hd/` unangetastet.

## Ergebnis in einem Satz

Sichtpaar fuer Raum 29 aus dem vorhandenen Wechsel-Lauf 30->29->30:
`reports/sicht/60/{8bit.png,hd.png,diff.png}`, gewaehlt als erster Frame
nach dem Wechsel (`h00033`/`r00033`, Dump-idx 33, frames.txt `frame=68`).
Zusaetzlich liegt mit `zwischen_f0062.png` das tatsaechlich dargestellte,
kurz gehaltene Zwischenbild des Wechsels bei.

## Herkunft des Paares

- Rohmaterial ist der bereits im Lane-Verzeichnis liegende, untracked Lauf
  `reports/konform/issue60/run_switch/` (abgebrochener Lauf, rc=143). Die
  h-/r-PPM-Dumps wurden NICHT neu erzeugt und wegen Groesse (>300 MB) nicht
  committet; committet sind Skripte, Auswertungen und Logs.
- Der Lauf bootet Raum 30 und schickt per FIFO `room 29`, dann `room 30`
  (`run_switch/run.sh`-Vorlage: `run_switch.sh`). 110 h-/r-Frames.
- Paar: `run_switch/dumps/h00033.ppm` (HD, 1280x960) und `r00033.ppm`
  (8-Bit-Referenz, 640x480) desselben Frames.

## Gepruefte Zahlen (alle nachrechenbar)

Reproduktion im Lane-Verzeichnis, `venv` wegen `scipy`:

```
cd reports/konform/issue60
/opt/data/local/comi-hd-repo/venv/bin/python verify_60.py        # Belege
/opt/data/local/comi-hd-repo/venv/bin/python measure_60_pair.py \
    run_switch/dumps ../../sicht/60                              # Paar + messung.txt
```

Ausgabe `verify_60.txt` (Abschnitte 1-5):

1. **Raum der Screenshots** (grau, 320x240, Korrelation gegen alle
   `hd/backgrounds/*.png`):
   - `s60_1.png` (1313x983) -> `0029_voodoo-e` **0,8565** (zweitbester
     `0064_portrait` 0,3802). Gegen Wechsel-Dumps: `h00033` (Raum 29)
     **0,8487**, `h00000` (Raum 30) -0,1758. -> **Raum 29**.
   - `s60_2.png` (1312x982) -> `0013_plndrmap` **0,8671** (zweitbester
     `0023_clring-b` 0,4531). -> **Raum 13 (Karte)**.
   - Die beiden Screenshots zeigen verschiedene Raeume; ausgestellt ist
     Raum 29 (s60_1).
2. **Raumwechsel im Dump:** `r_i` gegen `r_(i-1)` springt bei
   Dump-idx 33 (`frame=68`) auf MAE **65,49** (Korr. -0,124) und bei
   idx 70 (`frame=142`) auf **65,70** (-0,108). idx 33 = erster Frame
   nach 30->29.
3. **Native HD-vs-8-Bit-Abweichung** (r 640x480 per LANCZOS auf
   h 1280x960, Summe ueber 3 Kanaele):
   - Raum 29 (idx 33..69, 37 Frames): MAE **6,57..6,58**, Korr. **0,9706**,
     **18,7 %** der Pixel > 25.
   - Raum 30 vorher (idx 0..32): MAE 5,83..5,85. Nachher (idx 70+):
     6,38..6,39.
   - Max **6,5839**; gewaehlt im Plateau (>= 99,5 % vom Max) der frueheste
     Frame idx 33 mit **6,5757** (99,88 % vom Max) = Wechsel-Frame.
4. **Differenz des Paares** (`h00033`/`r00033`): mittlere Summen-Differenz
   **19,73**, **18,72 %** > 25, staerkster 8x8-Block Summe **661,8** bei
   h(176,160) = Spiel **(88,80)**. Groesste Cluster (Summe>60):
   Spiel (155,179)-(210,292) Flaeche 8453 max 720;
   (64,40)-(131,98) 3702 max 714; (389,7)-(530,58) 1818 max 336;
   (324,108)-(357,152) 1059 max 478.
5. **Dargestelltes Fenster** (`display/frames`, 640x480, 30 fps, 301 Frames):
   groesste Spruenge `f0072->f0073` MAE **72,74** und `f0168->f0169`
   **75,15** = die beiden Raumwechsel. Dazwischen steht ein Zwischenbild:
   `f0062..f0072` (11 Frames ~0,37 s) bzw. `f0163..f0168` (6 Frames
   ~0,20 s). `f0062`: Helligkeit 66,90 (f0060 vorher 54,48, f0073 nachher
   98,46), Korr. zu f0060 **+0,7235** (MAE 13,46), zu f0080 **-0,0319**
   (MAE 72,80) - weder alter noch neuer Raum.

## Grenzen

- Das Sichtpaar zeigt den **stehenden** HD-vs-8-Bit-Unterschied des ersten
  Raum-29-Frames, nicht den kurzen Zwischenzustand selbst (dafuer gibt es
  in diesem Lauf keine 8-Bit-Referenz).
- Ob das gehaltene Zwischenbild (`zwischen_f0062.png`) der gemeldete Glitch
  oder eine gewollte Wechsel-/Ladeanzeige ist, ist mit den vorhandenen
  Daten nicht entschieden - genau das ist die Frage an den Melder.
- Der zweite Screenshot (Raum 13) ist nicht als Paar ausgestellt.
- PPM-Dumps und `display/cap.mkv` bleiben untracked (Groesse).

## Artefakte

- `reports/sicht/60/`: `8bit.png`, `hd.png`, `diff.png`, `8bit_nativ.png`,
  `messung.txt`, `meta.json`, `index.html`, `zwischen_f0062.png`,
  `screenshot_s60_1.png`.
- `reports/konform/issue60/`: `measure_60_pair.py`, `verify_60.py`,
  `verify_60.txt`, vorhandene `analyze_60.py`/`analyze_*.txt`, Lauf-Skripte,
  Logs, `s60_1.png`, `s60_2.png`, `wechsel_38_39.png`.
