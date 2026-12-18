# Prueflauf Sicht-Branches 29, 35, 59 (2026-12-18)

Geprueft gegen `origin/main` `e0028d16` im Lane-Worktree `build/sichtbranches-1218`.
Alle drei Branches aendern ausschliesslich `reports/sicht/<n>/`, Pflichtdateien
(`8bit.png`, `hd.png`, `diff.png`, `ausrichtung.txt`, `messung.txt`, `meta.json`,
`vision_gate/ergebnis.json`, `vision_gate/montage.png`) vollstaendig vorhanden,
`stand` jeweils `2026-12-18`, keine Rohlogs > 1 MB.

| Branch | Commit | Dateizahl | Gate-Status (`vision_gate/ergebnis.json`) | gemergt | Merge-Commit |
|---|---|---:|---|---|---|
| `sicht29-gate` | `d9db7c3c` | 11 | bestanden, zeit `20261218-160200`, beide Modelle einig "ja" | ja | `f236dfd3` |
| `sicht35-gate` | `3893e1e2` | 11 | unklar (Kolja vorlegen), zeit `20261218-160352`, primaer ja / Gegenprobe nein | ja | `6be6cacd` |
| `sicht59-gate` | `4e0d35d4` | 14 | bestanden, zeit `20261218-160503`, beide Modelle einig "nein" | ja | `bf5a44af` |

Merges mit `--no-ff` in Reihenfolge 29, 35, 59; kein Konflikt. Nach jedem Merge
`git diff --stat HEAD~1` nur unter dem jeweiligen `reports/sicht/<n>/`.
`git diff origin/main..HEAD --name-only | grep -v '^reports/sicht/'` ist leer.
Fremde Arbeitsbaum-Aenderungen (`opencode.json`, `run/`, `scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat`)
blieben unberuehrt und sind nicht Teil der Commits.

Score unveraendert: COMI 12 offene Issues / 982 HD-Objekte / 0 fehlende State-Dateien.

Push-Ergebnis: `build/sichtbranches-1218` nach `origin/main` gepusht; neuer
`origin/main`-Hash nach Merge- und Berichts-Commit: `915a2e56` (finaler `origin/main`
ist der Commit dieses Nachtrags).
