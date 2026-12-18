# Befund Issue #59 – Build, frischer Sichtlauf und Vision-Gate fuer `alligator59-anker`

Rolle: build. Stand: 2026-12-18. Branch `alligator59-anker`, geprueft gegen `origin/main`
(`f7dd46d7` nach `git fetch`). Kein Merge, kein Push, kein Tag, `hd/` unveraendert.

## Branch und Diff

- `git log --oneline origin/main..alligator59-anker`: nur `5d631190 fix(#59): HD-Kostuem 0171
  fuer AKOS-Codec CDAT unskaliert verankern` (Basis `4b6592db`).
- `git diff --stat origin/main...alligator59-anker`: nur
  `scummvm/fork/engines/scumm/gfx.cpp` (+22) und `reports/konform/BEFUND_59_FIX.md` (+144).
  Gegen `origin/main` sind zusaetzlich nur die zwei Doku-Commits von `origin/main` enthalten
  (README/docs, nicht im Branch-Commit); der Code-Commit bleibt ungemergt.
- `git diff --check` rc 0; `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` = 21 (unveraendert).
- Fixstelle: `gfx.cpp:79-84` (Codec-Konstanten/Helfer), `gfx.cpp:4906-4909`
  (`sclX = sclY = 255` fuer `CDAT_RLE=5` und `RUN_MAJMIN=16`).

## Build im Lane-Worktree

Frisches `scummvm/fork/build-x11` konfiguriert wie in `references/parallel-lanes.md`:

```
cd scummvm/fork/build-x11 && ../configure --opengl-mode=none --disable-nasm \
  --disable-all-engines --enable-engine=scumm --enable-engine=scumm-7-8 \
  --with-sdl-prefix=/opt/data/tmp/sdl-x11 \
  --with-png-prefix=/opt/data/local/comi-hd-repo/build/install/native-prefix \
  --with-zlib-prefix=/opt/data/local/comi-hd-repo/build/install/native-prefix
```

- configure rc 0.
- `ccache` war im Host-PATH nicht installiert; die Debian-Pakete `ccache 4.11.2-2`,
  `libfmt10`, `libhiredis1.1.0` wurden nach
  `/opt/data/cache/scratch/opencode/ccache-deb/root` entpackt und fuer den Aufruf in
  `PATH`/`LD_LIBRARY_PATH` gelegt. Danach unveraenderter Wrapper:
  `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh "$PWD/scummvm/fork/build-x11"`
  (`flock build.lock`, `make -j1 CC="ccache gcc" CXX="ccache g++"`).
- Build rc 0; Log `reports/konform/issue59-anker/build.log` (46.708 B),
  Zeile 179 `C++ engines/scumm/gfx.o`, Zeile 956 `LINK scummvm`; Lane-Binary
  `scummvm/fork/build-x11/scummvm` (67.957.144 B, 21:00 UTC).

## Frischer Sichtlauf Raum 30

- `zug.cmds`: `act 7 711`.
- Aufruf mit Lane-Binary (nicht dem ungefix ten Binary im Haupt-Repo):
  `SICHT_BIN="$PWD/scummvm/fork/build-x11/scummvm" SICHT_OUT="$PWD/reports/sicht/59-anker" SICHT_CMD_FILE="$PWD/reports/sicht/59-anker/zug.cmds" bash /opt/data/projects/comi-hd/autopilot/sicht.sh 59 30`
- rc 0, `rc=0 h=33 r=33`, `run.log`: `JEV HARNESS: SENTENCE verb=7 obj=711!`.
  `seq/` und `run/` vor dem Commit entfernt.
- Gewaehltes Paar `h00025/r00025` = gleicher 8-Bit-Frame (Spiel-F73) wie der Vorher-Stand
  `reports/sicht/59/` (`h00024/r00024`; 8-Bit-Fenster vor/nach pixelgleich, Mittel 0,0).
  `meta.json: room = 30`, `issue = 59`, `stand = 2026-12-18`, kein `ersatzpaar`.
  `ausrichtung.txt`: `sicher` (Korrelation 0,979, Vollbild-Mittel 17,88, 245.056 Pixel >25).

### Zahlen im Fenster `464,176,240,448` (240x448 = 107.520 Pixel)

