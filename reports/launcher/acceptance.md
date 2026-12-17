# COMI Launcher Abnahmebericht (Phase 8.1)

Stand: Basis `origin/main` `df7e5c26`, Branch `launcher-acceptance-doku`.

Dieser Bericht ist Vorarbeit fuer den Phase-8.1-Build-Lauf. In diesem Lauf
wurden keine Builds, Tests, Emulator-/Headless-Laeufe oder Messungen
ausgefuehrt. Jede Zahl und jeder Exit-Code unten steht wortgleich in dem
jeweils genannten Phasenbericht. Verbindlicher Umfang:
`docs/LAUNCHER_PLAN.md:114-138`; Aufgabe/Belegpflicht:
`docs/LAUNCHER_PLAN.md:426-431`.

Statuswerte: `belegt` (durch genannten Bericht belegt), `nicht gemessen`
(kein Nachweis vorhanden), `offen` (Teilbelege vorhanden, Punkt nicht
abgeschlossen). Plattform-/Hardware-Fenster, das nicht im Bericht steht, ist
als "nicht gemessen" gekennzeichnet.

## Abnahme Abschnitt 1.8

| Punkt (Planzeile) | Status | Beleg | Anmerkung / Fenster |
|---|---|---|---|
| Rune Unit/Integration (116) | belegt | `reports/launcher/phase2-services.md:26` (18 Tests gruen, Manifest/State); `reports/launcher/phase2-download.md:25-35` (29 Tests gruen, lokaler HTTP-Server 127.0.0.1); `reports/launcher/phase2-patch.md:60-84` (11 neue Tests; Exit 0, `40 passed; 0 failed`); `reports/launcher/phase3-game.md:18-21` (49 Tests gruen, Spielerkennung/Pfadlogik); `reports/launcher/phase2-components.md:26-29` (45 Tests gruen, On-Demand-Komponenten); `reports/launcher/phase34-report.md:59-84` und `:99` (80 passed, Bug-Report-Redaktion); `reports/launcher/phase35-report.md:104-108` (version_catalog 4 passed); `reports/launcher/phase36-report.md:98-109` (engine_versions 3 passed; 91 passed); `reports/launcher/phase51-report.md:68` (update_check 8 passed); `reports/launcher/phase55-report.md:84-92` | Jeweils Phasenstand, keine einzige Gesamtzahl. Laeufe auf dem Linux-Buildhost; Fenster `ubuntu`/`windows`/`macos` und echte Hardware stehen nicht als Messfenster im Bericht: nicht gemessen. |
| Rune Headless-UI-Tests (117) | belegt fuer 1280x800 und 390x844 der fruehen Seiten | `reports/launcher/phase1-screens.md:26-29` (Snapshots, neun Sichtbilder: 7 Seiten 1280x800, zwei schmal 390x844); `reports/launcher/phase1-screens.md:37-58` (13 Tests gruen, 70 Layouts, Bildvergleich mit 1 %-Grenze, Abweichung > 24 je Kanal); `reports/launcher/phase1-theme.md:46` und `:63` (`fonts_load_and_have_licenses`, 10 Unit-Tests + 1 Smoke-Test bestanden, 0 fehlgeschlagen); spaetere Seiten: `reports/launcher/phase37-report.md:17-24` (640x400 und 1280x800), `reports/launcher/phase71-report.md:142-145` (fuenf Laeufe 1280x800 je Exit 0), `reports/launcher/phase72-report.md:126-135` (248 Tests bestanden, fuenf dump-tree-Laeufe 1280x800 rc=0, fonts test mit `LICENSES/`) | 390x844 fuer spaetere Seiten (versions/engine/extras/upscaler) nicht gemessen. Headless-Laeufe nutzten SwiftShader/`VK_ICD_FILENAMES` auf dem Host (`reports/launcher/phase72-report.md:128-132`, `reports/launcher/phase74b-report.md:132-136`). Sichtfreigabe Kolja offen. |
| Vertrags-Tests Launcher/Python (118) | offen | `reports/launcher/phase62-report.md:31-48` (acht Testfaelle: JSON-Zeilen, Fortschritt 0.42, Storno, Exit-Codes 0/1/2, genau ein Pipeline-Modul, kein Shell/getenv); `reports/launcher/phase62-report.md:52` nennt nur "erwartet gruen, Exit 0" | Testdatei `tests/test_launcher_contract.py` und Faelle belegt; ein Builder-Lauf/Exit-Code ist in keinem Phasenbericht belegt: Lauf nicht gemessen. |
| Fake-HTTP-Integration (119) | offen | `reports/launcher/phase2-download.md:25-35` (falscher Hash, zu grosse Antwort, zu kurze Antwort, 500er-Retry, Abbruch/Resume, Range ignoriert); `reports/launcher/phase2-archive.md:27-31` (Pfadausbruch, absoluter Pfad, Symlink, doppelter Eintrag, zu grosses Archiv); `reports/launcher/phase32-bericht.md:40-70` (lokaler HTTP-Server, 11 Tests; falscher Patch-/Basis-/Engine-Hash bricht vor Ziel/State/INI ab; Test 10: Express waehlt weder Pipeline- noch ffmpeg-Pakete); `reports/launcher/phase2-components.md:27-29` (music-ffmpeg laedt nur ffmpeg; express-hd laedt nur Engine und hd-express) | Der Punkt "Full-Knopf zieht nur die Pipeline-Komponenten" ist in den Berichten nicht als eigener Testfall belegt: nicht gemessen. Pflicht-Komponenten sind zudem `unvollstaendig` (`reports/launcher/phase61-report.md:88-94`). |
| Launcher-Self-Update-Test (120) | belegt (Host/Linux), Windows nicht gemessen | `reports/launcher/phase52-report.md:65-90` (`check` rc=0, `update_apply` 11 passed, 0 failed; Erfolg aus frischer Installation mit echtem Helfer-Prozess, falscher Hash, Abbruch, `--crash-at`, gesperrte Datei via `--simulate-locked`, zweiter Lauf laedt nichts); `reports/launcher/phase53-report.md:59-83` (6 passed Rollback-Faelle) | Echtes Windows-Verhalten (gesperrte laufende exe, `tasklist`-PID-Check) nicht auf einem Windows-Rechner gefahren (`reports/launcher/phase52-report.md:103-105`, `reports/launcher/phase53-report.md:96-99`): nicht gemessen. |
| Self-Build-Tests (121) | belegt fuer Dienst-Kern/Tests; Teile offen | `reports/launcher/phase74-report.md:63-97` (6 Fixture-Tests: Quelle, Toolchain, ELF/PE/Mach-O-Magic, lokaler Fixture-Build, Abbruch, Fehlschlag Exit 7); `reports/launcher/phase74-report.md:129-140` (6 bestanden, Exit 0; 249 bestanden, 0 fehlgeschlagen); `reports/launcher/phase74b-report.md:49-72` (5 neue Remote-Tarball-Tests); `reports/launcher/phase74b-report.md:120-130` (11 bestanden, Exit 0; 259 bestanden, 0 fehlgeschlagen); Dev-Build: `reports/launcher/phase51-report.md:46-49` (`official_build=false` -> `UpdateState::DevBuild`, kein Self-Update) | On-Demand-Toolchain-Nachinstallation, eigener Selbstbau-Screen und Windows/MSYS2/WSL nicht Teil des Dienstkerns (`reports/launcher/phase74-report.md:157-162`); UI-Anbindung offen und echter GitHub-Abruf nicht gemessen (`reports/launcher/phase74b-report.md:108-114`); Versionsbildschirm-Umschaltung noch nicht verdrahtet (`reports/launcher/phase51-report.md:82-88`). |
| Versions- und Delta-Tests (122) | belegt (Fixture/Service) | `reports/launcher/phase35-report.md:84-92` (4 Integrationstests: Katalog alle Versionen, 1.0.10 -> 1.0.11 nur neuer Patch, Downgrade nutzt Cache, falscher Hash/Abbruch stellt vorherigen Stand wieder her, `hd/audio`/`hd/videos` bytegleich); `reports/launcher/phase35-report.md:107-120` (4 passed; 87 passed; 4 Tests OK); `reports/launcher/phase36-report.md:100-109` (3 passed; Update v0.0.1 -> v0.0.2 genau 1 Anfrage, zweiter Lauf 0, Rollback 0, HD-Anfragen 0); `reports/launcher/phase55-report.md:59-76` und `:85-92` (4 passed, Cache-Wiederverwendung, HD-Dateien bytegleich/0 HD-Requests, gesperrte Datei stellt bytegleich wieder her); `reports/launcher/phase54-report.md:27-31` und `:59-60` (catalog_freshness 5 passed; test_release_catalog 4 passed) | Produktionskatalog hat 1.0.11 `complete: false`, weil die Rezepttabelle nur bis 1.0.10 reicht (`reports/launcher/phase54-report.md:129-131`); Fixture-Test deckt 1.0.10 -> 1.0.11 ab. Plattformfenster nicht gemessen. |
| ScummVM CxxTest (123) | belegt | `reports/launcher/phase4-hd-settings.md:24-38` (Testnamen Defaults, `hd_enabled=false` ohne HD-Pfad, Pfadreihenfolge, `hq_music`, Statusfaelle; `make -j1 test` Exit 0, 406 Tests, `OK!`); `reports/launcher/phase4-hd-tab.md:34-35` (Exit 0, 410 Tests, +4 neue); `reports/launcher/phase4-pruef.md:10` (`make -j1 test`: Exit 0, 410 Tests) | Lauf im bestehenden `scummvm/fork/build-x11` auf dem Linux-Host; ScummVM-CI-Matrix auf Windows/macOS nicht gemessen (`reports/launcher/phase54-report.md:121-124`). |
| ScummVM GUI-Test (124) | offen | `reports/launcher/phase4-hd-tab.md:44-64` (Xvfb `--dump-all-dialogs`, Exit 0, 5200 Snapshots; COMI-Tab Highres/Lowres, Nicht-COMI ohne Tab; echter GUI-Apply-/Reopen-Lauf mit Test-`scummvm.ini`); `reports/launcher/phase4-pruef.md:146-156` (vier Tab-Screenshots, deutsche HTML `reports/launcher/phase4-pruef/index.html` fuer Kolja); `reports/launcher/phase4-pruef.md:158-165` (naechster Schritt: Kolja sichtet HTML, dann Push-Freigabe) | GUI-Tests belegt; Sichtpruefung an Kolja steht aus (`reports/launcher/phase4-hd-tab.md:68-72`): offen, nicht erledigt. |
| Build/CI (125) | nicht gemessen | Workflow definiert: `reports/launcher/phase54-report.md:32-39` (`.github/workflows/release.yml`: Launcher-Build je Plattform inkl. `update_helper`, Engine-Artefakte `linux-x64`/`macos-arm64`/`windows-x64`, Release-Job); CI-/Plattformgrenzen: `reports/launcher/phase0-rune-spike.md:37-39` (Linux-CI braucht Vulkan-ICD; `x11`-Feature nicht aktiviert); `reports/launcher/doku82-report.md:100-102` (PE-/Mach-O-Ausfuehrung, Windows/MSYS2/WSL nicht gemessen) | Echter GitHub-Runner-Lauf des Workflows (inkl. Tag -> Release) ist ausdruecklich "nicht gemessen" (`reports/launcher/phase54-report.md:114-124`); Windows/macOS-Jobs nicht auf Runnern belegt. |

