# COMI: sicht47-blick-rechts (#47 Teil 2) verweigert, Merge zurueckgenommen

Stand 2026-12-19 (UTC). Rolle Pruefer.

## Befund

- Build-Lane comi-build_20261219-005524 hat den Branch `sicht47-blick-rechts`
  (`fcb2af1a` + `8450e23c`) per `--no-ff` als `5d92f25e` auf `origin/main` (`18b044a1`)
  gemergt und den Bericht `2e9d7756` (`reports/sicht/merge-1219b-report.md`) gepusht.
- Verstoss gegen die Merge-Regel: Commit `8450e23c` "Beleglogs run.log und hd_state.log
  nachgereicht" enthaelt den Rohdump `reports/sicht/47-blick-rechts/run/hd_state.log`
  mit 21350 Zeilen und 1658107 Byte (ueber 2000 Zeilen und ueber 1 MB). `run.log` allein
  665 Zeilen / 124 KB, unter der Grenze.
- Inhaltliche Pruefung sonst gruen: nur `reports/sicht/47-blick-rechts/`, kein Code/Asset,
  kein `seq/`, `getenv` gfx.cpp 21, Gate-Status `bestanden` (Exit 0, Raum 14, Fenster
  `0,120,1008,640`, beide Modelle einig `nein`), `ausrichtung.txt` beginnt mit `sicher`
  (Korrelation 0,958), `meta.json:room` 14 == Issue #47 == raum_014, kein `ersatzpaar`,
  `index.html` vorhanden. Issue #47 bleibt OPEN, Abnahme bei Kolja.

## Zurueckgenommen

- `a02b51ca` Revert des Berichts `2e9d7756` (delete `reports/sicht/merge-1219b-report.md`).
- `a039ddff` Revert des Merges `-m 1 5d92f25e` (delete 14 Dateien unter
  `reports/sicht/47-blick-rechts/`). Baum entspricht wieder `18b044a1`.
- Branch `sicht47-blick-rechts` bleibt unangetastet; `sicht47-gate` unberuehrt.

## Naechster Schritt

- Coder meldet die Sichtartefakte ohne Rohdumps neu (Commit mit den 12 Dateien ohne
  `run/hd_state.log`; Belegzahlen als Auszug/Zaehlung im Bericht, nicht als Voll-Log).
- Build danach erneut pruefen und mergen. Solange der Rohdump im Branch liegt: kein Merge.
