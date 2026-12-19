# Issue #35 – Build/Emulation Cursorzelle: Build, Regress, Sichtlauf, Cursor-Dump A/B

Stand 2026-12-19, Rolle build, Lane `/opt/data/worktrees/comi-build`, Branch
`build/35-cursorzelle` von `fix35-cursorzelle` (`4718ccf6`), Basis `origin/main`
`25f1def6`. Kein Push, kein Merge, kein Tag, kein Release, keine Issue-Kommentare;
`fix35-cursorblank` (`2abe4cd6`) unangetastet. Fremde Arbeitsbaum-Aenderungen
(`FixFiles.bat`-EOL, `opencode.json`, `run/`) blieben unberuehrt und sind nicht
im Commit.

## 1. Build

Das frische Lane-Verzeichnis hatte kein `build-x11`. Build-Konfiguration und
Objekte wurden aus dem Haupt-Repo-Build uebernommen (gleicher Codebaum
`25f1def6`), die beiden geaenderten Quellen `cursor.cpp` und `gfx.cpp` neu
uebersetzt. `ccache` ist nicht im PATH; der Aufruf von `build-lane.sh` lief mit
dem ccache-Binary aus dem Cache-Pfad (`LD_LIBRARY_PATH` fuer libfmt/libhiredis):

```
bash /opt/data/projects/comi-hd/autopilot/build-lane.sh \
  /opt/data/worktrees/comi-build/scummvm/fork/build-x11
rc=0   (C++ cursor.o, gfx.o, LINK scummvm; nur bestehende Warnungen)
```

Binary `scummvm/fork/build-x11/scummvm`, sha256
`acd06020d9761d2d8886b84b72def548aa316b303093bd4840891ba5e75153fd`.
`grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` = **21** (unveraendert).

## 2. Regression

`reports/sicht` ist im Worktree skip-worktree/absent; deshalb im Haupt-Repo-Baum:

```
cd /opt/data/local/comi-hd-repo
/opt/data/local/comi-hd-repo/venv/bin/python3 \
  /opt/data/projects/comi-hd/harness/regress.py \
  /opt/data/projects/comi-hd/harness/baseline.json
```

Ergebnis **Exit 0**: `Faelle: 33 Baseline, 38 jetzt, 5 neu (19, 30, 65, 66, 67)`,
`keine Regression`.

## 3. Frischer Sichtlauf Raum 9

```
SICHT_OUT="$PWD/reports/sicht/35-cursorzelle" \
SICHT_BIN="$PWD/scummvm/fork/build-x11/scummvm" \
bash /opt/data/projects/comi-hd/autopilot/sicht.sh 35 9
```

`SICHT_BIN` zeigt auf das Lane-Binary (sonst nutzt `sicht.sh` das Haupt-Binary).
Lauf: `rc=0`, `h=33 r=33`, `Paar h00009.ppm/r00009.ppm`,
`Korrelation 0.941`, `sicher`, mittlere Differenz 15.78. `seq/`, `run/` und
`run.log` wurden nach der Messung aus dem Worktree entfernt; Logs liegen im
gemeinsamen Dump-Ordner
`/opt/data/projects/comi-hd/work/dumps/issue35-cursorzelle/sicht35/`.

Messung im Fenster `110,40,240,150` des frischen `hd.png` (1280x960):

- Alte Bandflaeche `x=140..300, y=62..90`: `white_frac=0.000`, mittlere RGB
  `(31.8, 16.0, 0.0)`; das frueher beschriebene weisse Band mit vier Symbolen
  ist nicht vorhanden (historisch vor 35b: `white_frac=0.946`, vier dunkle
  Komponenten bei x=154..161/194..201/234..241/274..281, y=70..79).
- Genau ein Cursor-Symbol (HD-Objekt 105, `CURSOR_HD obj=105`,
  `hdPos=(280,124)` in 2560x1920 = `(140,62)` im 1280x960-Dump, Verschiebung
  **0 px**; Deckflaeche im Dump `x=194..225, y=94..131`, ein zusammenhaengendes
  Symbol).
- `8bit.png` ist Szenenreferenz (Backend-Cursor bei aktivem HD-Cursorobjekt
  geblankt, `CURSORBLIT w=1 h=1`).

