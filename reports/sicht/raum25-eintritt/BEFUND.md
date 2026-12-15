# Befund Raum-25-Eintritt: FIFO-Lauf gegen Boot-Param-Lauf (#27/#46)

**Antwort in einem Satz:** Die Naht sitzt in beiden Eintrittswegen an
derselben Raumstelle (Spalte 640, vs-Ringgrenze); der Eintrittsweg
bewegt sie nicht — aber die im Briefing festgelegte Messung
„r-Frame, x=296 auf 640 Breite" ist in **beiden** Läufen nicht
ausführbar, weil die r-Frames nur `640 − Kamera` Spalten breit sind
und die Naht am rechten r-Rand liegt. Abweichung aufgenommen und
nicht nachgebessert (Briefing-Klausel); die entscheidbare Aussage
kommt aus der like-for-like-Zusatzmessung unten. Kein Issue
geschlossen, Score unverändert 26.

Lane `comi-b`, Stand `63b56388` (Elter von `origin/main 4d2a71db`),
Binary `scummvm/fork/build-x11/scummvm` MD5
`f817f05e02ebf1fd9a2ac5bbd54d2203`, in beiden Läufen dasselbe.
`getenv(` in `scummvm/fork/engines/scumm/gfx.cpp`: 17 (nachgezählt,
unverändert). Kein Code angefasst: einzig dirtye Tracked-Datei ist
das vorbekannte `reports/konform/issue56/run_56_measure.sh`
(MTime 11.12., nicht von mir).

## Messdefinition (vor den Läufen festgelegt, `measure_seam.py`)

- Sprung je Zeile = Summe |RGB(296)−RGB(295)|, Anteil der Zeilen
  mit Sprung >75. Primärwert je Lauf = Median über die r-Frames
  mit Mittel >20.
- Validierung an E4 (`reports/sicht/issues4-46-ohnehd/8bit.png`,
  natives 640er-Bild aus 2×2-Blöcken entpackt): **289/480 =
  0,602083, Mittel 216,8** — exakt E4 (`messung.txt` dort:
  578/960). Die Methode selbst ist also E4-identisch.

## Die Abweichung: r-Frames sind 300 bzw. 296 Spalten breit

