# BEFUND COMI #68 Teil 2: Aufraeumkandidaten im Repo (nur benannt und belegt)

- Branch: `issue68-bestand`
- Basis: `origin/main` = `3d8eb519` (beim Start per `git fetch origin main` und
  `git merge --ff-only origin/main` nachgezogen; vorher `ae240e95`)
- Stand: 2026-12-19
- Regel: Nur lesen und belegen. Kein `git rm`, kein `mv`, kein Loeschen, keine
  Codeaenderung, kein Build, keine Assets geaendert, kein Push, kein Merge auf
  `main`, kein Tag. Issue #68 bleibt OFFEN; Kolja entscheidet ueber Loeschen und
  Umbenennen.

## Score-Zeile (Bezug, unveraendert)

`Score COMI: 12 offene Issues / 982 HD-Objekte / 0 fehlende State-Dateien.`

## Ergebnis in einer Zahl

- **Loeschkandidaten: 10 Pfade, 89 Dateien, 21.004.633 Bytes** (rund 20,03 MiB,
  rund 0,76 % der 2.763.426.685 Bytes im HEAD-Baum).
- Zusaetzlich 5 gepruefte Pfade mit Vorschlag **behalten** (kein Kandidat).
- Gesamter HEAD-Baum: 33.055 Dateien, 2.763.426.685 Bytes.

## Kandidatentabelle

Referenzzaehlung: Dateien in `HEAD`, die den Pfad als Zeichenkette nennen
(`git grep -F -I -l -e <pfad> HEAD`), Treffer innerhalb des Kandidaten selbst
nicht mitgezaehlt. Aufschluesselung: Code / Doku / Manifest / Tests / Berichte
(+ Sonstiges, z.B. ScummVM-Quelle). Absolute Worktree-Pfade und relative
Bezuege zaehlen mit; reine gleichnamige Asset-Basisnamen sind keine
Pfadreferenzen und hier nicht enthalten (siehe Manifest-Hinweis unten).
"Letzte Aenderung" ist das Datum des letzten Commits, der den Pfad beruehrt
(`git log -1 --format=%cs -- <pfad>`), jeweils in HEAD `3d8eb519` geprueft.

| Pfad | Anzahl Dateien | Groesse in Byte | Letzte Aenderung | Referenzzaehlung (gesamt; Code/Doku/Manifest/Tests/Berichte/Sonstiges) | Vorschlag |
| --- | ---: | ---: | --- | --- | --- |
| `archive/aufraeumen68/` | 36 | 1.980.414 | 2026-12-18 | 2 (0/0/0/0/2/0; Eigen-Manifest nicht mitgezaehlt) | loeschen-Kandidat |
| `hd_candidate49r/` | 2 | 1.565 | 2026-12-09 | 6 (0/0/1/0/5/0) | loeschen-Kandidat |
| `hd_candidate63/` | 24 | 5.533.002 | 2026-12-09 | 7 (0/0/1/0/6/0) | loeschen-Kandidat |
| `reports/konform/issue29/run_alt/` | 3 | 574.994 | 2026-12-10 | 3 (0/0/0/0/3/0) | loeschen-Kandidat |
| `reports/konform/issue50/archive_before/` | 4 | 289.818 | 2026-12-05 | 1 (0/0/0/0/1/0) | loeschen-Kandidat |
| `reports/konform/issue53/run_53f_slot99/archive_20261205_221620/` | 1 | 46.497 | 2026-12-05 | 1 (0/0/0/0/1/0) | loeschen-Kandidat |
| `reports/konform/issue53/run_53p_slot60_on/archive_20261206_023848/` | 2 | 1.822 | 2026-12-06 | 1 (0/0/0/0/1/0) | loeschen-Kandidat |
| `reports/konform/issue53/run_53u/archive_20261206_033742/` | 5 | 279.381 | 2026-12-06 | 1 (0/0/0/0/1/0) | loeschen-Kandidat |
| `reports/konform/issue8/run_head_old/` | 4 | 3.703.688 | 2026-12-03 | 2 (0/0/0/0/2/0) | loeschen-Kandidat |
| `reports/sicht/37/alt_20261204/` | 8 | 8.593.452 | 2026-12-09 | 0 (0/0/0/0/0/0) | loeschen-Kandidat |
| `cache/scratch/` | 5 | 20.843 | 2026-12-18 | 79 (1/0/1/9/59/9; u.a. absolute `/opt/data/cache/scratch`-Treffer in Tests) | behalten |
| `dumps/` | 4.400 | 153.225.813 | 2026-06-23 | 550 (28/10/1/12/377/122) | behalten |
| `reports/launcher/snapshot-vorher/` | 1 | 1.024.556 | 2026-12-17 | 1 (0/0/0/0/1/0) | behalten |
| `reports/konform/issue16/neu_before/` | 2 | 418.950 | 2026-12-03 | 3 (0/0/0/0/3/0) | behalten |
| `tools/nutcracker/sputm_old/` | 3 | 9.173 | 2026-07-18 | 0 (0/0/0/0/0/0) | behalten (Fremdtool-Quelle, Paketkopplung nicht geprueft) |

