# Sicht #29 Teil 2: Widerspruch Vision-Gate vs. Braun-Pixel-Messung, Raum 44

## Aufnahme

- Frischer Lauf: `SICHT_OUT="$PWD/reports/sicht/29-mess" bash /opt/data/projects/comi-hd/autopilot/sicht.sh 29 44 0`
- 32 HD-Frames und 32 8-Bit-Frames (h00000..h00031 / r00000..r00031), Abbruch rc=0.
- Gewaehltes Paar nach der ueblichen Regel: `h00018.ppm/r00018.ppm`, Korrelation 0,979,
  `ausrichtung.txt` beginnt mit `sicher`.
- `meta.json`: `issue=29`, `room=44`, `stand=2026-12-19`, kein `ersatzpaar`, `seq/` und `run/` entfernt.

## Messdefinition (uebernommen aus reports/sicht/29 / Branch sicht29-gate)

- Deckend braun: `R > G > B` mit `40 <= R <= 80`.
- Mittlere Luma: `0.299*R + 0.587*G + 0.114*B`.
- Messfenster: `520,520,240,180` = `x=520..759`, `y=520..699` in `hd.png` und `8bit.png`
  (beide 1188x960). Das Fenster enthaelt Figur (Beine/Schuhe) und Schatten auf der Zinne.
- Messquelle: HH-`hd.png`/`8bit.png` (F18) sowie dieselben Frame-Paare aus `seq/` vor dem Loeschen
  (F0, F31), 8-Bit jeweils mit LANCZOS auf 1188x960 skaliert wie in `sicht.sh`.

## Braun-Pixel- und Luma-Tabelle (Fenster 520,520,240,180; 43200 Pixel)

| Frame | HD braun (px, %) | 8-Bit braun (px, %) | Faktor HD/8-Bit | Luma HD | Luma 8-Bit |
|---|---:|---:|---:|---:|---:|
| F00000 (Start) | 1337, 3,09 % | 1003, 2,32 % | 1,33 | 154,31 | 154,30 |
| F00018 (Paar)  | 1337, 3,09 % | 1003, 2,32 % | 1,33 | 154,31 | 154,30 |
| F00031 (Ende)  | 1337, 3,09 % | 1003, 2,32 % | 1,33 | 154,31 | 154,30 |

Das Fenster um Figur und Schatten ist ueber alle 32 Frames pixelgleich (Figurenbewegung im Lauf
nicht vorhanden); die drei Messzeilen sind daher identisch. Die fruehere Einzelmessung im engen
Schattenfenster (590..663,568..623) ergab HD 260 (6,3 %) gegen 8-Bit 172 (4,2 %), Faktor 1,51,
also ebenfalls unter 2x. Die Schwelle `HD >= 2x 8-Bit` wird in keinem Fenster erreicht; die Luma
ist praktisch gleich (Differenz 0,01).

## Vision-Gate

Befehl (Frage woertlich wie vorgegeben; `--sicht` ergaenzt, damit der frische Ordner
`reports/sicht/29-mess` statt des alten `reports/sicht/29` gelesen wird):

```
/opt/data/local/comi-hd-repo/venv/bin/python3 harness/vision_gate.py gate \
  --issue 29 --raum 44 --sicht reports/sicht/29-mess \
  --fenster 520,520,240,180 \
  --frage "Ist im rechten HD-Bild unter der Figur ein brauner Schatten sichtbar, der im linken 8-Bit-Bild fehlt oder deutlich schwaecher ist?"
```

- Exitcode: **0 (bestanden)**.
- Beide Modelle einig: `xiaomi/mimo-v2.6-flash` = ja, `xiaomi/mimo-v2.6-pro` = ja
  (`status_text: "beide Modelle einig: ja"`).
- Belege kopiert nach `vision_gate/ergebnis.json` und `vision_gate/montage.png`.

## Urteil

kein messbarer Unterschied, Gate durch schwaches Merkmal/weiche Frage gestuetzt

## Vorschlag an den Planer

1. #29 ueber die Sicht-HTML / das Entscheidungsblatt schliessen: die frische Messung zeigt keinen
   messbaren Unterschied (Faktor 1,33, Luma 154,31 vs. 154,30), das Gate-Exit 0 traegt nur die weiche Frage.
2. Keinen Code-Fix und keine Asset-Aenderung suchen; Gate-Frage nicht als Beleg werten.

## Score-Zeile

`COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
(Lauf `score_projects.py` 2026-12-19T05:36:41Z; HD-Objekte und State-Dateien wie erwartet,
offene Issues 7 statt erwarteter 12 im aktuellen Live-Abgleich).

Rolle coder: kein Code, kein Fix, kein Build; Builder muss nichts pruefen.
