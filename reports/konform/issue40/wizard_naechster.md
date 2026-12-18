# Befund Issue #40 – Naechster Wizard-Baustein: HD-Version und Update-Kennung

Stand 2026-12-18, Branch `wizard-teil2-40`, Basis `origin/main` `47a8e5d5`.
Rolle: coder; kein Build, keine Kompilierung, keine Emulation, keine schweren
Messlaeufe. Leichte Python-Selbsttests und der Score-Lauf sind unten woertlich
belegt.

## Bestandsaufnahme auf main (Basis `47a8e5d5`)

| Issue-Punkt | Was der Wizard auf main heute tut (Datei:Zeile) | abgedeckt |
|---|---|---|
| HD-Textur | `setup_wizard/pipeline.py:483-514` (`step_assets_download`, nur `express`) ruft `scripts/install.sh --holen --ziel <install.ziel>` auf; `scripts/install.sh:152-203` (`hole_pakete`) nimmt fehlende Bausteine aus `scripts/assets_manifest.txt`, `scripts/install.sh:121-149` prueft die Byte-Groesse, `scripts/patch_apply.sh:20-57` wendet die Patchkette mit SHA-256 an. Im `full`-Modus erzeugen `setup_wizard/pipeline.py:121-185` (`step_upscale`) und `424-468` (`step_deploy`) die Texturen lokal. | ja (Installation/Bereitstellung; Versions- und Update-Anzeige fehlte) |
| Musik | Kein Wizard-Schritt in `setup_wizard/pipeline.py:641-656` (`PIPELINE_STEPS`); nur der unvollstaendige Komponenten-Eintrag `ffmpeg` in `setup_wizard/pipeline_components.json:139-157` (`status: unvollstaendig`). `setup_wizard/config.yaml:1-75` hat keinen Musik-Abschnitt; `docs/CD_QUALITY_MUSIC.md:1-150` beschreibt den manuellen OST-Weg. | nein |
| Videos | `setup_wizard/pipeline.py:517-527` (`step_videos`) zaehlt nur vorhandene `*.mp4` unter `ScummVM/monkey3/hd/videos` und meldet `download or extract needed`; kein Download, kein Abgleich. | nicht angefasst, Lane #32 |
| Versionierung | `setup_wizard/gui.py:56-79` (`versions`, nur die als deprecated markierte Tk-Oberflaeche) liest `hd.json` und den ersten `backgrounds`-Tag aus `scripts/assets_manifest.txt`. Die Pipeline selbst (`setup_wizard/pipeline.py:483-514`, `572-596`) liest `hd_versions.json` nicht und zeigt keine installierte/verfuegbare Version; `step_packcheck` ruft `scripts/pack_manifest.py` ohne `--version` auf, daher faellt `scripts/pack_manifest.py:47-63` auf die Platzhalterversion `0.0.0` zurueck. | nein |

Gewaehlt wurde **Versionierung/Update-Kennung**: kleinster fehlender Punkt,
braucht keinen externen Download und keine neue Komponente. Musik braucht
ffmpeg/OST-Abgleich; Videos sind ausdruecklich Lane #32.

## Aenderungen (Datei:Zeile)

- `setup_wizard/pipeline.py:219-235`: `_clean_version`/`_version_key` lesen
  numerische Versionen auch aus Tags wie `hd_assets_v1.0.10` oder `v1.0.10` und
  vergleichen als Zahlen-Tupel (`1.0.10` > `1.0.9`).
- `setup_wizard/pipeline.py:238-278`: `_version_catalog` liest `hd_versions.json`
  mit klaren Fehlern bei fehlender Datei, kaputtem JSON oder fehlendem
  `versions`-Feld. `_catalog_entry_complete` akzeptiert eine Version nur als
  vollstaendig, wenn `complete: true` gilt und jedes Rezeptpaket eine positive
  ganzzahlige Groesse und einen 64-stelligen Hex-SHA-256 traegt.
- `setup_wizard/pipeline.py:281-385`: `_detect_installed_version` liest die
  installierte Version aus `hd/hd.json` (numerisch, nicht `0.0.0`) und
  `.patches`-Markern ueber `scripts/patches_manifest.txt`; die hoechste belegte
  Version gewinnt. `_write_hd_json_version` ersetzt eine Platzhalter- oder
  veraltete Version atomar: Nachbar-`.tmp`, `json.dump`, `flush`, `fsync`,
  `os.replace`, bei Fehler Entfernen der `.tmp`-Datei und alter `hd.json` bleibt
  unveraendert; vorhandenes `manifest_sha256` wird ueber das kanonische JSON neu
  berechnet.
