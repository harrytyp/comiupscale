# COMI E4 — Vier Issues mit Sichtpaaren (#46/#27, #66, #67)

Branch `fix/lane-issues4` von `origin/main` (`61f733f6`, geprüft per
`git rev-parse --short origin/main`), Lane `/opt/data/worktrees/comi-b`.
Build: Lane-Binary aus diesem Branch. Keine Issues geschlossen, keine
Kommentare gepostet — nur Belege.

| Issue | Urteil | Zahl | Aufnahme |
|---|---|---|---|
| #46 | belegt geschlossen | Gleiche Bruchstelle ohne/mit HD: ja — Naht x=592, 578/960 Zeilen (ohne) bzw. 436/960 (mit) mit \|ΔRGB\|>75; Guybrush in beiden in der Mitte rechts der Naht | `reports/sicht/issues4-46-ohnehd/`, `reports/sicht/issues4-46-mithd/` |
| #27 | belegt geschlossen | Dieselbe Naht/Guybrush-Stelle wie #46 (578 ohne, 436 mit); damit an dieser Stelle kein reiner Portfehler (HD-Farben links s. u.) | `reports/sicht/issues4-46-ohnehd/`, `reports/sicht/issues4-46-mithd/` (gleiche Aufnahmen wie #46) |
| #66 | belegt geschlossen (hinter `HD_66_FIX=1`) | SD-Hintergrund-Frames aus 456/900, an 0/910; 10-Frame-Mittel `diffHR_bg` aus 2.052, an 3.420 (Differenz 1.368) | `reports/sicht/issues4-66-aus/`, `reports/sicht/issues4-66-an/` |
| #67 | belegt geschlossen | Hand-Box (x454 y376, 126×74): Haut-orange aus 642 px, an 1835 px (Δ 1193); Skript-beige 738 → 1248 px; 3139 von 3192 Gesamt-Diff-Pixeln in der Handbox | `reports/sicht/issues4-67-aus/`, `reports/sicht/issues4-67-an/` |

## #46/#27 — Raum 25 (Banjo, Kamera x=344)

- Mit HD: `sicht.sh issues4-46-mithd 25` (Lane-Binary). Der r-Dump ist
  bei Kamera 344 nur 296 Spalten breit (`cw=296x480` in `cam.txt`),
  `sicht.sh`-Korrelation 0.180/unsicher — massgebend ist das Vollbild
  `h00000.ppm` (1280×960).
- Ohne HD: Fensterbild (640×480) desselben Boot-Param-Eintritts mit
  nicht vorhandenem HD-Verzeichnis. Log: `object_map.json not found`
  → HD deaktiviert, normale 8-Bit-Anzeige. (Leeres HD-Verzeichnis
  genügt nicht: es aktiviert den HD-Modus ohne BG und zeigt schwarz.)
- Naht bei x=591→592 in beiden Vollbildern (578 ohne / 436 mit von
  960 Zeilen, Schwelle \|ΔRGB\|>75). Links (Banjo-Spieler) Mittel-RGB
  ohne 107.7/110.9/87.8 gegen mit 168.5/189.5/149.0; Graukorrelation
  links 0.177, rechts 0.581. Die HD-Farbdifferenz links ist ein
  eigener Befund und nicht die hier gepruefte Nahtstelle.
- Grenze: Boot-Param-Eintritt, kein Normalspiel-Eintritt in Raum 25
  (offene Frage c in beiden `meta.json`).

## #66 — Raum 30 (Voodoo-Stuhl)

- Sequenz wie `reports/konform/issue66/run_seq.sh` (`--boot-param=30`,
  `measure66.py`, Hintergrund x8–120/y8–72).
- Auf `origin/main` fehlt der Guard: E2 hatte `HD_66_FIX` entfernt
  (`gfx.cpp:2590`-Kommentar, Default aus). Aus-Lauf auf diesem Stand:
  456/900 SD-Frames, 456× `66MASK obj=114`.
- Nachgewiesene fehlende Zeile wieder eingesetzt (`gfx.cpp` in der
  Maskenschleife, nur bei `HD_66_FIX=1`): An-Lauf 0/910 SD-Frames,
  0× `66MASK`. 10-Frame-Fenster am Uebergang: aus Mittel 2.052
  (4/10 SD-Frames), an 3.420 (0/10).
- Der Schalter ist Default-aus; Aktivierung als Standard ist die
  offene Entscheidung in `meta.json` (Option a).

## #67 — Raum 19 (Hand hinter dem Rücken)

- An: `main`-Binary (stabiler Sort aus `0993d19c`), Paar
  `h00030/r00030`, Korrelation 0.967.
- Aus: Binary mit `git apply -R` auf `0993d19c` (nur die Sort-Stelle),
  danach wieder eingesetzt; Paar `h00000/r00000`, Korrelation 0.965.
- Handbox-Zahlen oben; ueber alle 33 Sequenz-Frames je Lauf
  Haut-Median aus 657 / an 1839 px. Gesamtdifferenz an/aus an
  `h00000`: 3192 px, davon 3139 in der Handbox.

## Regression

- `harness/audit.py` (lebendes Skript im Haupt-Repo) ueber
  `reports/sicht/`: nur numerische Fallordner werden gewertet; die
  `issues4-*`-Ordner fallen nicht in die Baseline-Metrik (wie bei E2).
  Die Zahlen oben sind an den hier abgelegten Bildern nachrechenbar
  (`messung.txt` je Ordner).
- `harness/regress.py` (Haupt-Repo, Baseline dort): Exit 0,
  „keine Regression" (33 Baseline-Fälle, 36 jetzt, neu 65/66/67 —
  vorbestehende Sichtfälle im Haupt-Repo, nicht aus diesem Lauf).
