# BEFUND 9 – HD-Modus Raum 9: Per-Stage-Baseline, dominante Stufe

**Stand:** Baseline auf `origin/main` (`ce243c6c`), Lane `fix/lane-c9a`. Raum 9,
400 Frames, eine ScummVM-Instanz, Xvfb `:99`. Die Zeitquelle ist ausschliesslich
die vorhandene Instrumentierung (`FRAME-TIMING`, `hdperf:` in `hd_state.log`);
es wurde keine eigene Stoppuhr gebaut.

## 1. Messaufbau

Laufzeit-Timing ohne Dumps (damit die Bildschreibzeit die Frame-Zeit nicht
aufblaeht), zusaetzlich ein Lauf mit `HD_DUMP_SEQ=1` fuer die Bildfolge:

```
FIFO=/opt/data/tmp/jev_cmd_comi-c.fifo
rm -f $FIFO && mkfifo $FIFO
cd reports/konform/issue9/run_baseline_nodump
DISPLAY=:99 JEV_CMD_FIFO=$FIFO HD_CAPTURE_ROOM=9 HD_EXIT_AFTER=400 \
  /opt/data/worktrees/comi-c/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=9 comi
```

Der Dump-Lauf ist identisch, nur mit `HD_DUMP_SEQ=1` und
`HD_DUMP_DIR=reports/konform/issue9/dumps_baseline` (Pfad nur fuer den Ablageort,
keine Auswirkung auf die Stufen-Zeiten). Beide Laeufe endeten mit `rc=0`,
13 `FRAME-TIMING`-Zeilen (Frames 0..399).

## 2. Baseline-Zahlen (Raum 9, 400 Frames)

Mittel ueber die 13 Messfenster (je 30 Frames). Rohdaten:
`reports/konform/issue9/baseline_stages.txt`, Logs in
`reports/konform/issue9/run_baseline_nodump/`.

| Stufe | Mittel | Anteil an `komposition gesamt` |
|---|---:|---:|
| Step 1 – HD-Hintergrund kopieren (`memcpy`) | 2,08 ms | 3,5 % |
| Step 2 – 8-Bit-Vordergrund/Upscale | 2,92 ms | 4,9 % |
| Vorstufe (Heil-Check) | 0,00 ms | 0 % |
| Maskenaufbau | 0,08 ms | 0,1 % |
| Zwischenschritt | 1,00 ms | 1,7 % |
| Step 2.5 – HD-Objekte | 6,85 ms | 11,6 % |
| **Step 2.6 – HD-Kostueme/Alpha-Blend** | **39,69 ms** | **66,9 %** |
| Present (`copyRectToScreen`) | 1,00 ms | 1,7 % |
| Summe der aufgezaehlten Stufen | 53,62 ms | 90,4 % |
| `objekte+kostueme+schrift` (Elternwert von 2.5+2.6) | 49,15 ms | 82,9 % |
| `komposition gesamt` | 59,31 ms | 100 % |
| `FRAME-TIMING avg` | 59,00 ms (17,0 fps) | – |

Mit `HD_DUMP_SEQ=1` steigt `FRAME-TIMING avg` auf 105,08 ms; die Stufen selbst
bleiben praktisch gleich (`step2.6` 41,77 ms). Die Differenz (~47 ms) ist das
Schreiben der Bildfolge, nicht die HD-Komposition. Fuer die Stufenbewertung ist
deshalb der Lauf ohne Dumps massgeblich.

## 3. Befund

Die Frame-Zeit in Raum 9 wird von **Step 2.6 (HD-Kostueme/Alpha-Blend)**
dominiert: 39,69 von 59,00 ms. Step 1 (Hintergrundkopie) ist mit 2,08 ms
bestätigt klein, Step 2.5 (Objekte) liegt bei 6,85 ms, Present bei 1,00 ms.
Damit ist die naechste Stufe eindeutig Step 2.6; eine Aenderung an Step 1 oder
am Present waere wirkungslos.

Die naechste Aenderung wird genau dort angesetzt und als zweiter Commit
gemessen; falls die Frame-Zeit nicht messbar sinkt, wird sie zurueckgenommen
und mit Zahl dokumentiert.

## 4. Dateien

- `reports/konform/issue9/run_baseline_nodump/` – Timing-Baseline (Log, stdout)
- `reports/konform/issue9/run_baseline/` – Lauf mit Bildfolge
- `reports/konform/issue9/baseline_stages.txt` – ausgewertete Stufen
- `reports/konform/issue9/parse_stages.py` – Auswerteskript
