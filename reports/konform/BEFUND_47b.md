# Befund #47b – Raum 14: Huhn-Zeichnungen vor und nach Verlassen/Rueckkehr

Stand 2026-12-05, Lane `fix/lane-b47b` auf `ef74ae3c` (= origin/main).
Binary `scummvm/fork/build-x11/scummvm` vom 2026-12-05 00:11; der Code ist
gegenueber `25eb9f73` unveraendert (danach nur Report-Commits). Reine Messung:
kein Fix, kein Code, kein Build.

## Frage

Entstehen nach Verlassen und erneutem Betreten von Raum 14 mehr
Huhn-**Zeichnungen**, mehr Huhn-**Akteure**, oder beides? Zeigt die
8-Bit-Ebene dieselbe Zahl Zeichnungen? Als Huhn-Kostueme gelten wie in
`BEFUND_47.md` die Kostueme `0067`, `0068`, `0069`, `0070`.

## Messaufbau

Savegame ist der Issue-#47-Anhang, entpackt nach
`reports/konform/issue47/run_save47/saves/comi.s14`
(SHA-256 `332192f8a89ae650e4aa7cb810d01476de8d780347354d4883bf3a401b6a3cbd`).
Beide Laeufe kopieren dieses Savegame frisch und laden Slot 14.

Aufruf ueber `reports/konform/issue47b/run_capture.sh` (nutzt nur vorhandene
Harness-Schalter `HD_LOAD_SLOT`, `HD_TRACE_DRAW`, `HD_DUMP_SEQ`,
`HD_CAPTURE_ROOM`, `HD_CAPTURE_INV`, `HD_EXIT_AFTER`; keine neuen Debug-Flags):

```
bash reports/konform/issue47b/run_capture.sh runA 120 none
bash reports/konform/issue47b/run_capture.sh runB 360 return
```

- `runA`: nur erster Aufenthalt, `F=0..119`; Huhn-Zeichnungen ab `F=14`
  (Load davor), also erster Aufenthalt `F=14..119` (106 Frames).
- `runB`: im Harness `room 9` nach Frame 60 und `room 14` nach Frame 90
  gesendet. Im Log steht `ROOM CHANGE` nach room 9 bei `F=62` und nach
  room 14 bei `F=91`. Phasen: erster Aufenthalt `F=14..61` (48 Frames),
  Karte `F=62..90`, nach Rueckkehr `F=91..359` (269 Frames).

Beide Laeufe laden dasselbe Savegame; `runA` ist die Kontrolle fuer den
ersten Aufenthalt, `runB` enthaelt zusaetzlich Verlassen und Rueckkehr.

Logformat der gezaehlten Zeilen:
`F=<f> DRAW kostuem actor=<a> costume=<c> cel=<n> hd=(x,y) 8bit=(x,y) blit=WxH ...`.
`N` = Zeichnungen, `M` = verschiedene `hd`-Boxen, `M8` = verschiedene
`8bit`-Positionen, `K` = verschiedene `actor`-Werte pro Frame und Kostuem.

## Nachrechnen und Abweichung

Die vorhandenen Auswertungen wurden erneut erzeugt:

```
python3 reports/konform/issue47b/analyze_return.py \
  --state reports/konform/issue47b/runA/hd_state.log --first-end 119
python3 reports/konform/issue47b/analyze_return.py \
  --state reports/konform/issue47b/runB/hd_state.log \
  --first-end 61 --return-start 91
```

`diff` gegen `dup_summary_A.txt` und `dup_summary_B.txt`: **keine Abweichung**
(beide Diffs leer). Fuer die 8-Bit-Positionen kam `analyze_8bit.py` hinzu:

```
python3 reports/konform/issue47b/analyze_8bit.py \
  --state reports/konform/issue47b/runA/hd_state.log --first-end 119
python3 reports/konform/issue47b/analyze_8bit.py \
  --state reports/konform/issue47b/runB/hd_state.log \
  --first-end 61 --return-start 91
```

Wichtig zur vorlaeufigen Zahl aus `dup_summary_B.txt`: dort steht
`frames_with_duplicate_actor_draw=359`. Das zaehlt **jede** Kostuemdoppelung,
also auch `actor=1 costume=0002` (EGO), der in jedem Frame zweimal gezeichnet
wird. Fuer das Huhn `actor=24 costume=0067` sind es **90 Frames**, nicht 359.

## Ergebnisse

### Akteure

Menge der Huhn-`actor=`-Werte (Kostueme 0067..0070), Rohlog:

