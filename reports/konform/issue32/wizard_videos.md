# Befund Issue #32 – Setup-Wizard-Schritt `step_videos`

Stand 2026-12-18, Branch `issue32-wizard-videos-32` von `wizard-teil4-40`
(`a5f1b77b`), `issue32-video-holen` (`66ba5692`) hineingemergt (Merge-Commit
`5ceb9228`). Rolle: coder; kein Build, keine Kompilierung, keine Emulation,
keine echten Paket-/Video-Downloads. Leichte Python-Selbsttests und der
Score-Lauf sind unten belegt.

## Tabelle: Schritt, Erkennung, Holen, ffmpeg

| Baustein | Umsetzung | Datei:Zeile |
|---|---|---|
| Schritt | `step_videos` ersetzt die alte Zaehlung (nur `ScummVM/monkey3/hd/videos`, `*.mp4`), nutzt `_select_hd_dir` wie `step_music` und zaehlt `<hd_path>/videos/<SAN>.mp4`; erwartet wie bisher `EXPECTED_VIDEOS = 15`. In `PIPELINE_STEPS` bleibt er direkt nach `step_upscale` und vor `step_music`. | `setup_wizard/pipeline.py:786`, `901-990`, `1294` |
| Video-Erkennung | `_valid_san_video` akzeptiert nur `.mp4` mit ASCII-Buchstaben/Ziffern im Stamm (Original-/Klein-/Grossschreibung wie das Spiel); `_scan_videos` trennt echte SAN-Videos von `.ia.mp4`-Derivaten. Derivate werden nur gemeldet und ignoriert, nie als Video gezaehlt. | `setup_wizard/pipeline.py:789-820`, Meldung `923-928` |
| Holen | Fehlende Videos laufen ueber den unveraenderten bestehenden Installer: `step_videos` ruft `bash scripts/install.sh --holen --ziel <game_dir>` auf; dort ist `hole_videos` (`scripts/install.sh:240-363`) der einzige archive.org-Pfad (COMI_4k, `source=original`, Groesse/MD5, atomar `*.part`, vorhandene gueltige Dateien ueberspringen, `.ia.mp4` ausfiltern). Keine zweite Download-Implementierung im Wizard. | `setup_wizard/pipeline.py:944-972`; `scripts/install.sh:240-363`, Aufruf `:380` |
| Trockenlauf ohne Netz | `step_videos(..., dry_run=True)` startet weder `install.sh` noch Netz: er meldet `n/t/15`, `Trockenlauf ohne Netz` und den genauen Holbefehl `bash scripts/install.sh --holen --ziel <game_dir>`. | `setup_wizard/pipeline.py:937-943` |
| ffmpeg-Pruefung | `[comi] ffmpeg_path` aus `<game_dir>/scummvm.ini` (Fallback `ROOT/scummvm.ini`) hat Vorrang wie im Spiel (`ConfMan.hasKey("ffmpeg_path","comi")`, `hd_video_player.cpp:140-142`); sonst `shutil.which("ffmpeg")` aus `PATH`. Fehlt beides oder ist der konfigurierte Pfad nicht ausfuehrbar, warnt der Schritt vor dem stillen 8-Bit-Rueckfall (`smush_player.cpp:1307`). | `setup_wizard/pipeline.py:822-899`; Fundstellen `scummvm/fork/engines/scumm/hd_video_player.cpp:140-142`, `smush_player.cpp:1307` |
| Doku | Status-Fortsetzung 4 in `docs/LAUNCHER_PLAN.md:220`, Pipeline-Tabellenzeile in `docs/ASSET_PIPELINE.md:54`. | `docs/LAUNCHER_PLAN.md:220`, `docs/ASSET_PIPELINE.md:54` |
| Tests | Neuer `VideoStepTest` mit 9 Selbsttests (vorhanden, Trockenlauf, `.ia.mp4` allein/neben echt, Holen ueber Skript, Fehlschlag, ffmpeg fehlt, `ffmpeg_path` aus INI, falscher `ffmpeg_path`, fehlendes Skript). | `tests/test_setup_wizard_pipeline.py:540-725` |

## Abweichung / Begruendung

- **Kein zweiter Download-Weg:** Der Wizard kopiert weder Metadaten-Parser
  noch Download-/MD5-Logik; er uebergibt nur `--holen --ziel` an
  `scripts/install.sh`. Der bestehende `hole_videos`-Schritt bleibt
  unveraendert.
- **Trockenlauf:** `dry_run=True` ruft `install.sh --trocken` **nicht** auf,
  weil schon `hole_videos` den archive.org-Metadatendownload per `curl`/`wget`
  braucht. Stattdessen bleibt der Wizard-Trockenlauf vollstaendig lokal und
  nennt den Holbefehl.
