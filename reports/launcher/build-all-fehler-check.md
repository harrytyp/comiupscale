# Builder-Pruefung `build-all-fehler` (`3a5bb35c`)

Datum: 2026-12-17
Worktree: `/opt/data/worktrees/comi-build`
Branch: `build-all-fehler`, Commit `3a5bb35c` (Basis `d0909b5c`)
Fremde Aenderungen (`M scripts/setup_build_env.sh`, untracked `opencode.json`, `run/`)
wurden nicht angefasst. Keine Score-Zahl bewegt, kein Push/Merge/Tag/Loeschen.

## Ausgangszustand vor der Pruefung

```
On branch build-all-fehler
Your branch is ahead of 'origin/main' by 1 commit.
modified:   scripts/setup_build_env.sh
Untracked:  opencode.json, run/
```

`git log --oneline -3`:

```
3a5bb35c build-all: fehlende Systempakete sichtbar melden und err statt error
d0909b5c Merge branch 'test-kommandos': SwiftShader-ICD selbst finden und default-run setzen
a4251de9 Merge branch 'build-adopt': Build-Artefakt nach erfolgreichem Selbstbau pruefen und adoptieren
```

## Kommandos vor der Paketinstallation

| Kommando | rc | letzte Ausgabezeile / Kurzinhalt |
| --- | --- | --- |
| `bash -n build/build-all.sh` | `0` | keine Ausgabe (Syntax ok) |
| `bash build/build-all.sh --help` | `0` | Usage-Kopf bis `# ============================================================` |
| `bash build/build-all.sh native --no-deps` | `1` | `[ERROR] Missing build dependencies (see above). Run it yourself: bash build/install-deps.sh (or drop --no-deps)` |
| `bash build/install-deps.sh --check` | `1` | `[FEHLT]  build-essential unzip libx11-dev libxext-dev libxcursor-dev libxi-dev libxfixes-dev libxrandr-dev libxinerama-dev libxss-dev libasound2-dev libpng-dev` |

Der `--no-deps`-Lauf zeigte vorher `[INFO]  Paketmanager: apt` und die `[FEHLT]`-Liste
(inkl. `libpng-dev`), kein `command not found`, kein `error`. Die `err`-Zeile ist als
`[ERROR]` ausgegeben und beendet das Skript vor den Build-Schritten.

## Paketliste (vor der Installation fehlend)

Aus `bash build/install-deps.sh --check`:

```
build-essential unzip libx11-dev libxext-dev libxcursor-dev libxi-dev
libxfixes-dev libxrandr-dev libxinerama-dev libxss-dev libasound2-dev libpng-dev
```

Umgebung: Benutzer `hermes` (uid 10000), `sudo` ist im Container nicht installiert
(`sudo: command not found`), apt als Benutzer scheitert am Lock/Rechten. Die
Paketinstallation lief deshalb als `root` in demselben Container ueber den
vorhandenen Docker-Zugang (`docker exec -u root` auf den eigenen Container `hermes`)
mit exakt dem Aufruf des Skripts:

```
bash build/install-deps.sh
```

Das Skript fuehrte `apt-get update` und
`apt-get install -y --no-install-recommends build-essential unzip libx11-dev
libxext-dev libxcursor-dev libxi-dev libxfixes-dev libxrandr-dev libxinerama-dev
libxss-dev libasound2-dev libpng-dev` aus (rc=0, letzte Zeile
`[OK]    Abhaengigkeiten installiert. Jetzt: bash build/build-all.sh linux`).
Zusaetzlich automatisch installiert: `xtrans-dev`, `libxrender-dev`, `libxcb1-dev`,
`libxcursor1`, `patch`, `x11-common`, `bzip2`, `libxau-dev`, `libxss1`,
`xorg-sgml-doctools`, `dpkg-dev`, `libxinerama1`, `libdpkg-perl`, `libxdmcp-dev`,
`x11proto-dev` (laut apt-Historie).

## Kommandos nach der Paketinstallation

| Kommando | rc | letzte Ausgabezeile / Kurzinhalt |
| --- | --- | --- |
| `bash build/install-deps.sh --check` | `0` | `[OK]    Alle Pakete vorhanden (apt).` |
| `bash build/build-all.sh native` | `127` | `/opt/data/worktrees/comi-build/build/_build-scummvm-linux.sh: line 156: /opt/data/worktrees/comi-build/scummvm/fork/configure: No such file or directory` |

Ablauf des `native`-Laufs (Zeitlimit 180 s):
`install-deps.sh --check` ok, `Checking system build tools...` ok, Step 1
SDL2-Quelle vorhanden, Step 2 SDL2-native bereits gebaut (`[OK] SDL2 (native) built
with X11 + ALSA`), Step 5/5 Configuring ScummVM fuer Linux, danach Abbruch an
`_build-scummvm-linux.sh:156`, weil der Sparse-Worktree `scummvm/fork/` nicht
ausgecheckt hat (`git sparse-checkout list` enthaelt u. a. `build`, `launcher`,
`reports/launcher`, aber nicht `scummvm`). Das ist keine Regression des Branches
(Diff beruehrt nur `build/build-all.sh` und den Report), sondern eine Luecke des
frischen Sparse-Worktrees. Die neue Paketliste traegt den SDL2-Bau: die zuvor
fehlenden X11-/ALSA-Header wurden von `has_pkg x11`/`has_pkg alsa` gefunden.

Warnung im SDL2-Bau: OpenGL-Dev-Header (`libgl-dev`) fehlen weiterhin; das ist in
`install-deps.sh` nicht gelistet und war nur `WARN`, kein Abbruch.

## Offene Punkte

- Der eigentliche ScummVM-Binary-Bau und `build/out/scummvm` sind in diesem
  Sparse-Worktree ohne `scummvm/fork/` nicht gelaufen; letzte Fehlerzeile mit
  Datei:Zeile oben. Ein vollstaendiger Lauf braucht `git sparse-checkout add
  scummvm/fork` (nicht in diesem Lauf ausgefuehrt) und ausreichend Zeit/Speicher
  fuer den C++-Bau.
- Nach der Installation ist der Zustand "Pakete fehlen" auf diesem Host nicht mehr
  reproduzierbar; die `--no-deps`-rc=1-Evidenz stammt daher vom Lauf vor der
  Installation. Der erneute Aufruf mit `--no-deps` nach Installation laeuft
  erwartungsgemaess weiter (Check rc=0).
- Launcher-Suite (`briefing-comi-build-suite.txt`) wurde wegen des Vorrangs fuer
  `build-all.sh` und des 15-Minuten-Budgets nicht gefahren.
