# Branch-Bestand der drei offenen origin-Branches

- Datum: 2026-12-21 (Abruf/Fetch 2026-12-21T23:36Z)
- Repo: `/opt/data/local/comi-hd-repo`
- Lane: `build/branch-check-1221` (von `origin/main` = `1924ac83`)
- Keine Aenderungen an Branches/main: kein Merge, kein Push, kein Tag, kein Release, kein Delete, kein Issue-Kommentar, keine Assets geaendert.

## Ausgangslage: `git ls-remote --heads origin`

Vor und nach dem Lauf identisch (nach `git fetch origin`):

```
fa31727f950ece4dc0c3ef18d927a3d860bb9681	refs/heads/build/63-gate-r72b
e6320a27074971c9aa6f45fc83a4c848f7e3ffeb	refs/heads/build/issue40-merge-20261220
1924ac83b9e1ee5c9a23a828a5a8fbee765f7491	refs/heads/main
a02bcfd62f4d865aacbb21801fb58d642633a0ff	refs/heads/release-pipeline-asset
```

- `origin/main`: `1924ac83 2026-12-21 18:12:35 +0100 chore: stop tracking dumps, reports and archive; ignore them`
- Nach dem Lauf: `git -C /opt/data/local/comi-hd-repo log -1 --format=%h origin/main` = `1924ac83`; `ls-remote --heads origin` zeigt dieselben vier Koepfe.
- Hinweis: `origin/main` hat nach diesen Branch-Koepfen spaetere Commits; die Branch-Koepfe sind dennoch vollstaendig in `origin/main` enthalten (siehe ancestor-rc 0).

## Bestandstabelle

Bezugsbasis fuer alle Vergleiche: `origin/main` (`1924ac83`). `Commits main..branch` = `git log --oneline origin/main..<kopf>`; `diff --stat` = `git diff --stat origin/main...<kopf>` (leer = kein Inhaltsunterschied zum Merge-Base).

| Branch | Kopf | ancestor-rc | Commits main..branch | diff --stat | Einordnung |
|---|---|---|---|---|---|
| `release-pipeline-asset` | `a02bcfd6` (`a02bcfd62f4d865aacbb21801fb58d642633a0ff`) | 0 | leer | leer | enthalten |
| `build/63-gate-r72b` | `fa31727f` (`fa31727f950ece4dc0c3ef18d927a3d860bb9681`) | 0 | leer | leer | enthalten |
| `build/issue40-merge-20261220` | `e6320a27` (`e6320a27074971c9aa6f45fc83a4c848f7e3ffeb`) | 0 | leer | leer | enthalten |

Einordnung je Branch ausschliesslich aus diesen Messzeilen: fuer alle drei liefert `git merge-base --is-ancestor <kopf> origin/main` Exitcode 0, `git log --oneline origin/main..<kopf>` ist leer und `git diff --stat origin/main...<kopf>` ist leer. Damit ist der jeweilige Branch-Inhalt bereits in `origin/main` enthalten; es gibt keine nicht-gemergten Dateien oder Zeilen, keine Doku-only- oder Code-Diffs und keinen veralteten Reststand.

## Messwerte je Branch

### 1. `release-pipeline-asset` @ `a02bcfd6`

Kopf-Commit: `a02bcfd6 2026-12-17 22:04:41 +0000 docs(launcher): Basis-Zeile im Pipeline-Asset-Bericht auf 0a061cff/aa7334d5 korrigiert`

```
$ git merge-base --is-ancestor a02bcfd62f4d865aacbb21801fb58d642633a0ff origin/main; echo $?
0
$ git log --oneline origin/main..a02bcfd62f4d865aacbb21801fb58d642633a0ff
$ git diff --stat origin/main...a02bcfd62f4d865aacbb21801fb58d642633a0ff
$ git log -1 --format='%h %ci %s' origin/release-pipeline-asset
a02bcfd6 2026-12-17 22:04:41 +0000 docs(launcher): Basis-Zeile im Pipeline-Asset-Bericht auf 0a061cff/aa7334d5 korrigiert
$ git log -1 --format='%h %ci %s' origin/main
1924ac83 2026-12-21 18:12:35 +0100 chore: stop tracking dumps, reports and archive; ignore them
```

### 2. `build/63-gate-r72b` @ `fa31727f`

Kopf-Commit: `fa31727f 2026-12-19 23:27:24 +0000 Issue #63: Gate-Merge-Bericht (Beleg-Branch 140462ad gemergt, Exit 0 bestanden ja/ja, #63 offen, keine Asset-Aenderung)`

```
$ git merge-base --is-ancestor fa31727f950ece4dc0c3ef18d927a3d860bb9681 origin/main; echo $?
0
$ git log --oneline origin/main..fa31727f950ece4dc0c3ef18d927a3d860bb9681
$ git diff --stat origin/main...fa31727f950ece4dc0c3ef18d927a3d860bb9681
$ git log -1 --format='%h %ci %s' origin/build/63-gate-r72b
fa31727f 2026-12-19 23:27:24 +0000 Issue #63: Gate-Merge-Bericht (Beleg-Branch 140462ad gemergt, Exit 0 bestanden ja/ja, #63 offen, keine Asset-Aenderung)
$ git log -1 --format='%h %ci %s' origin/main
1924ac83 2026-12-21 18:12:35 +0100 chore: stop tracking dumps, reports and archive; ignore them
```

### 3. `build/issue40-merge-20261220` @ `e6320a27`

Kopf-Commit: `e6320a27 2026-12-20 01:31:24 +0000 Bericht: Issue #40 Build-Lane prueft #40-Branches (alle bereits auf origin/main), Build/Regress/Tests rc 0`

```
$ git merge-base --is-ancestor e6320a27074971c9aa6f45fc83a4c848f7e3ffeb origin/main; echo $?
0
$ git log --oneline origin/main..e6320a27074971c9aa6f45fc83a4c848f7e3ffeb
$ git diff --stat origin/main...e6320a27074971c9aa6f45fc83a4c848f7e3ffeb
$ git log -1 --format='%h %ci %s' origin/build/issue40-merge-20261220
e6320a27 2026-12-20 01:31:24 +0000 Bericht: Issue #40 Build-Lane prueft #40-Branches (alle bereits auf origin/main), Build/Regress/Tests rc 0
$ git log -1 --format='%h %ci %s' origin/main
1924ac83 2026-12-21 18:12:35 +0100 chore: stop tracking dumps, reports and archive; ignore them
```

## Ablauf (wertgleiche Kommandos)

```
cd /opt/data/local/comi-hd-repo && git fetch origin
git ls-remote --heads origin
for b in release-pipeline-asset build/63-gate-r72b build/issue40-merge-20261220; do
  head=$(git rev-parse origin/$b)
  git merge-base --is-ancestor "$head" origin/main; echo $?
  git log --oneline origin/main.."$head"
  git diff --stat origin/main..."$head"
  git log -1 --format='%h %ci %s' origin/$b
done
git log -1 --format='%h %ci %s' origin/main
```

Ergebnis: alle drei Branches `enthalten`; keine Aenderungen an Branches/main. Kein Build, kein Regress (kein Code geaendert).
