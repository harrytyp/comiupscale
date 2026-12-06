# Befund Issue #40 – Installer-Prüfung und gezieltes Nachholen

Lane `comi-c`, Branch `fix/lane-c40a`. Ziel: `scripts/install.sh` kann eine vorhandene
Installation prüfen und nur fehlende Pakete aus einem Manifest holen.

## Was jetzt geprüft wird

`bash scripts/install.sh --pruefen --ziel <DIR>` prüft sieben Bausteine und gibt je eine Zeile
`ok`/`fehlt` aus, danach `fehlt: <n>`. Exit 1, wenn etwas fehlt, sonst 0.

| Baustein | Prüfung |
|---|---|
| Engine (scummvm) | Datei `<DIR>/scummvm` vorhanden |
| Hintergruende | Verzeichnis `<DIR>/hd/backgrounds` vorhanden und nicht leer |
| Objekte | Verzeichnis `<DIR>/hd/objects` vorhanden und nicht leer |
| Layer | Verzeichnis `<DIR>/hd/objects_layers` vorhanden und nicht leer |
| Fonts | Verzeichnis `<DIR>/hd/fonts` vorhanden und nicht leer |
| Audio | Verzeichnis `<DIR>/hd/audio` vorhanden und nicht leer |
| Spieldaten | `<DIR>/game/COMI.LA0..LA2` (groß oder klein) alle vorhanden |

Drei Wege ohne Netzzugriff durchgespielt (Platzhalterdateien unter `run40/`):
leeres Ziel → `fehlt: 7`, Exit 1; Teilziel → `fehlt: 4`, Exit 1; vollständiges Ziel →
`fehlt: 0`, Exit 0. Vollständige Ausgabe: `reports/konform/issue40/pruefung.txt`.

## Gezieltes Holen

`--holen` liest `scripts/assets_manifest.txt` (Format `Version|Dateiname|URL|Groesse|Bausteine`)
und lädt nur Pakete, die mindestens einen noch fehlenden Baustein enthalten. Schon geladene
Archive werden über ihre Byte-Größe wiedererkannt. `--trocken` zeigt nur den Plan.

Die Manifest-Einträge und ihre Paketkombination:

- `hd_assets_v1.0.5/hd_assets_part1.zip` → `backgrounds,objects`
- `hd_assets_v1.0.5/hd_textures_v1.0.5_objects_layers.zip` → `objects_layers`
- `hd_assets_v1.0.4/hd_assets_part1.zip` → `fonts`

Vollständig im Sinne dieser Prüfung ist also: v1.0.5 part1 + v1.0.5 objects_layers +
v1.0.4 part1 (Fonts) + eigene Spieldaten `COMI.LA0..LA2`; `hd/audio` ist optional (Soundtrack,
`docs/CD_QUALITY_MUSIC.md`). Engine und Spieldaten sind bewusst nicht im Manifest.

Belegt mit `--trocken`: leeres Ziel plant 3 Pakete, Teilziel (Engine/backgrounds/objects
vorhanden) plant 2 Pakete (Layer + Fonts), vollständiges Ziel plant 0. Ausgabe:
`reports/konform/issue40/pruefung.txt`.

## Unverifiziert / bewusst nicht gebaut

- **Font-Herkunft:** Ein Nutzerbericht sagt, in `hd_assets_v1.0.5/hd_assets_part1.zip` fehlten
  die Fonts; sie seien nur in `hd_assets_v1.0.4/hd_assets_part1.zip`. Nicht heruntergeladen und
  daher hier nicht bestätigt. Das Repo-Buildskript `scripts/apply_reupscale.sh` trägt dagegen
  `fonts` in v1.0.5 part1 ein. Das Manifest führt Fonts deshalb konservativ als eigenes Paket
  aus v1.0.4; findet der Nutzer Fonts schon in v1.0.5, entfällt dieser Download.
- **Echtes Downloadverhalten:** Nur `--trocken` und `curl -sI` getestet. Es wurde kein Paket
  heruntergeladen, entpackt oder gegen die Byte-Größe geprüft. `curl -I` liefert für alle drei
  URLs HTTP 302 zum Release-Asset (`reports/konform/issue40/curl_head.txt`).
- **Kostüme und Audio:** `hd/costumes` wird nicht geprüft und nicht geholt; die v1.0.4-Parts 2-4
  bleiben dafür manuell. Audio kommt nicht aus den HD-Paketen.
- **Modelle:** `models/RealESRGAN_x4plus_anime_6B.pth` braucht nur der Entwickler-Upscaler
  (`scripts/upscale_esrgan.py`), nicht der Endnutzer. Es steht als Hinweis im Manifest, ohne
  Downloadlogik.

## Belege

- `reports/konform/issue40/pruefung.txt` – alle `--pruefen`- und `--holen --trocken`-Läufe
- `reports/konform/issue40/gh_release_view.txt` – URLs/Größen per
  `gh release view <tag> --json tagName,assets --jq ...`
- `reports/konform/issue40/curl_head.txt` – `curl -sI` auf die drei Manifest-URLs
- `reports/konform/issue40/bash_n.txt` – `bash -n scripts/install.sh` → syntax ok

Keine Datei unter `release/` oder in den HD-Packs wurde geändert. Bestehende Aufrufe
(`--ziel`, `--spiel`, `--ohne-hd`) laufen unverändert weiter; die neuen Modi greifen nur mit
`--pruefen` bzw. `--holen` und brauchen dann kein `--spiel`.