Hinweis zur ehrlichen Kennzeichnung (`docs/LAUNCHER_PLAN.md:138`): Alle Punkte
ohne Messfenster sind oben als "nicht gemessen" oder "offen" markiert; es wird
keine Aussage "laeuft auf allen Plattformen" ohne CI-Beleg getroffen.

## End-to-End-Abnahme pro Plattform

Vorgabe: "Frischer Ordner, nur Launcher-Paket, kein Python"
(`docs/LAUNCHER_PLAN.md:126-137`). Kein Phasenbericht dokumentiert diesen
Durchlauf pro Plattform; die Zeilen sind daher `nicht gemessen`, mit den
vorhandenen Teilbelegen.

| E2E-Punkt (Planzeile) | Status | Beleg (Teilbelege) | Anmerkung |
|---|---|---|---|
| 1. Spielordner waehlen, Validierung (127) | nicht gemessen | `reports/launcher/phase3-game.md:18-21` (49 Tests gruen, vier neue: vollstaendiger Ordner, fehlende Dateien einzeln benannt, Kleinbuchstaben, Kandidaten fuer drei Systeme); `reports/launcher/phase32-bericht.md:61-63` (fehlende `RESOURCE` wird einzeln gemeldet, 0 Fetch-Aufrufe) | Nur Dienst-/Fixture-Tests; E2E mit frischem Ordner und Launcher-Paket ohne Python nicht gemessen. |
| 2. Express-Installation inkl. Download, SHA, Entpacken, Patchkette, `hd.json` (128) | nicht gemessen | `reports/launcher/phase32-bericht.md:40-52` und `:81` (11 Tests, lokaler HTTP-Server; `fresh_express_install...` mit 3 Requests ohne Pipeline-/ffmpeg-Requests; `hd.json` 1.0.1, Scale 4, 2 Raeume, 2 Objekte; falsche Hashes lassen Ziel/State/INI unberuehrt; Exit 0, 60 bestanden); `reports/launcher/phase2-download.md:25-35`; `reports/launcher/phase2-patch.md:60-84`; `reports/launcher/phase2-archive.md:27-31` | Nur Service-/Fixtures auf dem Host; kein E2E in frischem Ordner nur mit Launcher-Paket ohne Python. |
| 3. Spiel starten, HD im Bild sichtbar, Schalter aus -> 8-Bit, wieder an -> HD (129) | nicht gemessen | `reports/launcher/phase4-pruef.md:62-111` (`hd_enabled=false`: Exit 0, 8-Bit-Screenshot 640x480, 206 Farben; `hd_enabled=true`: Exit 0, HD-Dump 1280x960, 189.757 Farben, Abstand 13,19 %); `reports/launcher/phase4-pruef.md:121-137` (Musik-Trace: `hq_music=true` 1 Oeffnung, `hq_music=false` 0 Oeffnungen); `reports/launcher/phase4-hd-tab.md:57-64` (GUI-Apply/Reopen) | Engine-Laeufe unter Xvfb auf dem Linux-Host mit Test-INIs; kein Launcher-E2E, keine echte Hardware, kein Plattformfenster belegt. |
| 4. Versionsbildschirm: alle Texturversionen/Engine-Builds, aeltere HD-Version und zurueck, gecachte Pakete nicht erneut, `hd/audio`/`hd/videos` erhalten (130) | nicht gemessen | `reports/launcher/phase37-report.md:48-70` (9 HD-Versionen 1.0.3 bis 1.0.11, 5 Engine-Builds v0.0.75 bis v0.0.50, Delta-Zellen; HTML 5 Bilder, 9 Delta-Zellen; `tests/test_launcher_sicht.py` 6 Tests OK rc=0); `reports/launcher/phase35-report.md:84-92` (Downgrade nutzt Cache, `hd/audio`/`hd/videos` bytegleich); `reports/launcher/phase53-report.md:67-83` (Rollback erhaelt Saves/`hd/audio`/`hd/videos`/`scummvm.ini` bytegleich) | Teilbelege aus Screenshot-/Dump-/Fixture-Tests; E2E im frischen Ordner nicht gemessen. |
| 5. Textur-Update und Reparatur (131) | nicht gemessen | `reports/launcher/phase35-report.md:84-92` (Update 1.0.10 -> 1.0.11 laedt nur neuen Patch, `hd/audio`/`hd/videos` bytegleich); `reports/launcher/phase2-patch.md:60-76` (Patchkette, SHA256SUMS, Rollback bei Fehler); `reports/launcher/phase73-report.md:14-17` (263 passed; BYOD-Check schreibt `hd.json` ohne Extraktion/Upscaling) | Kein eigener E2E-Reparaturlauf belegt; nur Dienst-/Fixture-Tests. |
| 6. Engine-Update auf neueren Build ohne erneutes Laden der HD-Pakete, danach Engine-Rollback (132) | nicht gemessen | `reports/launcher/phase36-report.md:106-109` (v0.0.1 -> v0.0.2 genau 1 Anfrage, zweiter Lauf 0, Rollback 0, HD-Anfragen 0); `reports/launcher/phase55-report.md:59-76` und `:85-92` (4 passed: Cache-Wiederverwendung, HD-Dateien bytegleich/0 HD-Requests, gesperrte Datei stellt bytegleich wieder her) | Nur Service-/Fixture-Tests; E2E pro Plattform nicht gemessen. |
| 7. Launcher-Self-Update von aelterer Version ohne manuellen Download, Neustart mit neuer Versionsnummer; Fehlerfall falscher Hash und Rollback (133) | nicht gemessen | `reports/launcher/phase52-report.md:74-90` (echte Prozesskette mit echtem Helfer-Binary aus frischer Installation, falscher Hash, `--crash-at`, gesperrte Datei via `--simulate-locked`, zweiter Start raeumt Staging, keine erneuten Downloads); `reports/launcher/phase53-report.md:59-83` (6 passed, inkl. Hash-Mismatch und kaputtes ZIP) | E2E im frischen Ordner pro Plattform nicht gemessen; echtes Windows nicht gemessen (`reports/launcher/phase52-report.md:103-105`, `reports/launcher/phase53-report.md:96-99`). |
| 8. Optionaler Quellcode-Build aus lokalem Repo bzw. Remote-Ref, Dev-Build starten, offiziellen Build zurueckwaehlen, kein Auto-Update ueberschreibt Dev-Build (134) | nicht gemessen | `reports/launcher/phase74-report.md:63-97` und `:129-140` (6 self_build bestanden, Exit 0; Fixture-Build, Abbruch, Exit 7 laesst Installation bytegleich); `reports/launcher/phase74b-report.md:120-130` (11 bestanden, Exit 0); `reports/launcher/phase51-report.md:46-49` (`official_build=false` -> `DevBuild`, kein Self-Update) | Optionaler Teil: UI-Anbindung/Quellenauswahl offen (`reports/launcher/phase74b-report.md:108-112`), On-Demand-Toolchain/Screens nicht umgesetzt (`reports/launcher/phase74-report.md:157-162`), Rueckschaltung im Versionsbildschirm nicht verdrahtet (`reports/launcher/phase51-report.md:82-88`); E2E nicht gemessen. |
| 9. Bug-Report erzeugen, keine privaten Pfade im ZIP (135) | nicht gemessen | `reports/launcher/phase34-report.md:59-84` (Redaktion Benutzername/Home/Windows-Home/UNC; ZIP-End-to-End mit 0 Treffern; fehlende Quellen, Kuerzung, Binaerquelle uebersprungen); `reports/launcher/phase34-report.md:98-107` (80 passed; Logs-Seite Headless/Dump-Tree) | UI-Verdrahtung der Speichern-/Issue-Knoepfe offen (`reports/launcher/phase34-report.md:113-118`); E2E nicht gemessen. |
| 10. Full-Modus mit kleinem Testsatz/Fake-Pipeline oder echtem Lauf auf Testmaschine bis Abschluss (136) | nicht gemessen | `reports/launcher/phase62-report.md:31-48` (Vertragstest-Faelle Bridge/Events/Storno/Exit-Codes); `reports/launcher/phase63-report.md:23-36` (Fake-Helfer-Tests: Events, Abbruch, Vorflug, Argumentliste); `reports/launcher/phase74-report.md:131-135` (Suite enthaelt 8 `upscaler`, 6 `pipeline_components`); `reports/launcher/phase61-report.md:88-94` (Pipeline-Komponenten `unvollstaendig`); `reports/launcher/phase72-report.md:105-116` (ffmpeg-Spec `unvollstaendig`) | Kein Full-Lauf bis Abschluss belegt; Pflicht-Komponenten unvollstaendig, Bildschirm-Bruecke-Test nur Fake-Helfer. |
| 11. Videos/Musik soweit verfuegbar testen (137) | nicht gemessen | `reports/launcher/phase71-report.md:79-109` und `:138-145` (7 Videos-Integrationstests + 2 Unit-Tests; `tests/videos.rs` 7/7, `smoke` 4/4, `snapshots` 1/1; fuenf dump-tree-Laeufe 1280x800 Exit 0); `reports/launcher/phase72-report.md:67-96` und `:126-135` (5 Musik-Tests; 248 Tests bestanden, 0 fehlgeschlagen; dump-tree 1280x800 rc=0) | Echte archive.org-Antwort nicht neu abgerufen und GUI-Klick nicht ausgefuehrt (`reports/launcher/phase71-report.md:127-133`); echter Musik-Import mit vollstaendiger ffmpeg-Spec nicht gemessen (`reports/launcher/phase72-report.md:105-116`, `reports/launcher/doku82-report.md:100-101`). |

