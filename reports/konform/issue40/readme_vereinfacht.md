# Befund Issue #40 – README auf die drei noetigen Wege vereinfacht

Stand 2026-12-18, Branch `issue40-readme`, Basis `origin/main` `abe6c5e5`.
Rolle: coder; kein Build, keine Kompilierung, kein Emulieren, keine schweren
Messlaeufe. `README.md` enthaelt jetzt die drei Wege Launcher/Exe-Start,
Selbstbau und FAQ/Probleme mit Links in die Doku; alle Detailabschnitte stehen
vollstaendig in verlinkten `docs/`-Dateien. Alte Download-Links zu Textur-Paketen
und `archive.org/details/COMI_4k` stehen nur noch in den Detail-Dokumenten, nicht
mehr im README.

## Ergebnis (Zahl)

| Pruefung | vorher | nachher |
|---|---:|---:|
| `wc -l README.md` | 605 | **83** (hoechstens 160) |
| `grep -niE 'hd_assets_part\|/releases/download/hd_assets\|archive\.org/details/COMI_4k' README.md` | Treffer | **0 Treffer** (rc 1) |
| Linkpruefung `test -f` fuer alle README-Ziele | — | **alle rc 0** |
| `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` | 21 | **21** |
| `git diff --check` | — | **rc 0** |

## Abschnittstabelle: Abschnitt alt -> neue Datei:Zeile

Die Zeilenangaben unter "alt" sind `README.md` auf `origin/main` (`abe6c5e5`),
die Zeilenangaben unter "neu" sind der Stand auf `issue40-readme`.

| Abschnitt alt (README-Zeilen) | neuer Ort (Datei:Zeile) |
|---|---|
| Titel, Screenshot, Bildunterschrift (1-6) | `README.md:1-6` (gebuehrend bleiben) |
| Table of Contents (8-21) | `README.md:22-73` (Drei-Wege-Uebersicht statt Detail-TOC; alle Inhalte siehe unten) |
| Overview + Features (25-35) | `README.md:8-20` |
| Choose Your Path (39-47) | `README.md:22-24` (drei Wege), Details unterhalb |
| Path A: Quick Start, Schritt 1 Get the Game (51-63) | `docs/INSTALL-DETAILS.md:11-23` |
| Path A: Quick Start, Ueberschrift Schritt 2 Install the HD Textures (65-65) | `docs/INSTALL-DETAILS.md:25` |
| Path A: Schritt 2 Launcher-Weg, Abdeckung und Grenzen (67-198) | `docs/LAUNCHER.md:742-875` |
| Path A: Entwickler-Wrapper, Paket-Tabelle, manuelle Installation, Zielordnerstruktur, Checking and repairing an install (200-281) | `docs/INSTALL-DETAILS.md:25-108` |
| Path A: Schritt 3 4K Cutscenes (Optional) (283-291) | `docs/INSTALL-DETAILS.md:110-118` |
| Path A: Schritt 4 Run (293-297) | `docs/INSTALL-DETAILS.md:120-124` |
| Path A: Schritt 5 CD-Quality Music (Optional) (299-339) | `docs/CD_QUALITY_MUSIC.md:152-192` |
| Path B: Build Everything Yourself (343-343) | `docs/INSTALL-DETAILS.md:126` |
| Path B: B1 Extract Original Assets (345-374) | `docs/INSTALL-DETAILS.md:128-157` |
| Path B: B2 Upscale with RealESRGAN (376-392) | `docs/INSTALL-DETAILS.md:159-175` |
| Path B: B3 Build the ScummVM Fork inkl. SDL2 fuer Windows (394-446) | `docs/INSTALL-DETAILS.md:177-229` |
| Path B: B4 Assemble & Play (448-460) | `docs/INSTALL-DETAILS.md:231-243` |
| Controls (464-474) | `docs/INSTALL-DETAILS.md:245-254` |
| Configuration (477-485) | `docs/INSTALL-DETAILS.md:256-263` |
| Troubleshooting (488-497) | `docs/FAQ.md:10-18` |
| Technical Details: ScummVM Fork (500-507) | `docs/INSTALL-DETAILS.md:265-272` |
| Technical Details: HD Assets (509-514) | `docs/INSTALL-DETAILS.md:274-279` |
| Technical Details: HD Pack Manifest (516-534) | `docs/INSTALL-DETAILS.md:281-299` |
| Technical Details: Known Issues (536-538) | `docs/FAQ.md:20-23` |
| Repository Structure (542-559) | `docs/INSTALL-DETAILS.md:301-318` |
| Documentation Index (563-576) | `docs/INSTALL-DETAILS.md:320-332` |
| Acknowledgments (579-590) | `docs/INSTALL-DETAILS.md:334-344` |
| License (593-605) | `docs/INSTALL-DETAILS.md:346-357`; Kurzfassung `README.md:75-83` |

