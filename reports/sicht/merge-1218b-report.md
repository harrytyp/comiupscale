# Prueflauf Sicht-Branches 18.12. (2026-12-18), Runde 1218b

Geprueft gegen `origin/main` `68d4b71a` im Lane-Worktree `build/sichtbranches-1218b`.
`git branch -r` gefiltert auf `sicht*` und `build/sichtbranches*` ist leer: es gibt
keine Remote-Branches dieser Namensmuster, alle vier Sicht-Branches liegen nur lokal
vor. `git status --short` im Arbeitsbaum: ` M scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat`,
`?? opencode.json`, `?? run/` (unberuehrt gelassen, nicht Teil der Commits).

## Branches (Stand gegen `origin/main`)

| Branch | Commit | Datum | Issue | Raum | Dateizahl | Gate-Status (`vision_gate/ergebnis.json`) | gemergt | Merge-Commit |
|---|---|---|---|---|---:|---|---|---|---|
| `sicht29-gate` | `d9db7c3c` | 2026-12-18 16:03:51 | #29 | 44 | 11 | bestanden, zeit `20261218-160200`, beide Modelle einig "ja" | nein | - |
| `sicht35-gate` | `3893e1e2` | 2026-12-18 16:05:51 | #35 | 9 | 11 | unklar (Exit 2 / Kolja vorlegen), zeit `20261218-160352`, primaer ja / Gegenprobe nein | nein | - |
| `sicht47-gate` | `9f5fe4be` (davor `c43bd39d`) | 2026-12-18 16:51:38 | #47 | 14 | 14 | unklar (Exit 2 / Kolja vorlegen), zeit `20261218-165006`, primaeres Modell ohne klare Mehrheit (3 Stichproben) | nein | - |
| `sicht59-gate` | `4e0d35d4` | 2026-12-18 16:06:16 | #59 | 30 | 14 | bestanden, zeit `20261218-160503`, beide Modelle einig "nein" | nein | - |

Weitere `sicht*`-Branches: `sicht60-gate` ist bereits auf `origin/main` gemergt
(`3777732f`), `sicht15-gate` und `sicht63-gate` zeigen auf `68d4b71a` und sind nicht
Gegenstand dieses Auftrags. Lokale Build-Branches: `build/sichtbranches-1218`
(`3234f73e`, 2026-12-18 17:00:37) und `build/sichtbranches-1218b` (dieser Lauf); keine
weiteren `build/sichtbranches*`-Branches vorhanden, keine angelegt.

## Pruefung je Branch

Pflichtdateien (`8bit.png`, `hd.png`, `diff.png`, `ausrichtung.txt`, `messung.txt`,
`meta.json`, `vision_gate/ergebnis.json`, `vision_gate/montage.png`, `index.html`) sind
in allen vier Branches vollstaendig vorhanden. Der jeweilige Branch-Diff aendert
ausschliesslich `reports/sicht/<n>/`, keine Datei ausserhalb.

- `sicht29-gate`: Merge-Verbot aus dem zurueckgenommenen Prueflauf vom 18.12. bleibt:
  Gate-Antwort "ja" widerspricht der Messung (Fenster 520,520,240,180: deckend braune
  Pixel 1337 von 43200 = 3,1 % HD gegen 795 = 1,8 % 8-Bit, Schatten-Luma 139,1 gegen
  140,5), war bereits am 18.12. um 16:10 verweigert, Frage `comi-sicht-29.md` offen.
  Die Sicht-HTML mit der offenen Frage liegt im Branch; Kolja entscheidet.
- `sicht35-gate`: Gate-Status unklar (Exit 2), primaeres Modell ja, Gegenprobe nein.
  Kein Merge; Kolja-Vorlage ueber die Sicht-HTML. Offene Frage im `meta.json`: was am
  Windows-Rechner an der Cursorposition sichtbar ist (Hand da/Streifen weg oder
  Streifen/Artefakt weiterhin da).
- `sicht47-gate`: Gate-Status unklar (Exit 2, Status "primaeres Modell ohne klare
  Mehrheit (3 Stichproben)"), kein Merge; Kolja-Vorlage. Offene Frage im `meta.json`:
  ob der Log-Beleg der Huhn-Actors (3 vor, 5 nach Rueckkehr 14->9->14, 3x Kostuem
  0067) fuer #47 reicht oder eine weitere Aufnahme mit Blick nach rechts noetig ist.
  Zusaetzlich Rohdump `reports/sicht/47/hd_state_raum14.log` mit 36110 Zeilen
  (2,7 MB) ueber der Rohdump-Grenze.
- `sicht59-gate`: bestanden, aber Merge-Verbot aus dem zurueckgenommenen Prueflauf
  bleibt: Rohdumps ueber der Grenze von 2000 Zeilen im Branch
  (`reports/sicht/59/zug_state.log` 2530 Zeilen/210 KB, `run_zunge/state_zug2.log`
  3364 Zeilen, `run_zunge/state_probe3.log` 2529 Zeilen, `run_zunge/state_probe2.log`
  2385 Zeilen). Ausserdem ist `4e0d35d4` bereits Vorfahr von `origin/main`
  (Merge `bf5a44af`, mit `b36ea8d4` zurueckgenommen); ein erneuter Merge wuerde die
  Sichtdaten nicht wieder einbringen. Kein Merge; Kolja-Vorlage/Sicht-HTML bleibt.

## Ergebnis

Kein Branch hat die Merge-Regeln erfuellt; es wurden keine Merges mit `--no-ff`
angelegt und keine Merge-Konflikte. `git diff origin/main..HEAD --name-only | grep -v
'^reports/sicht/'` ist leer (nach diesem Commit nur
`reports/sicht/merge-1218b-report.md`). Fuer keinen Branch ist ein Merge-Commit
anzugeben.

Push-Ergebnis: `build/sichtbranches-1218b` nach `origin/main` gepusht; neuer
`origin/main`-Hash nach Merge- und Berichts-Commit: `93ca2c17` (finaler `origin/main`
ist der Commit dieses Nachtrags).

Score unveraendert: COMI 12 offene Issues / 982 HD-Objekte / 0 fehlende State-Dateien
(Issues 29 und 59 werden durch diesen Lauf nicht geschlossen, das macht Kolja ueber
die Sicht-HTML).