`cam.txt` beider Läufe: `ref=640x480 cw=300x480` (Lauf 1) bzw.
`cw=296x480` (Lauf 2). Die r-Datei hat genau diese Breite. Grund im
Code: Der 8-Bit-VirtScreen ist 640×480 Ringpuffer (`hdgeom`-Log:
`vs=640x480`, Raum 1280×480); der Dump kappt auf
`vs->w − sdX` (`scummvm/fork/engines/scumm/gfx.cpp:2625`,
Sequenz-Dump `gfx.cpp:6298`), mit Kommentar `gfx.cpp:2610-2623`
(die rechte, gewrappte Fensterhälfte wird in 8 Bit nicht
verglichen; Banjo-Körper liegt in den linken 296 Spalten). Die
Naht (Raumspalte 640) ist die Ringgrenze — im r-Frame ihr
rechtes Ende, kein Spaltenpaar. E4 hatte das vermerkt („r-Dump
nur 296 Spalten, maßgebend sind die Vollbilder").

| Lauf | Eintritt | camx | r-Größe | r-Mittel (Median) | Anteil @295→296 (Median) |
|---|---|---|---|---|---|
| 1 `lauf1-save16/` | `HD_LOAD_SLOT=16`, FIFO `room 25` | 340 (alle 25) | 300×480 | 104,02 | 0,041667 (min 0,041667, max 0,045833) — misst Raum 635→636, nicht die Naht |
| 2 `lauf2-boot25/` | `--boot-param=25` | 344 (alle 25, = E4) | 296×480 | 103,67 | **nicht messbar** — Spalte 296 existiert nicht (letzte Spalte 295) |

Belege Lauf 1: `run.log` enthält `JEV HARNESS: ROOM 25` (Code
`scummvm/fork/engines/scumm/scumm.cpp:3556-3564`), 25 r- + 25
h-Frames, Selbstende `HD_EXIT_AFTER_SHOTS=25 erreicht`. Geladener
Stand ist — wie bei Ebenen15 — Raum 26 (`step2info curRoom=26`;
die Logzeile `HD_LOAD_SLOT=16 -> 0 (room 87)` steht im
Ladeaufruf-Moment), dann FIFO-Sprung nach Raum 25. Lauf 2: 25+25
Frames, kein FIFO (wie E4). Letzte Spaltenpaare (Raum 638→639):
Lauf 1 Median 0,085, Lauf 2 Median 0,058 — innen an der
Ringgrenze kein Sprung, der Sprung entsteht erst **über** die
Grenze (Fenstersicht), die im r-Ausschnitt fehlt.

Das Briefing-Kriterium „Lauf 1 innerhalb ±0,03 von Lauf 2
(E4: 0,602), Anteil<0,5 = Abweichung" trifft also wörtlich
**nicht** zu — in beiden Läufen gleichermaßen, wegen der
r-Geometrie, nicht wegen des Eintrittswegs. Nachbessern (z. B.
Fensterbild-ohne-HD wie E4) wäre ein anderer Sichtweg; er bleibt
die unten benannte Folgemaßnahme, falls Kolja sie will.

## Zusatzmessung like-for-like (`measure_compare.py`, `vergleich.txt`)

Dieselben Definitionen, aber auf das einzige Vollfenster-Bild,
das beide Läufe liefern (h-Komposit 1280×960, DIV2), plus
raumalignierte Überlappungen gleicher Frame-Indizes:

- **h-Naht** (Paar (2s−1, 2s), s = 640−camx = Fensterspalte der
  Raumspalte 640): Lauf 1 Median **0,459375** (Paar 599→600,
  min 0,433333, max 0,463542); Lauf 2 Median **0,479167**
  (Paar 591→592, min 0,455208, max 0,485417). Differenz der
  Mediane 0,0198 — innerhalb ±0,03. Lauf 2 Frame 0: 0,455208
  gegenüber E4 mit-HD 436/960 = 0,454167; Topspalte beider
  Lauf-2/E4-h-Bilder identisch 599 mit 0,457. Methode an E4
  verankert, Naht in beiden Läufen an Raumspalte 640 (Fenster
  300 statt 296 nur wegen Kamera 340 statt 344).
- **r-Überlappung** Raum 344–639, 25 Indexpaare: Median
  **0,66 %** der Pixel mit Summen-Diff >75 (Mittel-Diff 3,15).
  Die linke Szenenhälfte (Banjo) ist eintrittsunabhängig
  praktisch identisch.
- **h-Überlappung** Raum 344–979: Median 4,34 % >75; Frame 0
  links der Naht 0,99 %, rechts 7,19 %, BBox Raum
  437–706 — das ist die Guybrush-Figur: Lauf 1 Profil/
  verschoben, Lauf 2 frontal (s. `repr-h00000.png` je Lauf).
  Eintrittszustand ändert die Figur, nicht die Nahtstelle.

## Schluss und Grenze

Die Banjo-Szene bricht eintrittsunabhängig an Raumspalte 640:
Boot-Param (E4: ohne HD 0,602 am Fensterbild, mit HD 0,454 am
h-Bild) und Save+FIFO (h-Median 0,459, r-Linksseite bis auf
0,66 % identisch zum Boot-Lauf) zeigen dieselbe Naht. Damit ist
E4-Option c („Normal-/Ladeeintritt zuerst prüfen") für die
Nahtfrage beantwortet, soweit die vorhandenen Vollbilder
reichen. Ehrliche Grenze: Ein reines 8-Bit-**Vollfenster**-Bild
des FIFO-Wegs (E4-Methode „ohne HD + Fensterbild") liegt nicht
vor — es bräuchte einen HD-losen Lauf mit Fensteraufnahme (in
dieser Umgebung kein X11-Screenshot-Tool installiert); die
8-Bit-Aussage für Lauf 1 stützt sich auf E4-ohne-HD (Boot),
r-Identität links und die Ringgrenze in beiden Kameraständen.
Ob das Kolja zum Schließen von #46/#27 reicht, ist die Frage in
`autopilot/decisions/pending/comi-raum25-eintritt.md`. Ohne sein
Ja bleibt alles offen; will er den HD-losen Fensterlauf, ist
das die nächste (Sichtweg-)Aufgabe, nicht eine Bildkorrektur.
Score in diesem Lauf: keine Zahl bewegt (26, 982, 790).

## Regress

Beide Läufe Exit 0 (Befehl ab Lane-Wurzel, Baseline Haupt-Repo
wie bei Ebenen15):
`python3 /opt/data/projects/comi-hd/harness/regress.py /opt/data/projects/comi-hd/harness/baseline.json`
→ „33 Baseline, 38 jetzt, 5 neu (19, 30, 65, 66, 67), keine
Regression" (`lauf1-save16/regress.txt`, `lauf2-boot25/regress.txt`).

## Artefakte / Nachrechnen

- `run_raum25.sh` (save16|boot25, identische Env), `measure_seam.py`,
  `measure_compare.py`, `vergleich.txt`, `messung.txt`.
- Je Lauf: `dumps/` (25 h + 25 r, `cam.txt`, `frames.txt`),
  `run.log`, `hd_state.log`, `summary.txt`, `messung.json.txt`,
  `regress.txt`, `repr-r.png`, `repr-h00000.png`.
  Roh-Dumps uncommittet belassen (wie `ebenen15/run-aus/`).
- Nicht angefasst: `gfx.cpp`-Zeichenwege, Bit 52/Default, `hd/`,
  `config/object_map.json`, Assets, kein neuer `getenv`-Schalter,
  `JEV_CMD_FIFO` unverändert der einzige Kanal. Kein Push/Merge.