| Messwert (HD gegen 8 Bit) | vorher `59` | nachher `59-anker` |
|---|---|---|
| Mittlere RGB-Differenz (Summe 3 Kanaele) | 56,20 | 22,77 |
| Pixel >25 | 37.058 = 34,47 % | 28.663 = 26,66 % |
| Maximum | 724 | 553 |
| Figurbox HD-Kostuem 0171 in `hd.png` | 261x433 bei (412,264) | 314x522 bei (402,178) |

- Baseline vor der Zungenbewegung (`h00018` in diesem Lauf): Fenster-Mittel 20,68,
  22,8 % >25; der Nachher-Frame F73 liegt damit nur noch knapp ueber der Bewegungs-Baseline.
- Cel 1 (AKOS 0171) ist in 8 Bit 157x261; 2x in `hd.png` = 314x522, Sollanker
  `(201,89)*2 = (402,178)`. Die Nachher-Figurbox deckt sich exakt damit; vorher war sie
  um Faktor 212/255 verkleinert und um (+10,+86) px versetzt. Rechnerischer Restversatz 0 px,
  SIFT im BEFUND_59_FIX <=2 px. Die Behauptung des Branches (doppelter Kopf weg,
  HD-Kostuem deckungsgleich, kein Verkleinerungsversatz) wird von den Zahlen gestuetzt.

## Vision-Gate

```
/opt/data/local/comi-hd-repo/venv/bin/python3 harness/vision_gate.py gate --issue 59 --raum 30 \
  --sicht "$PWD/reports/sicht/59-anker" --fenster 464,176,240,448 \
  --frage "Ist im rechten HD-Bild ausserhalb des Alligators ein doppelter, versetzter oder verkleinerter Teil von Alligator oder Zunge sichtbar?"
```

- Exitcode 0, Status `bestanden`, `status_text`: beide Modelle einig: nein.
  Primaer `xiaomi/mimo-v2.6-flash` (2 von 3 Stichproben `nein`; eine Stichprobe `ja` mit
  Konfidenz 0,6, dunkler Fleck links neben dem Maul), Gegenprobe `xiaomi/mimo-v2.6-pro`
  (3 von 3 `nein`). `magenta_anteil=0.0`, `katalog_abgleich` Raum 30 Abstand 2,7.
- `ergebnis.json` und `montage.png` kopiert nach `reports/sicht/59-anker/vision_gate/`
  (Quelle `reports/vision_gate/59-20261218-210944/`, nicht versioniert); Gate-stdout zusaetzlich
  `reports/konform/issue59-anker/gate.out`.
- Sicht-HTML-Vorlage fuer Kolja: `reports/sicht/59-anker/index.html`
  (`sicht_html.py reports/sicht/59-anker`, rc 0, 4.997.260 B, Bilder eingebettet).

## Pruefzeilen fuer den Nachpruefer

```
git diff --check                                                                  # rc 0
grep -c getenv scummvm/fork/engines/scumm/gfx.cpp                                # 21
grep -c "LINK     scummvm" reports/konform/issue59-anker/build.log               # 1
cat reports/sicht/59-anker/ausrichtung.txt                                        # beginnt "sicher"
cat reports/sicht/59-anker/messung.txt                                            # basis=h00025/r00025, korrelation=0.979
python -c "import json;m=json.load(open('reports/sicht/59-anker/meta.json'));print(m['room'],m['issue'],'ersatzpaar' in m)"  # 30 59 False
python -c "import json;d=json.load(open('reports/sicht/59-anker/vision_gate/ergebnis.json'));print(d['status'],d['ja_nein'],d['ja_nein_gegenprobe'])"  # bestanden nein nein
```

## Score

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`:

`COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`

## Grenzen / offen

- Kein Merge des Code-Commits vor Koljas Antwort (Sicht-HTML-Vorlage oben).
- Die Gate-Primaerprobe hatte eine abweichende Stichprobe (`ja`, Konfidenz 0,6); die
  Mehrheit der Primaerprobe und die Gegenprobe sind `nein`, Gate-Status `bestanden`.
- Sicht ist ein Frame-Paar (F73) aus einem Lauf; kein neuer `getenv`-Schalter, keine
  Asset-Aenderung, keine fremden Aenderungen im Worktree angefasst.