Jede Passage wurde verschoben, nicht geloescht. Innere Markdown-Links der
verschobenen Passagen wurden auf ihre neue relative Lage angepasst
(`../build/BUILD.md`, `../LICENSING.md`, `../release/windows/`, `LAUNCHER.md`);
die externen URLs und Kommandos blieben unveraendert.

## Linkpruefung der verbliebenen README-Ziele (`test -f`)

| Ziel | `test -f` Exitcode |
|---|---:|
| `LICENSING.md` | 0 |
| `build/BUILD.md` | 0 |
| `docs/ASSET_PIPELINE.md` | 0 |
| `docs/BUILD.md` | 0 |
| `docs/BUILD_MATRIX.md` | 0 |
| `docs/CD_QUALITY_MUSIC.md` | 0 |
| `docs/FAQ.md` | 0 |
| `docs/INSTALL-DETAILS.md` | 0 |
| `docs/LAUNCHER.md` | 0 |
| `docs/OFFENE-FEHLER.md` | 0 |
| `docs/RELEASE-PROCESS.md` | 0 |
| `docs/screenshots/room9.png` | 0 |

Jeder Installationsweg im README zeigt damit per Link auf eine existierende
Datei in `docs/` (Launcher/Exe-Start: `docs/LAUNCHER.md` und
`docs/INSTALL-DETAILS.md`; Selbstbau: `docs/ASSET_PIPELINE.md`,
`docs/INSTALL-DETAILS.md`, `docs/BUILD.md`, `docs/BUILD_MATRIX.md`; FAQ:
`docs/FAQ.md`, `docs/OFFENE-FEHLER.md`).

## Aenderungen (Datei:Zeile)

- `README.md:1-83`: auf Overview, drei Wege (Launcher/Exe-Start, Selbstbau,
  FAQ/Probleme) und Lizenz-Kurzfassung gekuerzt, alle Wege mit Doku-Links.
- `docs/INSTALL-DETAILS.md:1-357`: neue Detail-Doku mit verschobenen
  README-Abschnitten (Spiel, manuelle Installation, Cutscenes, Selbstbau,
  Controls, Konfiguration, technische Details, Repository-Struktur,
  Doku-Index, Danksagungen, Lizenz).
- `docs/FAQ.md:1-23`: neue FAQ mit Troubleshooting-Tabelle und Known Issues.
- `docs/LAUNCHER.md:742-875`: README-Block zur Launcher-Abdeckung und den
  Grenzen vollstaendig angehaengt.
- `docs/CD_QUALITY_MUSIC.md:152-192`: README-Abschnitt CD-Quality Music
  vollstaendig angehaengt.
- `reports/konform/issue40/readme_vereinfacht.md`: dieser Bericht.

Keine Aenderung an `setup_wizard/`, `launcher/`, `scripts/`, `scummvm/`,
`tests/`, `harness/`, `hd/`, `release/`. Keine neuen Dateien ausserhalb von
`docs/` und `reports/konform/issue40/`. Kein Push, kein Merge, kein Tag,
keine GitHub-Aktion; Issue #40 bleibt offen.

## Nachweise

- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` = 21.
- `git diff --check` rc 0.
- Score-Lauf `python3 /opt/data/scripts/score_projects.py` (2026-12-18T20:36:54Z):
  `COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`.

## Fuer den Builder

Nur Dokumentation und README geaendert, kein Quelltext und keine Tests; ein
Build ist nicht erforderlich. Zu pruefen sind hoechstens die README-Linkliste,
`wc -l README.md` und der Score-Lauf.