```
L=reports/konform/issue47b/runB/hd_state.log
# vor Rueckkehr, F=14..61
awk '$1~/^F=/{split($1,a,"=");f=a[2]} f>=14&&f<=61&&/DRAW kostuem/&&($0~/costume=0067 /||$0~/costume=0068 /||$0~/costume=0069 /||$0~/costume=0070 /){for(i=1;i<=NF;i++)if($i~/^actor=/)print $i}' "$L" | sort -u
# nach Rueckkehr, F=91..359 (gleicher Ausdruck mit f>=91&&f<=359)
```

- erster Aufenthalt: `18, 20, 22, 23, 24` = **5 Akteure**
  (18/20=0069, 22=0068, 23=0067, 24=0070)
- nach Rueckkehr: `20, 21, 23, 24, 26, 27, 29, 30` = **8 Akteure**
  (20/21/23/27/30=0068, 24/26/29=0067)
- neu ab `F=91`: **21, 26, 27, 29, 30**; nicht mehr gezeichnet: **18, 22**

Erstes Auftreten und Fruehbestand:

```
for a in 21 26 27 29 30; do
  grep -oE "^F=[0-9]+ DRAW kostuem actor=$a " "$L" | head -1
done
```

Alle fuenf liefern als erste Zeile `F=91 DRAW kostuem actor=...`. In `runA`
und in `runB` vor `F=91` kommt keiner dieser Akteure vor (jeweils 0 Treffer).
Sie erscheinen also genau im Frame des Wiedereintritts. Ob der Actor-Slot im
Engine-Heap schon vorher existierte, ist aus dem Trace nicht ablesbar; das Log
enthaelt keine Actor-Allokation. Belegt ist: vor dem Wiedereintritt werden sie
nirgends gezeichnet.

### Zeichnungen pro Frame

| Phase | Kostuem | Frames | N pro Frame | M HD-Boxen | M8 8bit-Positionen | K Akteure |
|---|---|---:|---|---|---|---|
| erster Aufenthalt `F=14..61` | 0067 | 48 | 1 | 1 | 1 | 1 (`23`) |
| | 0068 | 48 | 1 | 1 | 1 | 1 (`22`) |
| | 0069 | 48 | 2 | 2 | 2 | 2 (`18,20`) |
| | 0070 | 48 | 1 | 1 | 1 | 1 (`24`) |
| nach Rueckkehr `F=91..359` | 0067 | 269 | 3 (179 Frames), 4 (90 Frames) | wie N | wie N | 3 (`24,26,29`) |
| | 0068 | 269 | 5 | 5 | 5 | 5 (`20,21,23,27,30`) |
| | 0069 | 0 | – | – | – | – |
| | 0070 | 0 | – | – | – | – |

Summe pro Frame: erster Aufenthalt `1+1+2+1 = 5` Zeichnungen (5 Akteure,
5 8bit-Positionen). Nach Rueckkehr `3+5 = 8` bzw. in 90 Frames `4+5 = 9`
Zeichnungen (8 Akteure, 8 bzw. 9 8bit-Positionen). `runA` bestaetigt den
ersten Aufenthalt ueber 106 Frames mit exakt denselben Werten (`0067=1/23`,
`0068=1/22`, `0069=2/18,20`, `0070=1/24`).

Rohzaehlung der Zeichnungen (Beispiel 0067):

```
awk '$1~/^F=/{split($1,a,"=");f=a[2]} f>=91&&f<=359&&/DRAW kostuem/&&/costume=0067 /' "$L" | wc -l
# 897
awk '$1~/^F=/{split($1,a,"=");f=a[2]} f>=91&&f<=359&&/DRAW kostuem/&&/costume=0067 /{for(i=1;i<=NF;i++)if($i~/^actor=/)print $i}' "$L" | sort | uniq -c
# 359 actor=24, 269 actor=26, 269 actor=29
```

### Doppelzeichnung von Akteur 24 (Kostuem 0067)

`actor=24` wird in `F=91..359` in **90 Frames** zweimal gezeichnet:
359 Zeichnungszeilen auf 269 Frames. In allen 90 Frames ist eine der beiden
Zeichnungen genau `cel=6 hd=(-184,372) 8bit=(-46,93)` (statisch), die andere
ist ein animiertes Cel an anderer `hd`/`8bit`-Position. Alle 90 Frames haben
zwei **verschiedene** 8bit-Positionen (kein Frame mit gleicher Position).

```
awk '$1~/^F=/{split($1,a,"=");f=a[2]} f>=91&&f<=359&&/DRAW kostuem actor=24 costume=0067 /{cnt[f]++} END{n=0;for(f in cnt)if(cnt[f]>1)n++;print n}' "$L"
# 90
```

