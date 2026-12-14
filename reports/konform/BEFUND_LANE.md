# BEFUND_LANE: Lane startklar gemacht (Fremdrest gesichert, Rohdumps aus dem Sichtbaum)

Branch `fix/lane-saeubern` von `origin/main` (`36bc7019`, beim Start per `git fetch origin main`
nachgezogen, unveraendert). Ein Commit als harrytyp, kein Push, kein Merge.
`docs/RENDER-RULES.md` beachtet: `gfx.cpp`/Zeichenweg unberuehrt, kein neuer `getenv`-Schalter,
nichts geloescht (einzige Bewegung: Fremdrest unten).

## Vorher/Nachher (die drei Zahlen plus Sicht-Lauf)

| Zahl | Vorher (Start dieser Lane) | Nachher (Arbeitsbaum vor dem Commit) |
|---|---|---|
| `git status --porcelain \| wc -l` | **4212** (4211 untracked + 1 `M scumm.cpp`; davon 3519 `*.ppm`, 4113 unter `reports/`) | **194 vor dem Commit, 191 nach dem Commit** (vor dem Commit davon 1 `M .gitignore`, diese Datei und die Sicherung untracked, der Rest fremde Altlast, die liegen bleibt) |
| `git status --porcelain -uno \| wc -l` | **1** (nur `M scummvm/fork/engines/scumm/scumm.cpp`, Fremdrest des 12:45-Laufs) | **1** (nur eigene `M .gitignore`); nach dem Commit **0**, weil auch der Fremdrest gesichert ist |
| `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` | **21** | **21** |

Hinweis zur Zwischenmessung: Die woertliche Dreierliste (`*.ppm`, `reports/**/dumps/`,
`_measure_archive/`) allein ergab **619** Zeilen, nicht hoechstens 300. Deshalb zusaetzlich
weitere reine Messordner-Muster in `.gitignore` (s. u.); keine Datei wurde bewegt oder geloescht,
alle Belegpfade alter Berichte bleiben gueltig (`reports/` im Lane-Worktree weiterhin ~59 GB).

## 1. Fremdrest gesichert (nicht verworfen, nicht committet)

- Die uncommittete Aenderung aus dem abgebrochenen 12:45-Lauf in
  `scummvm/fork/engines/scumm/scumm.cpp` wurde nach
  `.lane-b-untracked-20261214/scumm.cpp` **verschoben** (Muster von
  `.lane-b-untracked-20261213-1020/` im Haupt-Repo); der Originalpfad wurde auf `HEAD` (`36bc7019`)
  zurueckgesetzt.
- Diff der Sicherung gegen `36bc7019` (`origin/main`): **39 insertions(+), 5 deletions(-)**
  (44 geaenderte Zeilen); Unified-Diff **67 Zeilen**, Plain-Diff **48 Zeilen**
  (`diff -u <(git show 36bc7019:scummvm/fork/engines/scumm/scumm.cpp) .lane-b-untracked-20261214/scumm.cpp`, Nachpruefung 2026-12-14).
- SHA256 Sicherung `a9f87b76f857914b6194bcff98d780bfdc8fcb1235a85bb600cee9d2330e92dd`,
  Original (`HEAD`) `3617e3e9512b7bb7893b6f9705ae73bd484b4273f56986a1d1c6e69642518a5a`.
- Belege zum toten Lauf laut Auftrag (nicht neu untersucht, Ursache **nicht bewiesen**):
  `data/agent-runs/pruef_comi-b_20261214-124556.txt` („kein Commit seit dem Start des Laufs“),
  `.agent-runs/run_20261214-124556.log` (SIGKILL, rc=137; kein lesbares OOM-Log, daher keine
  Behauptung ueber die Ursache).

## 2. Rohdumps aus dem Index-Sichtbaum (nur ignoriert, nichts geloescht)

Neu in `.gitignore` (15 Zeilen, sonst keine Aenderung an getrackten Dateien):

```
*.ppm
reports/**/dumps/
_measure_archive/
reports/**/dumps*/
reports/**/seq/
reports/**/run*
reports/**/probe*
reports/**/shot*
reports/**/before*/
reports/**/after*/
reports/**/experiments/
reports/**/preview*
```

Wirkung gemessen: 4212 → (nur Dreierliste) 619 → (mit Messordner-Mustern) **193** Zeilen
(194 einschliesslich dieser Datei vor dem Commit, **191 nach dem Commit**),
also hoechstens 300. Getrackte Dateien (u. a. 271 getrackte `*.ppm` und `BEFUND_*.md`) bleiben
unberuehrt; `reports/konform/BEFUND_LANE.md` wird nicht ignoriert (`git check-ignore` ohne Treffer).
`git status --porcelain -uno` nach dem Commit: **0**.

## 3. Gegenprobe Sicht-Lauf (ein Lauf, 20 s)

- Aufruf: `autopilot/sicht.sh lane-saeubern-40 40 20` (Raum 40, Spielzeit 20 s; das Skript
  schreibt hartcodiert nach `/opt/data/local/comi-hd-repo/reports/sicht/lane-saeubern-40/`).
  Nachpruefung 2026-12-14T13:46:10Z bis 13:46:32Z.
- Ergebnis: **Exit 0**, Dauer **22 s** (intern „abbruch nach 14 s“, `rc=0`), `h=35 r=35`,
  Paar `h00000.ppm/r00000.ppm`, Korrelation **0,978 → sicher**, mittlere Differenz 8,01.
- `MemAvailable` vorher **2803700 kB**, danach **1956632 kB**.
- Belege: `/opt/data/local/comi-hd-repo/reports/sicht/lane-saeubern-40/messung.txt`,
  `.../ausrichtung.txt`, `.../hd.png`, `.../8bit.png`, `.../diff.png`.
- Kein Volldurchlauf, keine drei Det-Laeufe.

## 4. Uebrige Gegenproben

- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` = **21** (vorher und nachher gleich;
  kein neuer `getenv`-Schalter).
- Angefasste `.py`-Dateien: **keine** (`git diff --name-only origin/main...HEAD` im Commit und
  `git diff --name-only` im Arbeitsbaum zeigen keine `.py`-Datei; der einzige `.py`-Treffer in
  `git status` ist eine fremde Altlast), daher ist `python3 -m py_compile` gegenstandslos
  (Exit-0-Kriterium leer erfuellt, Nachpruefung 2026-12-14 bestaetigt).
- Nicht angefasst: `gfx.cpp`, Zeichenweg, `hd/`, `config/object_map.json`, PNGs/Assets,
  Entscheidungen unter `autopilot/decisions/pending/` (unveraendert liegen gelassen).

Naechster Schritt in einem Satz: Der Determinismus-Lauf (`_measure_archive/huhn41_det/run_melder41_det.sh`) entblockt danach #47.