## 4. Cursor-Dump A/B (`HD_CURSOR_BLIT_DUMP`, Zustand 1/2)

Normales Raum-9-Boot nutzt den HD-Cursor `obj=105` und damit das HD-Asset
(`CURSOR_HD`), nicht den 80x56-Fallback. Fuer die A/B-Messung der
`updateCursor`-Aenderung liefen beide Binaries (Basis `25f1def6` ohne Fix und
`build/35-cursorzelle` mit Fix) mit einem temporaeren HD-Root, in dem nur
`0003_system-cursor-icon_0000/0001.png` fehlt; damit greift der 80x56-Pfad
(`CURSOR_HD_DROP`, `hdDrawCursorInto`). Der Zustand 2 wird per FIFO
`gmove 320 240` gesetzt; weil der bestehende #58-Blank-Guard im Wrapper danach
den Backend-Cursor auf 1x1 setzt, wurde fuer die beiden Mess-Binaries dieser
Guard voruebergehend deaktiviert (Quelltext vor dem finalen Build per
`git checkout` zurueckgesetzt; Branch enthaelt nur den Fix `4718ccf6`).

| Zustand | Binary | CURSORDATA | CURSORBLIT | Dump (BMP) | deckend | Bbox | Komponenten |
|---|---|---|---:|---|---:|---|---:|
| Index 1 weiss | ohne Fix | w=80 h=56 **bpp=4** RGBA | w=80 h=56, `d44230a2` | 80x56 | 1098 | x=0..79, y=0..13 | 4 Zellen (20 px) |
| Index 2 rot | ohne Fix | w=80 h=56 **bpp=4** RGBA | w=80 h=56, `77a0f246` | 80x56 | 1098 | x=0..79, y=0..13 | 4 Zellen (20 px) |
| Index 1 weiss | mit Fix | w=80 h=56 **bpp=1** CLUT8 | w=80 h=56, `6dc6aca2` | 80x56 | 173 | x=27..42, y=16..34 | 1 Hand-Symbol |
| Index 2 rot | mit Fix | w=80 h=56 **bpp=1** CLUT8 | w=80 h=56, `1c41a646` | 80x56 | 173 | x=27..42, y=16..34 | 1 Hand-Symbol |

Die vom SDL-Backend geschriebene BMP-Datei ist bei beiden Varianten ein
32-Bit-BMP (RGBA-Container); die Cursorflaeche selbst wechselt laut Log von
`bpp=4` (RGBA, gefaltete Quellzeilen) auf `bpp=1` CLUT8, und der Inhalt von
1098 deckenden Pixeln in vier 20-px-Zellen auf 173 deckende Pixel in einem
einzigen Symbol. Die beobachtete Bbox `y=16..34` entspricht der Quell-BOMP-Lage
aus `CURSORZELLE.md` (Sollwert dort y=17..32, 1 px Abweichung in y).

Rohdumps und Lauf-Logs (nicht versioniert):
`/opt/data/projects/comi-hd/work/dumps/issue35-cursorzelle/` mit
`ohne_fix_idx{1,2}_*.bmp`, `mit_fix_idx{1,2}_*.bmp`,
`ohne_fix_run.log`, `mit_fix_run.log`, `mit_fix_unpatched_weiss_run.log`.

## 5. Vision-Gate

Nicht aufgerufen: Provider ist laut Auftrag bis `2026-12-21T10:30:40Z`
`RATE_LIMITED` (Exit 2 waere keine Abnahme). Kein `ergebnis.json`/
`montage.png` entstanden; keine Abnahme behauptet. Sichtpaar, Fenster
`110,40,240,150` und Frage stehen fuer den spaeteren Gate-Lauf bereit.

## 6. Ergebnis

Build-Wrapper rc 0, Regress Exit 0, frischer Sichtlauf Raum 9 mit genau einem
Cursor-Symbol und ohne weisses Vier-Zeilen-Band (Lage `(140,62)`, 0 px
Verschiebung), Cursor-Dump A/B bestaetigt `bpp=1` CLUT8 und ein Hand-Symbol
statt vier Zellen. Kein Merge, kein Push; Issue #35 bleibt **offen**.
