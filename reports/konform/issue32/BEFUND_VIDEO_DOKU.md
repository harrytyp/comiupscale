# Befund Issue #32 – Video-Doku und Installer-Widerspruch

Stand 2026-12-18, Branch `issue32-video-doku` auf `origin/main` `cc68dd28`.
Kein Build, keine Kompilierung, keine Emulation, kein Renderlauf. Nur `README.md`,
`setup.sh` und dieser Bericht geaendert; fremde Aenderung
`scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat` sowie `opencode.json`/`run/`
bleiben unberuehrt.

Ausgangsbefund: `8f549596` (`reports/konform/issue32/BEFUND.md`, Abschnitt 2) belegt
`<hd_path>/videos/<SAN>.mp4` (`hd_video_player.cpp:103-125`, `hd_path.h:104-119`),
externes `ffmpeg` aus `PATH` oder `[comi] ffmpeg_path` (`hd_video_player.cpp:140-142`)
und den stillen 8-Bit-Rueckfall (`smush_player.cpp:1307`). Das Spiel sucht nie
`.ia.mp4`-Dateien.

## Geaenderte Stellen

### 1. `README.md:202-212` – Ein-Befehl-Aussage praezisiert

Vortext davor (`README.md:200-201`):

```
The following scripts remain developer wrappers (not the user path):
```

Vorher:

```
One command downloads, verifies and unpacks everything that is missing:

bash scripts/install.sh --holen --ziel ~/COMI-HD

The wizard via `python setup.py` (developer wrapper) does the same thing: choose **express**,
and it calls that installer, so a single click is enough. `--trocken` shows the plan without
downloading anything.
```

Jetzt (`README.md:202-212`):

```
One command downloads, verifies and unpacks the missing HD texture and costume packages from
`scripts/assets_manifest.txt` (the engine, game data, music and HD videos are not in that
manifest and stay separate):

bash scripts/install.sh --holen --ziel ~/COMI-HD

The wizard via `python setup.py` (developer wrapper) calls that installer for the same
texture/costume packages: choose **express**, and it calls that installer, so a single click is
enough for those packages. `--trocken` shows the plan without downloading anything.
```

`scripts/assets_manifest.txt` hat keinen Video-Eintrag; Gegenprobe:
`grep -n video scripts/assets_manifest.txt` = kein Treffer (Exit 1). Ein Video-Eintrag
waere unehrlich, weil `scripts/install.sh` keinen Video-Baustein prueft und die
archive.org-Dateien keine GitHub-Release-Archive mit fester Groesse sind. Deshalb die
Behauptung praezisiert statt das Manifest zu erweitern.

### 2. `README.md:274-278` – Manifest-Abgrenzung

Vortext (`README.md:274-276`): `--holen reads scripts/assets_manifest.txt, checks the
size of every archive and unpacks it. ... all three are fetched together.`

Neu (`README.md:277-278`):

```
[docs/CD_QUALITY_MUSIC.md](docs/CD_QUALITY_MUSIC.md). HD videos are not in the manifest and are
not fetched by `--holen`; use step 3 below (manual extraction or `setup.sh`) for those.
```

### 3. `README.md:280-288` – ffmpeg-Hinweis und klarer Video-Weg

Vorher (`README.md:277-280` vor der Aenderung):

```
### 3. 4K Cutscenes (Optional)
For 4K upscaled cutscenes by **ubertrout** (~6 GB):
📥 https://archive.org/details/COMI_4k
Extract into `hd/videos/`. Without these, cutscenes play in original SD.
```

Jetzt (`README.md:280-288`):

```
### 3. 4K Cutscenes (Optional)
For 4K upscaled cutscenes by **ubertrout** (~6 GB):
📥 https://archive.org/details/COMI_4k
Extract into `hd/videos/` as `<SAN>.mp4` (the game looks up `<hd_path>/videos/<SAN>.mp4` and skips
archive.org's `.ia.mp4` side files). `setup.sh` downloads these videos automatically; the
one-command `scripts/install.sh --holen` way does not. Playback needs **`ffmpeg`** available on
`PATH`, or set `[comi] ffmpeg_path` in `scummvm.ini` to the binary
(`scummvm/fork/engines/scumm/hd_video_player.cpp:140-142`). Without ffmpeg or videos, cutscenes
fall back to original SD.
```

