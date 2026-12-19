# GATE R72B Merge – Beleg-Branch nach main, Issue #63 bleibt OFFEN

Datum: 2026-12-19
Lane: `/opt/data/worktrees/comi-build`
Branch: `build/63-gate-r72b` (Beleg-Commit `efd383e6`)
Issue: #63 – **OFFEN**

## 1. Abgleich mit `origin/main`

- `git fetch origin`; `origin/main` stand auf
  `140462ad81c3a13429a93461edccb529d1fdc384` (Merge-Commit
  `Merge branch 'build/63-gate-r72b': Issue #63 Raum-Label 72 + Gate-Beleg
  (Nur-Beleg, kein Fix, #63 offen)`), Eltern `3e203648` und `efd383e6`.
- `git merge-base --is-ancestor build/63-gate-r72b origin/main` lieferte rc 0:
  der Beleg-Branch war bereits per `git merge --no-ff` (Merge-Commit `140462ad`)
  in main enthalten. Kein Konflikt, kein `git merge --abort`, kein erneuter
  Merge der Beleginhalte noetig.
- Dieser Bericht wurde als weiterer Commit auf `build/63-gate-r72b` gelegt und
  anschliessend per `git merge --no-ff` nach main gemergt und gepusht.

## 2. Geprüfte Pfade auf main (`3e203648..140462ad`)

`git diff --stat 3e203648..140462ad` zeigt ausschliesslich:

```
 reports/konform/issue63/GATE_R72B.md               | 83 +++++++++++++
 reports/sicht/63-kandidat/meta.json                |  7 +-
 reports/sicht/63-kandidat/vision_gate/anfrage.json | 12 +++
 .../sicht/63-kandidat/vision_gate/ergebnis.json    | 73 +++++++++++++++
 reports/sicht/63-kandidat/vision_gate/montage.png  | Bin 0 -> 690745 bytes
```

`reports/konform/issue63/GATE_R72B_MERGE.md` kommt mit dem Merge dieses
Berichts hinzu. Sonst keine weiteren Pfade.

## 3. Inhaltliche Pruefung auf main

- `reports/sicht/63-kandidat/meta.json`:
  `"room": 72`, `"ausloeser_room": 30`, `"szenen_room": 72`, Stand
  `2026-12-19`, Fenster `[320, 400, 640, 480]`.
- `reports/sicht/63-kandidat/vision_gate/ergebnis.json`:
  `status: bestanden`, `ja_nein: ja`, `ja_nein_gegenprobe: ja`,
  `status_text: beide Modelle einig: ja`, `raum: 72`, Gate-ID/Lauf
  `63-20261219-232132`, Fenster `[320, 400, 640, 480]`.
- `reports/sicht/63-kandidat/vision_gate/anfrage.json` und `montage.png`
  vorhanden; angepasste Frage ohne Weissflaeche >500 zusammenhaengende Pixel,
  Exit 0 bestanden (ja/ja).
- Paar `reports/sicht/63-kandidat`: h00051/r00051, Lauf 2026-12-19,
  `ausrichtung.txt` sicher, Korrelation 0.851; Weissblock im Fenster HD 1 px /
  8-Bit 0 px (Produktionspack 7105 px).
- Kein neuer Sichtlauf, kein neuer Gate-Aufruf, kein Rebuild/Regress
  erforderlich (nur Belege).

## 4. Unveraenderte Schutzpfade

- `git diff origin/main...build/63-gate-r72b -- hd/ hd_candidate63/ scummvm/`
  ist leer (rc 0); auch `harness/`, `tests/`, `release/`, `decisions/`,
  `todo/`, `archive/` sind unberuehrt.
- `git diff --check` rc 0.
- `hd/` und `hd_candidate63/` bleiben unveraendert; keine Assets geaendert.
- Kein Tag, kein Release, kein neuer Schalter, nichts geloescht.
- Abgelehnte Branches `build/63-gate` und `build/63-gate-r72` nicht gemergt.

## 5. Status und Einschraenkung

- **Issue #63 bleibt OFFEN**, kein Kommentar, kein Schliessen.
- Die Entscheidung a/b/c (`autopilot/decisions/pending/comi-63-asset.md`:
  Kandidatenpack uebernehmen / echte HD-Neuzeichnung / als Asset-Mangel
  schliessen) bleibt bei Kolja.
- Einschraenkung: Die erste umfassendere Frage (inkl. "Kleidung und Gesicht
  normal gefaerbt") wurde mit `nein` beantwortet; die Figur wirkt weiter
  dunkel/fleckig. Der Gate-Exit 0 ja/ja belegt nur das Fehlen der
  grossflaechigen deckend weissen Flaeche (>500 px), keine normale
  HD-Darstellung.