- `setup_wizard/pipeline.py:388-419`: `_hd_roots`/`_select_hd_dir` suchen das
  HD-Verzeichnis in `install.ziel` (`<ziel>/hd`, `<ziel>`) und den bisherigen
  Wizard-Pfaden (`hd`, `ScummVM/monkey3/hd`, `game/hd`), bevorzugt mit `hd.json`.
- `setup_wizard/pipeline.py:422-485`: neuer Schritt `step_versions`. Er liest
  `hd_versions.json` und die installierte Version, ohne Netz oder Download.
  Hoehere vollstaendige Katalogversion mit gueltiger Groesse/SHA wird als
  verfuegbar angeboten; eine neuere, aber unvollstaendige Katalogversion (derzeit
  `1.0.11`) wird nur als Hinweis genannt, nicht als Update. Bei `.patches`-Quelle
  wird eine alte/Platzhalter-`hd.json`-Version atomar nachgeschrieben.
- `setup_wizard/pipeline.py:841-876`: `step_packcheck` nutzt dasselbe
  HD-Verzeichnis wie `step_versions`, schreibt eine per Patch-Marker belegte
  Version atomar in vorhandene `hd.json` und uebergibt die erkannte Version beim
  Neuanlegen als `--version` an `scripts/pack_manifest.py`.
- `setup_wizard/pipeline.py:921-937`: `PIPELINE_STEPS` enthaelt
  `("🏷  HD Version", step_versions)` direkt vor `step_assets_download`.
- `scripts/pack_manifest.py:122-133,156`: `write_atomic` schreibt `hd.json` ueber
  `.tmp` + `flush` + `fsync` + `os.replace`, mit Aufraeumen bei Fehler.
- `tests/test_setup_wizard_pipeline.py:182-325`: sechs neue Selbsttests fuer
  Update-Kennung ohne Netz, aktuellen Stand, atomare Platzhalter-Aktualisierung
  samt neuem `manifest_sha256`, fehlgeschlagenen `os.replace` (alte Datei bleibt,
  keine `.tmp`), fehlenden Katalog und unvollstaendige Rezeptmetadaten
  (Groesse/SHA fehlen).
- `docs/LAUNCHER_PLAN.md:217`: Status 2026-12-18 fuer `step_versions`,
  atomares `hd.json`, `step_packcheck` und offene Punkte Musik/Videos nachgetragen.

## Ausgaben und Fehlerfaelle

- Katalog fehlt/kaputt: Warnung `HD-Versionskatalog ... nicht lesbar ...` bzw.
  `... ist kein gueltiges JSON ...`, Schritt liefert `False`, kein Absturz.
- Keine numerische Version im Katalog: Warnung, `False`.
- Keine vollstaendige Version mit positiver Groesse und 64-Hex-SHA256: Warnung
  `... hat keine vollstaendige Version mit Groesse und SHA256`, `False`.
- Kein `hd.json` und keine `.patches`: `HD-Textur Version: nicht installiert in
  <hd>; verfuegbare Version <X>`, `True`.
- Installierte Version == verfuegbare vollstaendige Version: Erfolgsmeldung
  `HD-Textur Version <X>: aktuell`.
- Installierte Version < verfuegbare: Warnung `HD-Textur Version: installiert
  <alt>, Update verfuegbar auf <neu>`.
- Installierte Version > verfuegbare: Info `... neuer als verfuegbare
  vollstaendige Version ...`.
- Nicht vergleichbare Version: Warnung `... nicht mit Katalogversion ...
  vergleichbar`.
- Neuere unvollstaendige Katalogversion (real `1.0.11`): Info `Katalog fuehrt
  1.0.11 als neueste Version, aber unvollstaendig; nicht als Update angeboten`.
- Kaputtes/Platzhalter-`hd.json`: Warnung (`kein gueltiges JSON`, `keine
  numerische Version`, `Platzhalterversion 0.0.0`); vorhandene Patch-Marker
  duerfen die Version trotzdem belegen.
- Atomarer Schreibfehler: Warnung `hd.json Version konnte nicht atomar
  geschrieben werden: ...`, alte Datei bleibt vollstaendig, `.tmp` wird entfernt.

Kein Download: Der Schritt erreicht `urllib.request.urlopen` nicht; der Test
ersetzt `urlopen` durch einen Abbruch und bleibt gruen. Groesse und SHA256 werden
am Katalogeintrag geprueft (Rezeptpaket), nicht an einer Datei geladen.
Vorhandene gueltige `hd.json` wird bei passender Version nicht angefasst.

## Nachweis mit echtem `hd_versions.json`

Isolierter Lauf von `pipeline.step_versions` (temporaeres HD-Verzeichnis unter
`/opt/data/cache/scratch/opencode`, kein Netz, echtes `hd_versions.json`):