Frames mit Doppelzeichnung `actor=24 / 0067`:

```
91,93,94,95,96,97,111-127,129-132,147-179,181-182,198-199,
215-216,232-233,249-250,266-267,283-286,302-303,318,320-324,
340-343,358-359
```

(volle Liste abzueglich der Bereiche: 91, 93-97, 111-127, 129-132, 147-179,
181-182, 198-199, 215-216, 232-233, 249-250, 266-267, 283-286, 302-303, 318,
320-324, 340-343, 358-359). `F=92` ist z. B. **nicht** dabei.

### 8-Bit-Ebene

`analyze_8bit.py` zaehlt pro Frame und Kostuem die Menge der
`8bit=(x,y)`-Positionen (`M8`):

```
python3 reports/konform/issue47b/analyze_8bit.py \
  --state reports/konform/issue47b/runB/hd_state.log \
  --first-end 61 --return-start 91
```

Ergebnis: In **allen** Phasen und Kostuemen gilt `M8 = N`
(`n_gt_m8_frames=0`, `dup8_frames=0`). Die 8-Bit-Ebene hat also genau so viele
verschiedene Huhn-Zeichnungspositionen wie die HD-Ebene Zeichnungen. Auch die
Doppelzeichnung von `actor=24` ist auf der 8-Bit-Ebene vorhanden: in allen 90
Frames zwei verschiedene Positionen, z. B. `F=91` mit `8bit=(-47,87)` und
`8bit=(-46,93)`. Es handelt sich damit nicht um ein reines HD-Overlay-Artefakt.
Gemessen wurden die `8bit`-Koordinaten aus dem Zeichenlog, kein Pixelvergleich.

## Antwort

Nach Verlassen und Rueckkehren entsteht **beides**:

- **mehr Akteure**: 5 → 8 Huhn-Akteure. `21, 26, 27, 29, 30` werden erst ab
  dem Wiedereintritt (`F=91`) gezeichnet, `18` und `22` nicht mehr.
- **mehr Zeichnungen**: 5 → 8 Zeichnungen pro Frame, in 90 Frames 9. Der
  Unterschied 8→9 ist die Doppelzeichnung von `actor=24 costume=0067`
  (statisches `cel=6` plus animiertes Cel). Diese 90 Frames sind der einzige
  Huhn-Fall mit `N > K`.

Die 8-Bit-Ebene zeigt dasselbe: `M8 = N` in jedem Frame, und die
Doppelzeichnung von Akteur 24 erscheint als zwei verschiedene 8bit-Positionen.
Mehr Zeichnungen und mehr Akteure treten also gemeinsam auf; die zusaetzliche
Zeichnung in 90 Frames ist eine Doppelung eines bereits vorhandenen Akteurs
(24), der Grossteil des Zuwachses sind aber echte neue Akteure.

Kein Fix, kein Code, kein Build. Die Kernfrage „mehr Zeichnungen oder mehr
Akteure" ist beantwortet; offen bleibt nur die Engine-interne Unterscheidung
„Actor neu angelegt vs. reaktiviert", weil der Trace keine Allokation loggt.

## Grenzen

- Kein Pixelvergleich der 8-Bit-Referenz; nur die `8bit=(x,y)`-Felder des
  Zeichenlogs. Die Zahl der Positionen ist belegt, nicht die Pixelgleichheit.
- Kein Actor-Allokationslog: „ab F=91 neu gezeichnet" ist belegt, „im Speicher
  neu angelegt" nicht.
- Nur ein Verlassen-/Rueckkehr-Zyklus. Ob sich die Akteurszahl bei weiteren
  Zyklen weiter erhoeht, ist mit diesen Daten nicht entschieden.
- Die generische Dublettenzahl des alten Skripts (`359`) enthaelt EGO
  (`actor=1 costume=0002`) und ist fuer Huhn-Zaehlungen nicht zu verwenden.

## Rohdaten

- Skripte: `reports/konform/issue47b/analyze_return.py`,
  `reports/konform/issue47b/analyze_8bit.py`,
  `reports/konform/issue47b/run_capture.sh`
- Zusammenfassungen: `dup_summary_A.txt`, `dup_summary_B.txt`,
  `dup8_summary_A.txt`, `dup8_summary_B.txt`,
  `zusammenfassung_A.txt`, `zusammenfassung_B.txt`
- Zaehlungen: `zaehlung_A_0067-0070.csv`, `zaehlung_B_0067-0070.csv`
- Logs: `runA/hd_state.log`, `runA/run.log`, `runB/hd_state.log`,
  `runB/run.log`