- **Nebeneffekt des bestehenden `--holen`:** Weil `install.sh --holen` auch
  `hole_pakete` und `patch_apply` ausfuehrt, koennen in `full`/`bring-your-own`
  beim Holen fehlender Videos zusaetzlich fehlende Textur-/Aenderungspakete
  geladen werden, wenn `install.sh` aufgerufen wird. Ein neuer
  `install.sh`-Schalter nur fuer Videos waere eine Erweiterung ausserhalb
  dieses Auftrags; siehe offene Frage.
- **Sollzahl 15:** Unveraendert aus der alten `step_videos`-Zeile und dem
  Befund (15 echte SAN-Szenen) uebernommen. Die tatsaechliche Dateiliste und
  Filterung holt weiterhin allein `hole_videos` aus den archive.org-Metadaten;
  der Wizard zaehlt lokal und meldet Abweichungen, ohne Namen zu raten.

## Ausgaben und Fehlerfaelle (vier Lagen, ohne Netz)

Isolierter Lauf mit `target_dir=<tmp>/hd`, `FakeProgress`, gepatchtem
`shutil.which`; `subprocess.run` und `urllib.request.urlopen` waren als
Abbruchfallen gesetzt (nie ausgeloest).

### 1. Videos vorhanden

`15` echte `SAN001.mp4`..`SAN015.mp4`, `ffmpeg` im PATH:

```
result=True
success Videos: 15/15 vorhanden in /opt/data/cache/scratch/opencode/tmpa7b2l9to/hd/videos
success Videos: ffmpeg bereit (PATH (/usr/bin/ffmpeg))
```

### 2. Videos fehlen (Trockenlauf ohne Netz)

Leeres `hd/videos`, `dry_run=True`, `ffmpeg` im PATH:

```
result=False
info    Videos: 0/15 vorhanden in /opt/data/cache/scratch/opencode/tmpv_xsa7ty/hd/videos, 15 fehlen (Trockenlauf ohne Netz)
info    Videos holen mit: bash scripts/install.sh --holen --ziel /opt/data/cache/scratch/opencode/tmpv_xsa7ty
success Videos: ffmpeg bereit (PATH (/usr/bin/ffmpeg))
```

### 3. ffmpeg fehlt

`15/15` Videos vorhanden, kein `ffmpeg` im PATH, kein `[comi] ffmpeg_path`:

```
result=False
success Videos: 15/15 vorhanden in /opt/data/cache/scratch/opencode/tmp5efxmnw_/hd/videos
warn    Videos: ffmpeg fehlt (nicht im PATH und [comi] ffmpeg_path nicht gesetzt; scummvm.ini). HD-Videos werden dann still in 8-Bit-Qualitaet abgespielt (smush_player.cpp:1307). ffmpeg in den PATH legen oder [comi] ffmpeg_path in scummvm.ini setzen.
```

`ffmpeg_path` in `scummvm.ini` gesetzt und ausfuehrbar: `result=True`,
`success Videos: ffmpeg bereit ([comi] ffmpeg_path=<pfad> (<pfad>))`. Ist der
konfigurierte Pfad nicht ausfuehrbar, gibt es keinen Rueckfall auf PATH, sondern
`warn Videos: ffmpeg unter [comi] ffmpeg_path=<pfad> nicht nutzbar ...` und
`result=False` (wie im Spiel, wo der Key Vorrang hat).

### 4. `.ia.mp4`-Derivat neben dem echten `<SAN>.mp4`

`15` echte Videos inklusive `BBSAN.mp4` plus `BBSAN.ia.mp4`, `ffmpeg` im PATH:

```
result=True
info    Videos: .ia.mp4-Derivate ignoriert (BBSAN.ia.mp4); das Spiel sucht nur <SAN>.mp4
success Videos: 15/15 vorhanden in /opt/data/cache/scratch/opencode/tmp2aghatwt/hd/videos
success Videos: ffmpeg bereit (PATH (/usr/bin/ffmpeg))
```

Ein allein liegendes `BBSAN.ia.mp4` zaehlt als `0/15` (nicht als Video), meldet
aber denselben Ignorier-Hinweis. Weitere gepruefte Fehlerfaelle:
`install.sh` endet mit `exit 1` -> Warnung mit letzter Ausgabezeile und
`keine <SAN>.mp4`; fehlendes `scripts/install.sh` -> Warnung ohne
Unterprozess; Teilstand nach Holen -> Warnung `n/15 vorhanden ... spielt die
Szene in 8-Bit`.

## Python-Selbsttests (leicht, kein Build)

| Pruefung | Ergebnis | Exitcode |
|---|---|---|
| `/opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_setup_wizard_pipeline.py` | 41 Tests OK (32 alt + 9 `VideoStepTest`) | 0 |
| `/opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_setup_config.py` | 21 Tests OK (unveraendert) | 0 |

## Keine neuen `getenv`-Schalter

