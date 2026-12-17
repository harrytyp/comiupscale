# BEFUND FOLGEZAHLEN – Bildfolgen mit `bildfolge.py` und `seq_metrics.py`

Stand 17.12.2026, Lane `build/bildfolge-lauf` von `origin/main` (`df7e5c26`), Rolle build.
Vorarbeit: kein Engine-Start, kein Build, keine Aenderung an Score-Zahlen (14 offene Issues /
982 HD-Objekte / 0 fehlende State-Dateien). `harness/bildfolge.py` und
`reports/konform/BEFUND_BILDFOLGE.md` stammen aus Cherry-Pick `958cb9f1` (Branch
`bildfolge-probe`). `harness/seq_metrics.py` liegt unveraendert von `origin/main` vor.
Rohfolgen: `/opt/data/local/comi-hd-repo/reports/sicht/` (uncommittet, unveraendert gelesen).

## Voller Lauf: Aufruf, Exit-Codes, CSV-Pfade

Alle vier Folgen wurden mit beiden Werkzeugen vollstaendig ausgewertet. Python:
`/opt/data/local/comi-hd-repo/.venv-upscale/bin/python3`.

`harness/bildfolge.py` (jeweils Exit 0):

```
python3 harness/bildfolge.py /opt/data/local/comi-hd-repo/reports/sicht/probe-60/seq --csv reports/konform/bildfolge_probe60.csv
python3 harness/bildfolge.py /opt/data/local/comi-hd-repo/reports/sicht/seq-40lang      --csv reports/konform/bildfolge_seq40lang.csv
python3 harness/bildfolge.py /opt/data/local/comi-hd-repo/reports/sicht/seq-40          --csv reports/konform/bildfolge_seq40.csv
python3 harness/bildfolge.py /opt/data/local/comi-hd-repo/reports/sicht/seq-14          --csv reports/konform/bildfolge_seq14.csv
```

`harness/seq_metrics.py` schreibt `seq_metrics.csv`/`.json` in den uebergebenen Run-Ordner.
Damit die Rohfolgen im Haupt-Repo nicht veraendert werden, wurde je Folge ein temporaerer
Run-Ordner mit `seq -> <Rohfolge>`-Symlink uebergeben (Log nennt die aufgeloeste Quelle);
die Ergebnisdateien wurden nach `reports/konform/` kopiert. Alle Aufrufe Exit 0:

```
python3 harness/seq_metrics.py <tmp>/probe60   # tmp/seq -> .../reports/sicht/probe-60/seq
python3 harness/seq_metrics.py <tmp>/seq40lang # tmp/seq -> .../reports/sicht/seq-40lang/seq
python3 harness/seq_metrics.py <tmp>/seq40     # tmp/seq -> .../reports/sicht/seq-40/seq
python3 harness/seq_metrics.py <tmp>/seq14     # tmp/seq -> .../reports/sicht/seq-14/seq
```

Ergebnis-CSV/JSON (in `reports/konform/`):

| Folge | `bildfolge.py` CSV | `seq_metrics.py` CSV | `seq_metrics.py` JSON |
|---|---|---|---|
| `probe-60/seq` | `bildfolge_probe60.csv` | `seq_metrics_probe60.csv` | `seq_metrics_probe60.json` |
| `seq-40lang` | `bildfolge_seq40lang.csv` | `seq_metrics_seq40lang.csv` | `seq_metrics_seq40lang.json` |
| `seq-40` | `bildfolge_seq40.csv` | `seq_metrics_seq40.csv` | `seq_metrics_seq40.json` |
| `seq-14` | `bildfolge_seq14.csv` | `seq_metrics_seq14.csv` | `seq_metrics_seq14.json` |

`stdout`/Logs und Exit-Codes der Aufrufe liegen im Scratch-Ordner (nicht versioniert);
alle acht Laeufe: Exit-Code 0.

## Zahlen je Folge (`bildfolge.py`, aus den CSV)

| Folge | Paare gesamt | ausgewertet | fehlende Paare (namentlich) | `flimmer_px` Summe | Median | Maximum | `flimmer_share` Median | `versatz_uneinheitlich` (Anzahl `true`) | Median `dx` / `dy` |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| `probe-60/seq` | 83 | 83 | 0 – keine (`h=83`, `r=83`, 83 `frames.txt`-Zeilen) | 14 | 0 | 2 | 0.000000 | 0 | 0 / 0 |
| `seq-40lang` | 113 | 113 | 0 – keine (`h=113`, `r=113`) | 16668 | 90 | 601 | 0.000610 | 113 | 0 / 0 |
| `seq-40` | 34 | 34 | 0 – keine (`h=34`, `r=34`) | 6759 | 125.5 | 601 | 0.000792 | 34 | 0 / 0 |
| `seq-14` | 33 | 33 | 0 – keine (`h=33`, `r=33`) | 46919 | 1332 | 2284 | 0.004336 | 0 | 0 / 0 |

Zusatz aus denselben CSV: `bildfolge` `dx`-Spanne/`dy`-Spanne je Frame –
`probe-60`: 0..0 / 0..0; `seq-40lang`: -1..3 / -2..8; `seq-40`: 0..0 / 0..8;
`seq-14`: 0..0 / 0..0. `versatz_uneinheitlich=true` zaehlt Streifen innerhalb *eines*
Frames (auch Frame 0), nicht zeitliche Aenderung zwischen Frames; daher bei `seq-40lang`
und `seq-40` alle Frames `true`, obwohl die ueber die Frames gemittelten Mediane 0/0 sind.

