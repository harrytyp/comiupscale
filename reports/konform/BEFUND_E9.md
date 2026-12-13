# BEFUND E9 – Banjo-Szene (Raum 25): kein Slot liefert Raum 25; #65-Nachzählung über 10-%-Schwelle

Lane `/opt/data/worktrees/comi-b`, Branch `e9-schliessen` von `origin/main`
(`8a455f2c`), Lane-Binary `scummvm/fork/build-x11/scummvm` (12:02, enthält E8;
`git diff origin/main -- scummvm/` leer, kein Neubau). Kein Push, kein Merge,
kein Code an `gfx.cpp`/`actor.cpp`/`script*.cpp`. Fremd-dirty
(`issue56/run_56_measure.sh` u. a.) nicht committet.

**Urteil in einem Satz:** Die vorgeschriebene Slot-Suche (`HD_LOAD_SLOT`, Slots
0..19) liefert **keinen** Raum-25-Slot (gültig: Räume 19/87/6/9/9/88, alle
`inv=0`; Slots 6..19 ungültig), daher entsteht kein gültiges Normalspiel-Paar
und #46/#27 bleiben offen; die #65-Nachzählung weicht bei der Menüfläche um
+12,9 % ab (> 10 %), daher bleibt auch #65 offen. **Kein Issue wurde
geschlossen oder kommentiert** (`gh issue view` vorher: #46/#27/#65 alle OPEN).

## 1. Slot-Suche (Punkt 1): kein `room=25`

Treiber `reports/konform/issueE9/run_slot_suche.py` (erster Commit `918b71c7`):
je Slot `HD_LOAD_SLOT=<n> HD_DUMP_SEQ=1 HD_CAPTURE_ROOM=25 HD_TRACE_ARM=1
HD_EXIT_AFTER=120` (Laden bei Frame ≥15, `scumm.cpp:3374-3378`), gelesen wird
die letzte `capture room=.. inv=..`-Zeile **nach** dem Load
(`gfx.cpp:6029`). Tabelle auch in `reports/konform/issueE9/slot_tabelle.txt`,
Logs unter `reports/konform/issueE9/slots/slotNN/run.log`:

| Slot | room (letzte capture nach Load) | inv | Dumps h/r |
|---:|---:|---:|---:|
| 0 | 19 | 0 | 0/0 |
| 1 | 87 | 0 | 0/0 |
| 2 | 6 | 0 | 0/0 |
| 3 | 9 | 0 | 0/0 |
| 4 | 9 | 0 | 0/0 |
| 5 | 88 | 0 | 0/0 |
| 6–19 | – (kein Capture nach Load) | – | 0/0 |

- Slots 6..19: je `Invalid savegame 'comi.sNN'!` direkt nach dem Load
  (z. B. `slots/slot06/run.log:50-51`), danach kein Capture und kein
  BG-Load; Lauf per Timeout beendet (6–12: 70 s, 13–19: 30 s – im
  Titelraum hängen geblieben). Ursache belegt, nicht geraten: die Dateien
  beginnen mit Header `SG09` (Name `Ob< n >`), gefordert ist `SCVM`
  (`saveload.cpp:249`, Warnung `:641`). Kein Score-/Raumwert ableitbar.
- Dumps sind überall 0, weil `HD_CAPTURE_ROOM=25` nie scharf wurde
  (kein gültiger Raum 25) – `HD_EXIT_AFTER` endet dann ohne Aufnahme
  (rc=1, „keine einzige Aufnahme geschrieben").
- **Diskrepanz zu 46d (offen benannt):** 46d lud Slot 0 per FIFO (nach
  Titel-Ablauf) mit dem damaligen Haupt-Binary und erreichte Raum 25
  (`BEFUND_46d.md` Abschn. 2–3, `run_captureinv/run.log:139`: `room 25`).
  Die E9-Suche lädt per `HD_LOAD_SLOT` bei Frame 15 mit dem Lane-Binary
  und erreicht Raum 19. Die Save-Datei selbst ist seit 03.12. unverändert
  (mtime aller `comi.s00..s19`). Ladezeitpunkt/Programmstand ist als
  Hypothese naheliegend, in diesem Lauf nicht weiter verfolgt
  (vorgeschriebener Weg ist `HD_LOAD_SLOT`; bei 25 min ohne gültiges Paar
  war laut Auftrag der Befund zu schreiben).

## 2. Paar und Urteil #46/#27 (Punkte 2–3): kein Paar, beide offen

Ohne Raum-25-Slot gibt es keinen „besten Slot", kein `cam.txt`-Paar und
keine Korrelation/Nahtzahl aus dem Normalspiel-Eintritt – ein Paar-Ordner
`reports/sicht/e9-25-<slot>/` wurde daher **nicht** erzeugt. Die Lage ist
damit wie in 46d, nur einen Schritt früher: 46d-Paar (`h00007/r00007`,
Korrelation 0,002, Inventarbrett gegen Raumfläche) bleibt unbrauchbar, und
das Boot-Param-Paar aus `issues4-46-ohnehd` (Naht x=592, 578 ohne / 436 mit
von 960 Zeilen) beantwortet die Normalspiel-Frage weiterhin nicht.

**#46 und #27 bleiben offen.** Sie werden weder als belegt noch als
widerlegt geschlossen.

## 3. Inventar-Gate (Punkt 4): warum der 46d-Ladestand `inv=1` zeigt

Für den 46d-Fall (Slot-0-Ladung Raum 25 mit offenem Inventar) ist der
Mechanismus im Code:

- `_hdInventoryOpen` wird je Komposition zurückgesetzt
  (`gfx.cpp:2168`) und beim Zeichnen des verzögerten HD-Inventarbretts
  gesetzt (`gfx.cpp:5302`, Gate `:5252`
  `hdInvBoardDeferred && hdInvBoardInBlast`).
- Arm wird das Brett über den Blast-Eintrag Objekt 114
  (`gfx.cpp:3921-3943`, `hdInvBoardDeferred = true`) bzw. die
  Pixel-Erkennung mit `_userPut != 0` (`gfx.cpp:3526-3529`).
  `_userPut` kommt aus dem geladenen Spielstand (`saveload.cpp:1484`).
- Die Aufnahme verweigert dann Bilder (`gfx.cpp:6034`:
  `(hdCapInv || !_hdInventoryOpen) && armed`); `HD_CAPTURE_INV=1`
  umgeht nur das Gate und fotografiert das Brett (46d).

Bestehende Schalter, ehrlich geprüft:

- `HD_HIDE_UI=1` setzt `_userPut=0` nur in der Sprung-Phase
  (`scumm.cpp:3399-3400`), nicht nach `HD_LOAD_SLOT` (`:3376-3378`); und
  der Blast-Pfad (`gfx.cpp:3921`) prüft `_userPut` gar nicht – das
  `HD_HIDE_UI`-Ergebnis aus 46d (`inv=1`, `_userPut=0` schaltet das
  Brett nicht ab) ist damit code-seitig erklärbar.
- FIFO `inv close` ist der vorhandene Harness-Weg
  (`runInventoryScript(0)`, `scumm.cpp:3580-3590` →
  `script.cpp:955-963`); in 46d blieb die Aufnahme-Trace trotzdem
  `inv=1`. Ein weiterer bestehender Schalter zum Schließen nach dem
  Laden existiert im Code nicht. Kein neuer `getenv`-Schalter und keine
  Codeänderung in diesem Lauf (laut Auftrag).

## 4. #65-Nachzählung (Punkt 5): Menüfläche +12,9 % → nicht schließen

Ein Lauf: `HD_GUI_OVER_HD=1 python3 reports/sicht/65/run_rapid65.py hd`.
Der Treiber hatte `ROOT` fest auf Lane comi-c verdrahtet (Binary, INI,
Zielbild); für E9 auf die eigene Lane umgestellt
(`Path(__file__).parents[3]`, eine Zeile, Harness-Anpassung), `game`-
Symlink wie in comi-c gesetzt. Save `comi.s03` ist in allen drei Quellen
md5-identisch. Marker (`run_rapid_hd`, Kopie in
`reports/konform/issueE9/nachzaehlung65_markers.txt`): MENU 2/597186,
HELD 2/596882, MOVE0 Prompt 20008 / Panel 365264, PROMPT_FOUND.

Eigene Zählung auf dem Laufbild (`reports/konform/issueE9/nachzaehlung65_hd.png`,
2560×1920, Definitionen wie `measure_sicht65.py`), Vergleich `BEFUND_65g.md`:

| Symptom | 65g | E9 | Abweichung |
|---|---:|---:|---:|
| Prompt (255,210,82) | 20008 px | 20008 px | 0,0 % |
| Menüfläche (255,238,123) | 323460 px | **365264 px** | **+12,9 %** |
| Near-White rechts (≥240, x1900–2559/y700–1149) | 0 px | 0 px | – |
| Sättiges Grün unten-mitte (x853–1707/y1440–1919) | 0 px | 0 px | – |

Zur Einordnung: Prompt-Bbox (x696–1764, y530–1076), Menü-Bbox
(x84–1279, y728–1503) und Innenfläche (1 Farbe (156,113,41)) sind
identisch; Blau 38421 statt 38112 (+0,8 %). Der Menü-Mehrbetrag liegt
im unteren Menüband (y1204–1503) – Bilddiff gegen das 65g-`hd.png`:
290755 px >30 über das ganze Bild (animierte Szene), d. h. die
Überdeckung dieses Bands ist laufabhängig. Das erklärt die Richtung,
hebt die Regel aber nicht auf:

**#65 bleibt offen** – Punkt 5 schreibt bei Abweichung > 10 % vor,
nicht zu schließen. (Der Zeitbudget-Fallback „#65 trotzdem
abschließen" setzt voraus, dass diese Nachzählung besteht; sie besteht
für die Menüfläche nicht.) Kein zweiter Lauf gefahren (Auftrag: ein
Lauf), also kein cherry-picking.

## 5. Score-Zeile (wörtlich)

Vorher wie nachher (kein Issue geschlossen):

```
COMI: 26 offene Issues, 982 HD-Objekte, 790 fehlende State-Dateien
```

(`python3 /opt/data/scripts/score_projects.py`, 12:37 UTC, keine
Änderung an `hd/`, `config/object_map.json`, `state.json`, `assets/`.)

## 6. Dateien

```
Slot-Harness       reports/konform/issueE9/run_slot_suche.py
Slot-Tabelle       reports/konform/issueE9/slot_tabelle.txt
Slot-Logs          reports/konform/issueE9/slots/slotNN/run.log (Lane-lokal, nicht committet)
#65-Laufbild       reports/konform/issueE9/nachzaehlung65_hd.png (+ markers.txt daneben)
#65-Treiber        reports/sicht/65/run_rapid65.py (ROOT lane-lokal, 1 Zeile)
Befund             reports/konform/BEFUND_E9.md
```