## Offene Messungen je Plattform (Phase-8.1-Build-Lauf)

| Plattform/Fenster | Stand | Beleg | Was im Phase-8.1-Build-Lauf noch gemessen werden muss |
|---|---|---|---|
| ubuntu | nicht gemessen | Kein Phasenbericht nennt `ubuntu`; die Testumgebung ist nur als Linux/Host/Slot-Worktree/Build-Slot beschrieben (`reports/launcher/phase73-report.md:13-14`, `reports/launcher/phase74b-report.md:132-136`, `reports/launcher/phase75-report.md:54-61`) | Frischer Ordner, nur Launcher-Paket, kein Python: E2E-Punkte 1-11 (`docs/LAUNCHER_PLAN.md:126-137`), Kommandos, Exit-Codes, Logs und Screenshots (`docs/LAUNCHER_PLAN.md:428-431`). |
| windows | nicht gemessen | `reports/launcher/phase52-report.md:103-105` (gesperrte laufende exe, `tasklist`-PID-Check, Selbstloeschung des Helfers nicht auf Windows gefahren); `reports/launcher/phase53-report.md:96-99` (Ersetzen der laufenden Windows-exe nicht auf Windows); `reports/launcher/doku82-report.md:100-102` (PE-Ausfuehrung, Windows/MSYS2/WSL nicht gemessen) | Frischer Ordner, nur Launcher-Paket, kein Python: E2E-Punkte 1-11, insbesondere Self-Update/Rollback mit gesperrter exe und Neustart; Exit-Codes, Logs, Screenshots (`docs/LAUNCHER_PLAN.md:126-137`, `:428-431`). |
| macos | nicht gemessen | Kein Phasenbericht nennt einen macOS-Lauf; Mach-O-Ausfuehrung nicht gemessen (`reports/launcher/doku82-report.md:100-102`); Workflow definiert `macos-arm64`, Runner-Lauf aber nicht gemessen (`reports/launcher/phase54-report.md:32-39`, `:114-124`) | Frischer Ordner, nur Launcher-Paket, kein Python: E2E-Punkte 1-11, inkl. Mach-O-Artefakt/Start; Exit-Codes, Logs, Screenshots (`docs/LAUNCHER_PLAN.md:126-137`, `:428-431`). |
| echte Hardware | nicht gemessen | Engine-Laeufe unter Xvfb (`reports/launcher/phase4-pruef.md:64-72`, `:89-98`); Host ohne System-Vulkan-ICD, SwiftShader per `VK_ICD_FILENAMES`/`LD_LIBRARY_PATH` (`reports/launcher/phase72-report.md:128-132`, `reports/launcher/phase74b-report.md:132-136`, `reports/launcher/phase75-report.md:60-61`) | E2E auf echter Hardware mit GPU/Vulkan, HD-/8-Bit-Umschaltung, Musik-/Video-Wiedergabe; Messwerte, Logs, Exit-Codes, Screenshots (`docs/LAUNCHER_PLAN.md:126-137`, `:428-431`). |

