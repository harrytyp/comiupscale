# Pruefbericht Build/Emulation: Issue #60 Trailing Whitespace Sicht Teil 5 (1219f)

Stand 2026-12-19, Arbeitsbaum `/opt/data/worktrees/comi-build`, Branch
`sicht60-zuordnung`. Kein Tag, kein Release, keine Assets, nichts geloescht,
nichts verschoben, fremde Arbeitsbaum-Aenderungen stehen gelassen, kein
Issue-Kommentar.

## Ergebnis: gruen, Whitespace-Korrektur liegt auf origin/main

Bei der Pruefung stand `origin/main` bereits auf `d7f6e117` (Merge von
`4fa83483`, "Trailing Whitespace in Sicht-HTML und Merge-Bericht entfernt",
rc 0). Die Whitespace-korrigierte `reports/sicht/60-zuordnung/index.html`
ist damit auf `origin/main`; `4fa83483` ist Vorfahr von `origin/main`
(`git merge-base --is-ancestor 4fa83483 origin/main` rc 0). Der fruehere
Stand `3886dde9` trug noch die Fassung mit Trailing Whitespace in Zeilen
32 und 34.

Der Merge `d7f6e117` hat branchbedingt auch den ueberholten Bericht
`reports/sicht/merge-1219e-report.md` auf main gebracht; dieser Lauf hat ihn
nicht angelegt und nicht geloescht. Dieser Commit ergaenzt ausschliesslich
diesen Bericht; die Datei `reports/sicht/60-zuordnung/index.html` bleibt
unveraendert gegenueber `origin/main` `d7f6e117`.

## Pruefzeilen

- `git fetch origin`; `git log -1 --oneline origin/main` vor diesem Commit:
  `d7f6e117 Merge branch 'sicht60-zuordnung': Sicht #60 Teil 5 Trailing
  Whitespace in Sicht-HTML und Merge-Bericht entfernt (git diff --check rc 0)`.
- `git log -1 --oneline 4fa83483`: `4fa83483 Sicht #60 Teil 5: Trailing
  Whitespace in index.html und Merge-Bericht entfernt`.
- `git hash-object` der Datei in `4fa83483` und in `origin/main`:
  beide `80b3dfd7c1ba14dd4b1c9c6b699e5c1465e63553` (bytegleich).
- `git diff cd778c67 4fa83483 -- reports/sicht/60-zuordnung/index.html`:
  nur 2 Zeilenpaare (Zeilen 32 und 34), jeweils Leerzeichen entfernt
  (`-  ` zu `+`), keine Inhaltsaenderung.
- `git show origin/main:reports/sicht/60-zuordnung/index.html | awk '/[ \t]+$/
  {print NR": trailing"}'`: leer (kein Trailing Whitespace).
- `git diff --check 3886dde9 origin/main`: rc 0.
- `git diff --check 3886dde9 HEAD` (inkl. diesem Bericht): rc 0.
- `git diff --name-only 3886dde9 origin/main`: nur
  `reports/sicht/60-zuordnung/index.html` und
  `reports/sicht/merge-1219e-report.md`.
- `git diff --name-only origin/main HEAD`: nur
  `reports/sicht/merge-1219f-report.md`.
- `git diff -w 4fa83483 origin/main -- reports/sicht/60-zuordnung/index.html`:
  leer, rc 0.
- Kein Code, kein `hd/`, kein `scummvm/`, kein neuer `getenv`-Schalter in
  diesem Commit. Issue #60 bleibt OPEN, Abnahme bei Kolja.
