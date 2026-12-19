# Pruefbericht Build/Emulation: Issue #60 Lane `sicht60-zuordnung` ABGELEHNT (1219e)

Stand 2026-12-19, Arbeitsbaum `/opt/data/worktrees/comi-build`, Branch
`sicht60-zuordnung` (`cd778c67`). Kein Merge, kein Push, kein Quelltext,
keine Assets, kein `getenv`-Schalter, kein Tag/Release, kein Issue-Kommentar,
nichts geloescht.

## Ergebnis: nicht gemergt

Die Regelpruefung ist ROT: `git diff --check origin/main...sicht60-zuordnung`
liefert Exitcode 2 wegen zwei Trailing-Whitespace-Zeilen in
`reports/sicht/60-zuordnung/index.html`:

```
reports/sicht/60-zuordnung/index.html:32: trailing whitespace.
+  
reports/sicht/60-zuordnung/index.html:34: trailing whitespace.
+  
```

Erfolgskriterium verlangt `git diff --check` rc 0; damit kein `--no-ff`-Merge
und kein Push nach origin/main. (Lokaler `main` im Haupt-Repo traegt bereits
einen unpushed Merge `e8a0b4d1` von `comi-w1`; `origin/main` bleibt
`3d8eb519`, dieser Lauf hat `main` nicht angefasst.)

## Uebrige Pruefzeilen (gruen, nachgezaehlt)

- `git fetch origin`; `git log --oneline origin/main..sicht60-zuordnung`:
  nur `cd778c67` (1 Commit auf `origin/main` `3d8eb519`).
- `git diff --stat origin/main...sicht60-zuordnung`: 12 Dateien (+172), nur
  unter `reports/sicht/60-zuordnung/` (`8bit.png`, `8bit_nativ.png`,
  `BERICHT.md`, `ausrichtung.txt`, `diff.png`, `hd.png`, `index.html`,
  `messung.txt`, `meta.json`, `trace_auszug.txt`,
  `vision_gate/ergebnis.json`, `vision_gate/montage.png`); kein Code, kein
  `hd/`, keine Assets, kein `seq/`, kein Rohdump (`trace_auszug.txt` 19 Z.).
- Diff ausserhalb `reports/sicht/60-zuordnung/` leer; `scummvm/fork/engines/scumm/gfx.cpp`
  `getenv` 21 == 21 (origin/main == Branch).
- `vision_gate/ergebnis.json`: Status `bestanden`, Exit 0, beide Modelle einig
  `ja`; `vision_gate/montage.png` vorhanden.
- `ausrichtung.txt`: beginnt mit `sicher` (Korrelation 0,977, mittlere
  Differenz 19.15).
- `meta.json`: room 29, stand 2026-12-19, kein `ersatzpaar`; `index.html`
  vorhanden.
- `git merge-base --is-ancestor cd778c67 origin/main`: Exit 1 (nicht gemergt,
  erwartungsgemaess bei Ablehnung).

## Score

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`:
`COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
(Stand 2026-12-19T03:01:57Z).

Issue #60 bleibt OPEN; `decisions/pending/comi-sicht-60.md` bleibt unberuehrt.
Naechster Schritt: Trailing Whitespace in `index.html` (Zeilen 32/34) im
Coder-Branch entfernen, dann erneut pruefen.