```
== installed 1.0.9 + real hd_versions.json
  HD-Textur Version: installiert 1.0.9, Update verfuegbar auf 1.0.10
  Katalog fuehrt 1.0.11 als neueste Version, aber unvollstaendig; nicht als Update angeboten
returned True
hd.json version = 1.0.9
== installed 1.0.10 + real hd_versions.json
  HD-Textur Version 1.0.10: aktuell
  Katalog fuehrt 1.0.11 als neueste Version, aber unvollstaendig; nicht als Update angeboten
returned True
hd.json version = 1.0.10
== placeholder 0.0.0 + .patches 1.0.10
  HD-Paket /opt/data/cache/scratch/opencode/tmpn1t1y6n7/hd: hd.json traegt Platzhalterversion 0.0.0
  hd.json Version auf 1.0.10 aktualisiert (Quelle: Patch-Marker)
  HD-Textur Version 1.0.10: aktuell
  Katalog fuehrt 1.0.11 als neueste Version, aber unvollstaendig; nicht als Update angeboten
returned True
hd.json version = 1.0.10
== kein hd.json
  HD-Textur Version: nicht installiert in /opt/data/cache/scratch/opencode/tmpveyvdo7v/hd; verfuegbare Version 1.0.10
  Katalog fuehrt 1.0.11 als neueste Version, aber unvollstaendig; nicht als Update angeboten
returned True
```

## Python-Selbsttests (leicht, kein Build)

| Pruefung | Ergebnis | Exitcode |
|---|---|---|
| `python3 tests/test_setup_wizard_pipeline.py` | 20 Tests OK (14 alt + 6 neu) | 0 |
| `python3 tests/test_launcher_contract.py` | 8 Tests OK | 0 |
| `python3 tests/test_setup_wizard_bridge.py` | 16 Tests OK | 0 |
| `python3 tests/test_setup_config.py` | 20 Tests OK | 0 |
| `python3 tests/test_gui_plan.py` | 16 Tests OK | 0 |
| `python3 tests/test_pack_manifest.py` | 5 Tests OK | 0 |

Hinweis: Der Venv-Python unter `/opt/data/local/comi-hd-repo/venv/bin/python3`
hat kein `pyfiglet`; `tests/test_launcher_contract.py` braucht deshalb
`python3` aus der Shell-Umgebung (dort ist `pyfiglet` vorhanden). Die Tests mit
UI-Stub (`test_setup_wizard_pipeline.py`) laufen in beiden Umgebungen.

## Keine neuen getenv-Schalter

| Pruefung | vorher (HEAD `47a8e5d5`) | nachher |
|---|---:|---:|
| `cd launcher && grep -rc 'getenv' src \| awk -F: '{s+=$2} END{print s+0}'` | 0 | 0 |
| `grep -r 'getenv' setup_wizard \| wc -l` | 0 | 0 |

`git diff --check` rc 0.

## Pruefzeilen fuer die Build-Lane

Exakt im Lane-Worktree ausfuehren; erwartet werden jeweils Exitcode 0 und alle
Tests gruen:

```bash
python3 tests/test_setup_wizard_pipeline.py
python3 tests/test_launcher_contract.py
python3 tests/test_setup_wizard_bridge.py
python3 tests/test_setup_config.py
python3 tests/test_gui_plan.py
python3 tests/test_pack_manifest.py
./launcher/cargo.sh test --test pipeline_components
./launcher/cargo.sh test --test repair_button
```

- `pipeline_components`/`repair_button` muessen unveraendert gruen bleiben
  (`alpha-bleed-model` `vollstaendig`, uebrige Eintraege `unvollstaendig`).
- Zusaetzlich im Builder: `python3 setup.py --version` und ein Pipeline-Lauf mit
  Fixture-`hd_versions.json`/`hd.json` pruefen, dass `step_versions` vor
  `step_assets_download` laeuft und keine Netzfunktion aufruft.

## Offene Grenzen

- Der Schritt kennzeichnet Update-Verfuegbarkeit; er fuehrt selbst keinen
  Download/Update aus. Der bestehende `step_assets_download`-/Patch-Weg bleibt
  fuer das Holen zustaendig.
- Musik hat weiterhin keinen Wizard-Schritt; Videos wurden nicht angefasst
  (Lane #32).
- Im `full`-Modus ohne Patch-Marker bleibt eine neu erzeugte `hd.json` ohne
  numerische Version beim bisherigen Platzhalterverhalten (`0.0.0`); der
  Express-/Patch-Weg wird dagegen aus `.patches` belegt.
- Kein Build und kein vollstaendiger Wizard-/Launcher-Lauf in dieser Lane.

## Score

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
(Stand 2026-12-18) meldet unveraendert:

```
COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien
```