### Summe der Loeschkandidaten (10 Pfade)

- Dateien: `36 + 2 + 24 + 3 + 4 + 1 + 2 + 5 + 4 + 8 = 89`
- Bytes: `1.980.414 + 1.565 + 5.533.002 + 574.994 + 289.818 + 46.497 + 1.822 + 279.381 + 3.703.688 + 8.593.452 = 21.004.633`

### Einzelbegruendung der Kandidaten

- `archive/aufraeumen68/` (36 Dateien): 35 bereits am 18.12. per `git mv`
  verschobene Zwischenstaende aus `.hermes`, `cache/scratch`, `bleed43` und
  `bleed43raum` plus `manifest.md`. Kein Pfadbezug in Code/Doku/Tests/Manifest,
  nur zwei Merge-Berichte nennen den Archivpfad
  (`reports/sicht/merge-1218c-report.md`, `...e-report.md`). Reine
  #68-Ablage; nach Kolja-Entscheid loeschbar.
- `hd_candidate49r/` (2 PNG) und `hd_candidate63/` (24 PNG): die im Manifest
  bereits als Loeschkandidaten gefuehrten alten Kandidaten-/Probeasset-Ordner
  (Issue 49r/63). Pfadreferenzen nur im Manifest und in historischen
  Issue-Berichten/Pruefskripten (`issue49r`, `issue63`, `reports/sicht/49`);
  Asset-Basisnamen stehen zusaetzlich in `config/object_map.json`,
  `docs/asset-manifest.txt`, `docs/TEXTURE_MASK_PIPELINE.md` und
  `scripts/add_object_alpha_v7.py` (kein Pfadbezug). In dieser Rolle keine
  Assets angefasst, daher nur Vorschlag.
- `reports/konform/issue29/run_alt/` (3): Alternativlauf mit
  `HD_NO_SHADOWBLEND=1`, referenziert in `BEFUND_29.md`,
  `issue29/measure29.py`, `issue29/pair29.py`.
- `reports/konform/issue50/archive_before/` (4): Vorher-Archivstaende der
  Buch-Ladung, referenziert in `BEFUND_50.md`.
- `reports/konform/issue53/run_53f_slot99/archive_20261205_221620/` (1),
  `run_53p_slot60_on/archive_20261206_023848/` (2),
  `run_53u/archive_20261206_033742/` (5): alte Lauf-Archive unter `reports/`,
  referenziert in `BEFUND_53f.md`, `BEFUND_53r.md` und `run_53u/messung.txt`.
- `reports/konform/issue8/run_head_old/` (4): alter HEAD-Lauf, referenziert in
  `BEFUND_8.md` und `issue8/mess_schatten.py`.
- `reports/sicht/37/alt_20261204/` (8): alter Sichtpaar-Stand (PNG/PPM/Logs),
  keine Pfadreferenz in HEAD.
- `cache/scratch/` (5 Python-Skripte): bewusst kein Kandidat; Manifest-Regel
  "kein Skript verschieben oder als Kandidat nennen".
- `dumps/` (4.400 Dateien, 153,2 MB): bewusst kein Kandidat; in Doku
  (`docs/AUDIT_SUMMARY.md`, `docs/REPO_STRUCTURE.md`, `docs/STRUCTURE.md`,
  `docs/SCRIPT_INVENTORY.md` u.a.) und `.gitignore` als `/dumps/` gefuehrt.
- `reports/launcher/snapshot-vorher/` (1): bewusst kein Kandidat; im Bericht
  `reports/launcher/build-settings-snapshot-report.md` als Vorher-Baseline
  belegt.
- `reports/konform/issue16/neu_before/` (2): Vorher-Vergleichsbelege zu Issue
  16, in `BEFUND_16.md` und den Issue-16-Messskripten gebraucht.
- `tools/nutcracker/sputm_old/` (3): alte Kopie neben `tools/nutcracker/sputm/`,
  aber Fremdtool-Quelle; nicht als Loeschkandidat vorgeschlagen, weil eine
  Paket-/Build-Kopplung in dieser Rolle nicht geprueft wurde.

## Pruefung der drei geforderten Quellen

### 1. `.reported`-Altstaende (nur gelesen, ausserhalb Git)

- `.reported` liegt nur im Haupt-Repo `/opt/data/local/comi-hd-repo` als
  untracked Audit-Protokoll (nicht in HEAD, nicht committet; beim Lesen 198
  Zeilen, rund 140 KB). Es wurde nur gelesen, nicht geaendert.
- Pfad-Token aus `.reported` gegen HEAD abgeglichen: 55 Token sind in HEAD
  nicht mehr vorhanden (bereits bereinigt, verkuerzte Verzeichnis-Token oder
  andere Repo-/Branch-Linie, u.a. `reports/r123/README.txt`,
  `reports/r149/README.txt`, `reports/sicht/47-sicht-20261218.html`,
  `reports/sicht/59/zug_state.log`, `reports/sicht/60-x/`,
  `reports/sicht/merge-1219b-report.md`). Daraus entsteht kein neuer Kandidat.
