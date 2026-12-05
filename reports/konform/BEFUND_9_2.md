# BEFUND 9.2 – Ein Hebel in Step 2.6, Raum 9

**Stand:** Branch `fix/lane-b9b` (Basis `origin/main` 1764e776). Raum 9, 400 Frames,
Xvfb `:99`, eine ScummVM-Instanz je Lauf. Zeitquelle ist ausschliesslich die
vorhandene Instrumentierung (`FRAME-TIMING`, `hdperf:` in `hd_state.log`).

## 1. Baseline (nicht neu gemessen)

Aus `reports/konform/issue9_2/run_baseline_c` und `_d`, ausgewertet mit
`reports/konform/issue9/parse_stages.py`:

| Lauf | FRAME-TIMING avg | Step 2.5 | **Step 2.6** | komposition gesamt |
|---|---:|---:|---:|---:|
| `run_baseline_c` | 59,23 ms | 7,00 ms | **39,54 ms** | 59,54 ms |
| `run_baseline_d` | 57,85 ms | 5,69 ms | **38,77 ms** | 58,38 ms |
| Mittel | 58,54 ms | – | **39,16 ms** | – |

Rohlogs: `reports/konform/issue9_2/run_baseline_c/hd_state.log`,
`.../run_baseline_d/hd_state.log`; Auswertung `baseline_stages.txt`.

## 2. Aenderung

**Datei:** `scummvm/fork/engines/scumm/gfx.cpp:4037` (Flag) und
`scummvm/fork/engines/scumm/gfx.cpp:4245` (Verwendung).

`getenv("HD_NO_SHADOWBLEND")` stand mitten im Bildpunktpfad von Step 2.6 und
wurde fuer **jeden** durchsichtigen Punkt der Vollbild-Kostuemtexturen erneut
ausgewertet. Raum 9 verarbeitet rund 750.000 solcher Punkte je Bild
(`step2.6 costumes: px=750981`). Der Umgebungswert ist waehrend eines Eintrags
konstant; er wird jetzt einmal je Eintrag gelesen (`keinShadowBlend`) und im
Pixelpfad nur noch als bool geprueft. Das Bild ist unveraendert (gleicher
Zweig, gleiche Bedingung, nur ohne wiederholtes `getenv`).

Kein zweiter Umbau, keine Aenderung an Masken, Blend-Ergebnis oder Reihenfolge.

## 3. Nachher (identisch 2x gemessen)

| Lauf | FRAME-TIMING avg | Step 2.5 | **Step 2.6** | komposition gesamt |
|---|---:|---:|---:|---:|
| `run_after_d` | 33,31 ms | 6,62 ms | **14,38 ms** | 41,85 ms |
| `run_after_e` | 33,38 ms | 6,62 ms | **14,46 ms** | 41,31 ms |
| Mittel | 33,35 ms | – | **14,42 ms** | – |

Rohlogs: `reports/konform/issue9_2/run_after_d/`,
`reports/konform/issue9_2/run_after_e/`; Auswertung `after_stages.txt`.

## 4. Ergebnis

| Groesse | vorher (Mittel) | nachher (Mittel) | Gewinn |
|---|---:|---:|---:|
| **Step 2.6** | **39,16 ms** | **14,42 ms** | **-63,2 %** |
| FRAME-TIMING avg | 58,54 ms | 33,35 ms | -43,0 % |
| komposition gesamt | 58,96 ms | 41,58 ms | -29,5 % |

Der Hebel liegt mit 63,2 % deutlich ueber der 5-%-Schwelle und bleibt im Code.
Step 2.5 (6,62 ms) und Present (1,00 ms) sind praktisch unveraendert, die
Verbesserung stammt ausschliesslich aus Step 2.6.

## 5. Nachrechnen

```
python3 reports/konform/issue9/parse_stages.py \
  reports/konform/issue9_2/run_baseline_c/hd_state.log \
  reports/konform/issue9_2/run_baseline_d/hd_state.log \
  reports/konform/issue9_2/run_after_d/hd_state.log \
  reports/konform/issue9_2/run_after_e/hd_state.log
```

Messbefehl je Lauf (cwd `run/`):

```
FIFO=/opt/data/tmp/jev_cmd_comi-b9d.fifo
rm -f $FIFO && mkfifo $FIFO
DISPLAY=:99 JEV_CMD_FIFO=$FIFO HD_CAPTURE_ROOM=9 HD_EXIT_AFTER=400 \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=9 comi
```