## Vergleich mit `seq_metrics.py` auf denselben Folgen

| Folge | Paare `bildfolge` / `seq_metrics` | `flimmer_px` Summe `bildfolge` / `seq_metrics` | Median `bildfolge` / `seq_metrics` | Maximum `bildfolge` / `seq_metrics` |
|---|---:|---:|---:|---:|
| `probe-60/seq` | 83 / 83 | 14 / 20 | 0 / 0 | 2 / 3 |
| `seq-40lang` | 113 / 113 | 16668 / 18028 | 90 / 104 | 601 / 604 |
| `seq-40` | 34 / 34 | 6759 / 7100 | 125.5 / 143.5 | 601 / 604 |
| `seq-14` | 33 / 33 | 46919 / 83634 | 1332 / 2497 | 2284 / 3529 |

- **Gleiche Paarzahl:** ja, auf allen vier Folgen (83 / 113 / 34 / 33), keine fehlenden Paare
  in beiden Werkzeugen.
- **Gleiche `flimmer_px`:** nein. Je Frame ist `bildfolge` immer `<= seq_metrics`; gleiche
  Frame-Werte nur in 77 Frames (`probe-60`, Abweichung max 1), 3 (`seq-40lang`, max 184),
  1 (`seq-40`, max 47), 1 (`seq-14`, max 1310). Kein Frame hat in `bildfolge` mehr Pixel.
- **Ursache der Flimmer-Abweichung:**
  - `harness/bildfolge.py:200-201` (`SCHWELLE=25`, Zeile 44) nimmt die Aenderung der
    **Luma-Mitte** `lum(h[i])-lum(h[i-1]) = mean(RGB)` (`harness/shift_probe.py:19-20`) und
    zaehlt `|Delta Mittelwert| > 25`.
  - `harness/seq_metrics.py:109-110` nimmt `max(|Delta R|, |Delta G|, |Delta B|) > 25`
    (Kanal-Maximum, Variable `delta` in Zeile 109).
  - Beide pruefen dieselbe r-Statik `same_r` (`bildfolge.py:199`, `seq_metrics.py:108`) und
    dieselbe HD-Skalierung per `[::2, ::2]` auf 640x480 (`bildfolge.py:95` ->
    `dumps.py:42-49`, `seq_metrics.py:38-42`); das Fenster ist bei gleichen Bildgroessen
    identisch (480x640, 307200 Pixel; `flimmer_share` nutzt denselben Nenner).
  - Da `|mean(Delta RGB)| <= max(|Delta Kanal|)` gilt, ist die `bildfolge`-Menge eine
    Teilmenge der `seq_metrics`-Menge. Gegenprobe auf `seq-14` ueber alle 33 Frames:
    `bildfolge`-Menge 46919, `seq_metrics`-Menge 83634, Schnitt 46919, nur `bildfolge` 0,
    nur `seq_metrics` 36715. Die Abweichung ist allein das Kanalpraedikat, keine
    Skalierungs- oder Fensterdifferenz.
- **Streifenversatz nicht deckungsgleich (Methode):** `bildfolge.py:45-46,104-105,115-116`
  teilt die Hoehe in bis zu **16** Streifen (bei 480 Zeilen 30 Zeilen je Streifen) und
  sucht je Streifen `(dx, dy)`; `seq_metrics.py:30,57,97-98` teilt in **30** Streifen zu
  **16** Zeilen und sucht nur `dx` (kein `dy`). Die `dx`-Mediane je Streifen sind daher
  verschieden: `seq-40` liefert bei `seq_metrics` den Vektor
  `4 3 1 0 0 1 3 2 0 0 0 0 0 0 0 0 0 0 -2 -2 0 0 0 0 0 0 0 2 3 4` (Streuung 1.47),
  `seq-40lang` enthaelt `-24` an der Suchgrenze (`MAX_DX=24`, Streifen 12-14,16,18-20,
  Streuung 10.54); `bildfolge` mittelt ueber 16 Streifen mit `dy`-Suche und kommt auf
  Median `dx=0`, `dy=0` (Spannen oben). `probe-60` und `seq-14` haben in beiden Werkzeugen
  `dx=0` auf allen Streifen (Streuung 0).
- **Abgleich mit `BEFUND_SEQ.md`:** die aktuellen Laeufe reproduzieren `seq-40` (7100) und
  `seq-14` (83634) exakt, inklusive bytegleicher CSV (`md5 d3a8b628...` bzw.
  `f429c8f9...` wie dort genannt). Die vorhandene `seq-40lang`-Folge liefert mit dem
  unveraenderten `seq_metrics.py` aktuell **18028** (nicht 21205 aus `BEFUND_SEQ.md`), bei
  gleicher Framezahl 113; die Rohfolge im Haupt-Repo ist unveraendert gelesen und nicht Teil
  dieses Commits.

## Grenzen

Zahlen, kein Urteil; keine Aussage zu #41/#60/#51/#28/#20 in diesem Vorlauf. Keine
Aenderung an Engine, Build, `harness/seq_metrics.py`, `harness/shift_probe.py`,
`harness/dumps.py`, `harness/room_by_room.py`, `docs/`, Assets, `state.json`.
