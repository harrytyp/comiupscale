# Befund Issue #40 – Font-Luecke zwischen Release-Archiven und Installations-Doku

Lane `issue40-doku-tabelle`, Branch `issue40-doku-tabelle`, Basis `origin/main` `148b1005`.
Abfrage- und Messdatum: **2026-12-19**.

## Abfrage auf GitHub

`gh release list --repo harrytyp/comiupscale` und je relevantem Release
`gh release view <tag> --repo harrytyp/comiupscale --json tagName,publishedAt,assets`.

| Release | Datum (publishedAt) | Asset | Groesse (Byte) |
|---|---|---:|---:|
| `hd_assets_v1.0.4` | 2026-08-26T14:33:22Z | `hd_assets_part1.zip` | 537,028,660 |
| `hd_assets_v1.0.4` | 2026-08-26T14:33:22Z | `hd_assets_part2.zip` | 1,475,696,390 |
| `hd_assets_v1.0.4` | 2026-08-26T14:33:22Z | `hd_assets_part3.zip` | 1,505,516,717 |
| `hd_assets_v1.0.4` | 2026-08-26T14:33:22Z | `hd_assets_part4.zip` | 1,478,368,937 |
| `hd_assets_v1.0.4` | 2026-08-26T14:33:22Z | `comi-original-assets.zip` | 83,986,955 |
| `hd_assets_v1.0.5` | 2026-09-24T20:14:33Z | `hd_assets_part1.zip` | 931,296,693 |
| `hd_assets_v1.0.5` | 2026-09-24T20:14:33Z | `hd_textures_v1.0.5_objects_layers.zip` | 183,501,639 |
| `hd_assets_v1.0.7` | 2026-12-07T21:50:10Z | `hd_assets_part1.zip` | 922,376,621 |

Weitere HD-Releases: `hd_assets_v1.0.6` (2026-09-27) hat ebenfalls `hd_assets_part1.zip`
(938,445,542 Byte) und das v1.0.5-Patch-Archiv; `hd_assets_v1.0.8` bis `hd_assets_v1.0.11`
(2026-12-08 bis 2026-12-10) sind Patch-Releases (`hd_patch_v1.0.8.zip`, `hd_patch_v1.0.9.zip`,
`hd_assets_v1.0.10.zip`, `hd_assets_v1.0.11.zip`, 9.244 bis 31.416.497 Byte) ohne volles
`hd_assets_part1.zip`. Kein Release, Tag, Asset oder Upload wurde geaendert.

## Archivmessung (entpackt unter `/opt/data/cache/scratch/issue40-assets/`)

Die drei relevanten `hd_assets_part1.zip` wurden nach TMPDIR geladen und mit Python
`zipfile` ausgelesen; gezaehlt wurden alle Eintraege sowie Dateien mit `font` im Pfad
(kleingeschrieben, entspricht dem Font-Ordner `hd/fonts/`).

| Release | Archiv | Eintraege | Font-Dateien | Font-Pfade |
|---|---|---:|---:|---|
| `hd_assets_v1.0.5` | `hd_assets_part1.zip` | 1352 | **0** | keine |
| `hd_assets_v1.0.4` | `hd_assets_part1.zip` | 920 | **5** | `hd/fonts/FONT0.NUT_chars.png` bis `hd/fonts/FONT4.NUT_chars.png` |
| `hd_assets_v1.0.7` | `hd_assets_part1.zip` | 1357 | **5** | `hd/fonts/FONT0.NUT_chars.png` bis `hd/fonts/FONT4.NUT_chars.png` |

Verteilung der obersten Ordner (nur Dateien):

- `hd_assets_v1.0.4/hd_assets_part1.zip`: backgrounds 81, objects 600, objects_layers 234, fonts 5.
- `hd_assets_v1.0.5/hd_assets_part1.zip`: backgrounds 135, objects 982, objects_layers 234, fonts 0, object_map.json 1.
- `hd_assets_v1.0.7/hd_assets_part1.zip`: backgrounds 135, objects 982, objects_layers 234, fonts 5, object_map.json 1.

Damit ist der Nutzerbericht fuer `v1.0.5` bestaetigt (0 Fonts), aber fuer die heute in der
Anleitung verlinkte `v1.0.7` enthaelt `hd_assets_part1.zip` die fuenf Fonts. Ein neues
Font-Paket oder ein neues Release ist dafuer nicht notwendig.

## Doku-Korrektur

Betroffene Datei: `docs/INSTALL-DETAILS.md` (Tabelle „Install the HD Textures“ und
manuelle Installationsanleitung; `README.md` verlinkt diese Datei nur).

Vorher, Zeile 48:

    | `hd_assets_part1.zip` | [hd_assets_v1.0.7](https://github.com/harrytyp/comiupscale/releases/tag/hd_assets_v1.0.7) | backgrounds, objects, object layers, fonts, `object_map.json` | 880 MB |

Nachher, Zeile 48:

    | `hd_assets_part1.zip` | [hd_assets_v1.0.7](https://github.com/harrytyp/comiupscale/releases/tag/hd_assets_v1.0.7) | backgrounds, objects, `objects_layers`, 5 fonts (`hd/fonts/FONT0..FONT4.NUT_chars.png`), `object_map.json` | 922,376,621 bytes (880 MiB) |

Vorher, Zeile 58:

    1. Download `hd_assets_part1.zip` from `hd_assets_v1.0.7` and the three costume parts from `hd_assets_v1.0.4`.

Nachher:

    1. Download `hd_assets_part1.zip` from `hd_assets_v1.0.7` (includes the five fonts) and the three costume parts from `hd_assets_v1.0.4`.

Zusaetzlich steht direkt unter der Tabelle jetzt der gemessene Vergleich (`v1.0.7` part1:
1357 Eintraege, 5 Fonts; `v1.0.5` part1: 1352 Eintraege, 0 Fonts; `v1.0.4` part1: 920
Eintraege, 5 Fonts, daher neben `v1.0.7` part1 nicht noetig). Keine nicht existierenden
Assets werden verlinkt; `scripts/assets_manifest.txt` fuehrt bereits `hd_assets_v1.0.7`
mit `backgrounds,objects,objects_layers,fonts` plus die drei Kostuemteile aus v1.0.4.

## Score

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py` am
2026-12-19:

    COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien

Issue #40 bleibt **OPEN**; To-do-Punkt 1 (Launcher-EXE-Link und versioniertes
Release, Tag-Push als Frage in `decisions/pending/comi-40-release.md`) ist unberuehrt.