- Noch vorhandene Altstaende, die `.reported` nennt:
  `archive/aufraeumen68/` (als verschobene #68-Ablage, Zeile zum
  `aufraeumen68`-Merge) und `reports/launcher/snapshot-vorher/` (als bewusste
  Vorher-Kopie im Snapshot-Bericht). Beide sind oben geprueft;
  `snapshot-vorher` bleibt.
- Die juengsten `.reported`-Zeilen bestaetigen den Score-Stand
  12/982/0 und den frueheren #68-Merge `667601f9`.

### 2. `archive/` und `reports/`-Archivstaende

- `archive/` enthaelt in HEAD ausschliesslich `archive/aufraeumen68/` mit 36
  Dateien / 1.980.414 Bytes (35 verschobene Zwischenstaende + Manifest). Im
  Manifest sind die 35 Dateien einzeln mit altem/neuem Pfad, Groesse und
  sha256 belegt; `git diff --name-status 30e53015..HEAD` zeigt fuer den
  #68-Bereich 35 `R100`, keine Loeschung (`D` = 0).
- Unter `reports/` gepruefte Archiv-/Altstaende mit eigenem Verzeichnisnamen:
  `issue29/run_alt`, `issue50/archive_before`, die drei
  `issue53/**/archive_*`-Ordner, `issue8/run_head_old`,
  `sicht/37/alt_20261204`; alle in der Tabelle erfasst.
- Vorher-/Vergleichslaeufe wie `issue48/.../before_hotspot`,
  `issue56c/proof/before`, `issue58/before`, `issue61/run26_before`,
  `issue65b/vorher_8bit`, `issue67/run_before`, `issue8/run28_r5_before`,
  `issue8/run40_r5_before` sind Vergleichsbelege ihrer Befunde und keine
  Archivstaende; nicht als Kandidat vorgeschlagen. Ebenso `reports/sicht/*`
  (finale Sichtbelege) und `reports/konform/BEFUND_*` unangetastet.

### 3. Manifest-Zaehlungen

- Behauptete Zaehlung im Manifest `archive/aufraeumen68/manifest.md`:
  vorher 32.663 Dateien auf Basis `30e53015`, nachher 32.664 inkl. Manifest,
  35 verschobene Dateien, 26 Loeschkandidaten, `dumps/` 4.400 Dateien /
  153.225.813 Bytes.
- Nachgezaehlt: `git ls-tree -r --name-only 30e53015` = **32.663**,
  `b6d876c1` = **32.664**, `0578b579` = **32.664**, HEAD `3d8eb519` =
  **33.055** Dateien. `git diff --name-status 30e53015..HEAD` = 392 `A`,
  40 `M`, 35 `R100`, 0 `D`; die 392 Zugaenge verteilen sich auf den
  Manifest-Commit und spaetere Merges. Die Manifest-Zahlen 32.663/32.664 sind
  also fuer ihre historische Basis korrekt, fuer HEAD aber veraltet (Differenz
  391 Dateien nach `b6d876c1`).
- Die Kandidatenzahlen des Manifests stimmen weiter mit dem Baum: `archive/aufraeumen68`
  36 Dateien inkl. Manifest (= 35 verschobene + 1), `hd_candidate49r` 2 Dateien,
  `hd_candidate63` 24 Dateien (= zusammen 26 Loeschkandidaten), `cache/scratch`
  5 Skripte, `dumps/` 4.400 Dateien / 153.225.813 Bytes.
- Alle Groessen/Dateizahlen der Tabelle wurden nicht aus dem Manifest
  uebernommen, sondern frisch aus `git ls-tree -r -l HEAD` summiert.

## Hinweise zu Referenzen und Nicht-Anfassen

- Manifest `archive/aufraeumen68/manifest.md` enthaelt zusaetzlich die
  Basisnamen der 26 Kandidaten-Assets und verweist auf historische Treffer in
  `config/object_map.json`, `docs/asset-manifest.txt`,
  `docs/TEXTURE_MASK_PIPELINE.md` und `scripts/add_object_alpha_v7.py`; das
  sind laut Manifest Asset-Namen, keine Pfadbezuege auf die Kandidatenordner.
- `hd/`, `release/`, `scummvm/`, `tests/`, `decisions/` und fremde
  Arbeitsbaum-Aenderungen wurden nicht angefasst. Uncommittete fremde Staende
  im Lane-Worktree (`scripts/setup_build_env.sh`, `opencode.json`, `run/`)
  blieben unberuehrt und sind nicht Teil dieses Commits.
- Dieser Lauf aendert nur diese Berichtsdatei. Kein Build, kein Emulatorlauf,
  keine Sichtaufnahme noetig (keine sichtbare Aenderung). Issue #68 bleibt
  OPEN; Loeschung/Umbenennung sind Koljas Entscheidung.