## Sichtpruefung an Kolja

Status: **offen**, nicht erledigt.

- Fruehe Screens/Themes: Sichtbilder und HTML vorbereitet, Sichtfreigabe durch
  Kolja ausstehend (`reports/launcher/phase1-screens.md:62-69`,
  `reports/launcher/phase1-theme.md:73`).
- ScummVM-HD-Tab: HTML `reports/launcher/phase4-pruef/index.html` fuer Kolja
  vorbereitet; naechster Schritt ist Koljas Sichtung und Push-Freigabe
  (`reports/launcher/phase4-pruef.md:154-165`).
- Sichtpruefung Task 4.4 war nicht Teil des GUI-Laufs und steht aus
  (`reports/launcher/phase4-hd-tab.md:68-72`).

## Was der Phase-8.1-Build-Lauf liefern muss

- Abnahme pro Plattform (ubuntu/windows/macos) und echte Hardware, soweit
  verfuegbar; alles andere bleibt "nicht gemessen"
  (`docs/LAUNCHER_PLAN.md:428-431`).
- Kommandos und Exit-Codes im Bericht, Screenshots, Logs
  (`docs/LAUNCHER_PLAN.md:431`).
- Sichtpruefung an Kolja abschliessen (`docs/LAUNCHER_PLAN.md:430`).
- Keine Aussage "laeuft auf allen Plattformen" ohne CI-Beleg
  (`docs/LAUNCHER_PLAN.md:138`).