| Pruefung | Stand |
|---|---:|
| `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` | 21 (unveraendert) |
| `grep -rn 'getenv' setup_wizard \| wc -l` | 0 |
| `grep -rn 'getenv' launcher/src \| wc -l` | 0 |
| `git diff --check a5f1b77b..HEAD` | rc 0 |

## Pruefzeilen fuer die Build-Lane

Exakt im Lane-Worktree ausfuehren; erwartet werden Exitcode 0 und alle Tests
gruen:

```bash
python3 tests/test_setup_wizard_pipeline.py      # Erwartung: 41 Tests OK incl. VideoStepTest (9)
python3 tests/test_setup_config.py               # Erwartung: 21 Tests OK
python3 tests/test_launcher_contract.py          # Erwartung: 8 Tests OK (pyfiglet aus Shell)
python3 tests/test_setup_wizard_bridge.py        # Erwartung: 16 Tests OK
python3 tests/test_gui_plan.py                   # Erwartung: 16 Tests OK
python3 tests/test_convert_ost.py                # Erwartung: 12 Tests OK
python3 setup.py --version                       # Erwartung: COMI Upscaled v...
bash -n scripts/install.sh                       # Erwartung: rc 0, keine Ausgabe
bash scripts/install.sh --help | grep -F 'HD-Videos:'
#   Erwartung: HD-Videos: <ziel>/hd/videos/<SAN>.mp4 (Quelle: https://archive.org/details/COMI_4k)
./launcher/cargo.sh test --test pipeline_components   # Erwartung: gruen (unveraendert)
./launcher/cargo.sh test --test repair_button         # Erwartung: gruen
./launcher/cargo.sh test --test music                 # Erwartung: gruen
./launcher/cargo.sh test --test videos                # Erwartung: gruen (Launcher-Videoweg)
grep -c getenv scummvm/fork/engines/scumm/gfx.cpp     # Erwartung: 21
grep -rn 'getenv' setup_wizard | wc -l                # Erwartung: 0
```

Zusaetzlich fuer den Builder (ohne echtes Netz, mit Fixture oder Fake-`bash`):

```bash
# Im Wizard: step_videos mit target_dir=<tmp>/hd, leeres hd/videos, dry_run=True
# -> meldet "0/15 ... Trockenlauf ohne Netz" und "bash scripts/install.sh --holen --ziel <tmp>",
#    startet keinen subprocess und keine Netzverbindung.
# Normaler Lauf mit Mock/fake scripts/install.sh, das 15 SAN*.mp4 in hd/videos legt:
# -> step_videos ruft ["bash", <skript>, "--holen", "--ziel", <tmp>] und meldet 15/15.
# Mit 15 SAN.mp4 + einem SAN.ia.mp4 + Fake-ffmpeg in PATH -> 15/15, Derivat ignoriert.
# Ohne ffmpeg und ohne [comi] ffmpeg_path -> Warnung "still in 8-Bit-Qualitaet" + smush_player.cpp:1307.
```

Echter `scripts/install.sh --holen --trocken --ziel <frisches Ziel>` gegen
archive.org bleibt der Build-/Abnahmepruefung vorbehalten (verlangt Netz und
zeigt nur den Plan; `.ia.mp4`-Derivate werden ausgelassen).

Hinweis: In dieser Coder-Lane wurden kein Build, keine Rust-Tests, keine
Emulator-/Headless-Laeufe und keine echten Downloads gestartet; nur die zwei
leichten Python-Tests, die Ausgabeproben oben, `git diff --check`, die drei
`getenv`-Zaehlungen und der Score-Lauf liefen.

## Offene Grenzen

- Der Wizard prueft `ffmpeg` nur und meldet den fehlenden Player; er installiert
  oder laedt `ffmpeg` nicht herunter (Launcher-Komponente bleibt separater Weg).
- Der Hol-Aufruf nutzt `scripts/install.sh --holen` unveraendert und damit auch
  dessen Paket-/Patch-Schritte; fuer `full`/`bring-your-own` kann das
  Texturpakete mitnehmen, wenn sie fehlen.
- Es gibt keine echte Video-Download- oder Wiedergabemessung in dieser Lane.
- Issue #32 bleibt offen; keine GitHub-Kommentare, keine
  `decisions/pending`-Datei.

## Offene Frage (max. 5 Zeilen)

1. Soll `scripts/install.sh` einen Schalter `--nur-videos` bekommen (ruft
   weiterhin nur `hole_videos` auf), damit `step_videos` in
   `full`/`bring-your-own` beim Nachholen fehlender Videos keine Textur- oder
   Aenderungspakete anfasst? Aktuell nutzt der Wizard unveraendert `--holen`.

## Score

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
(Exitcode 0, Stand 2026-12-18T20:00:06Z):

```
# Score, Stand 2026-12-18T20:00:06Z
COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien
```

Score bleibt 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien.