Damit steht die `ffmpeg`-Voraussetzung (`PATH` oder `[comi] ffmpeg_path` in
`scummvm.ini`, Verweis `hd_video_player.cpp:140-142`) im README, und der Video-Weg ist
eindeutig: manueller Schritt 3 oder `setup.sh` holt die Videos, `scripts/install.sh --holen`
nicht.

### 4. `setup.sh:184-196` – `.ia.mp4`-Derivate ueberspringen

Vortext (`setup.sh:183-184`): `if [ -n "$IA_FILES" ]; then` /
`echo "$IA_FILES" | while read -r fname; do`

Neu (`setup.sh:185-193`, innerhalb der Schleife vor `curl`):

```
            case "$fname" in
                *.ia.mp4)
                    real="${fname%.ia.mp4}.mp4"
                    if [ -f "$OUTPUT_DIR/hd/videos/$real" ] || printf '%s\n' "$IA_FILES" | grep -Fxq "$real"; then
                        echo "  Skipping $fname (real video $real present)"
                        continue
                    fi
                    ;;
            esac
```

Bedingung: Dateiname endet auf `.ia.mp4` **und** das echte `<SAN>.mp4` ist bereits in
`hd/videos/` vorhanden oder in der archive.org-Liste (`IA_FILES`) enthalten. Es wird
nichts geloescht; wenn kein echtes `<SAN>.mp4` existiert, wird die `.ia.mp4` weiterhin
geladen (Verhalten wie vorher).

## Gegenproben (ohne Build)

```
grep -rn "ffmpeg" README.md
```

Erwartung: mindestens der neue Video-Hinweis in `README.md:285-287` (Treffer auch bei
`README.md:71`, `README.md:121`, `README.md:170`, `README.md:307`). Erfuellt.

```
grep -c getenv scummvm/fork/engines/scumm/gfx.cpp
```

Erwartung: unveraendert `21`. Ist `21`; keine `getenv`-Schalter angelegt.

```
grep -n video scripts/assets_manifest.txt
```

Erwartung: kein Video-Eintrag (kein Treffer, Exit 1). Erfuellt; kein Eintrag
hinzugefuegt.

## Pruefzeilen fuer die Build-Lane

Keine eigenen Builds ausgefuehrt (nur `bash -n setup.sh` als Syntaxprobe, Ergebnis: ok).
Der Builder muss pruefen:

```bash
bash -n setup.sh                                    # Erwartung: Exit 0, keine Ausgabe
bash scripts/install.sh --help                      # Erwartung: Exit 0 bzw. bekannte Optionen; kein Video-Holen
grep -rn "ffmpeg" README.md                         # Erwartung: neuer Video-Hinweis in Zeile 285-287
grep -n video scripts/assets_manifest.txt           # Erwartung: Exit 1 (kein Video-Eintrag)
grep -c getenv scummvm/fork/engines/scumm/gfx.cpp   # Erwartung: 21
```

Falls ein Manifest-Parser-Test existiert (`grep -rln assets_manifest.txt tests/ scripts/`),
darf er mit unveraendertem Manifest weiter gruen sein; das Manifest wurde nicht
angefasst. `setup.sh` wurde nicht ausgefuehrt (laedt aus dem Netz und braucht
Spieldaten); die `.ia.mp4`-Schleife ist nur statisch per `bash -n` geprueft.

## Offene Frage (max. 5 Zeilen)

1. Soll `setup.sh` bei fehlendem `<SAN>.mp4` in der Liste die `.ia.mp4` ganz
   ueberspringen (statt sie als Fallback zu laden), falls Kolja sie als tote Beilage
   gar nicht will? Aktuell bleibt sie nur dann ungeladen, wenn das echte Video
   vorhanden ist.

## Score

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`:

```
# Score, Stand 2026-12-18T19:07:37Z
COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien
```

Score bleibt 12 offene Issues.