## Build- und Merge-Verifikation (Phase 8.1 Build-Lane)

Stand: Branch `build/launcher-acceptance` auf `origin/main` `7a9297de`;
Commit `12d75b45` per `git cherry-pick` uebernommen (neuer Commit
`82516692`, nur `reports/launcher/acceptance.md`).

- Plattenplatz vor dem Build: `df -m /opt/data` = 4253 MB frei (>= 3000 MB).
- Sparse-Checkout um `LICENSES/` ergaenzt (`git sparse-checkout add LICENSES`)
  fuer den Font-Lizenztest.
- `./launcher/cargo.sh check`: rc=0, `Finished dev profile in 6.68s`.
- `./launcher/cargo.sh test` mit SwiftShader-ICD
  (`VK_ICD_FILENAMES=/opt/hermes/tools/chromium-1254/chrome-linux64/vk_swiftshader_icd.json`,
  `LD_LIBRARY_PATH=/opt/hermes/tools/chromium-1254/chrome-linux64`): rc=0,
  19 Testbinarys, insgesamt `268 passed; 0 failed`. Die Testzahl in den
  Tabellen oben (248 Tests in `reports/launcher/phase72-report.md:126`)
  bleibt unveraendert stehen.
- C++-Build `flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1`
  im konfigurierten `scummvm/fork/build-x11` des Haupt-Repos (der Slot-Worktree
  hat kein `build-x11`; der Branch aendert kein C++): rc=0, Ziel aktuell, keine
  Ausgabe.
- Zitat-Stichprobe gegen `df7e5c26` und die Berichtsdateien: `reports/launcher/`
  ist zwischen `df7e5c26` und `7a9297de` unveraendert (nur `acceptance.md`
  kommt hinzu); 111 `reports/launcher/<phase>.md`-Referenzen aufloesbar, 0
  tote Zeilen; `phase4-hd-settings.md:37` (Kommando, Exit 0/406 Tests in Zeile
  38), `phase4-hd-tab.md:35` (410 Tests), `phase72-report.md:126` (248 Tests),
  `phase52-report.md:67-70` (check rc=0, update_apply 11, bin 91,
  update_check 8) stimmen wortgleich.
- Plattform-/Hardware-Fenster und Sichtpruefung an Kolja bleiben wie oben
  `nicht gemessen` bzw. `offen`.
- Merge `git merge --no-ff` auf `main`, Push `main=origin`.
