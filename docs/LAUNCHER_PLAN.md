# COMI HD Launcher in Rune + ScummVM HD Settings Implementation Plan

> **For Hermes:** Use subagent-driven-development skill to implement this plan task-by-task. Planning only in this step; no implementation before Kolja approves this plan.

**Goal:** Ein eigenständiger COMI-HD-Launcher in Rune, der alle Installations-, Update-, Upscaler-, Video-, Musik- und Reparaturwege ohne Terminal abdeckt, plus ein schlanker Tab in den ScummVM-Spieleinstellungen für die HD-Schalter. Gestaltung im Monkey-Island-Stil, aber ausschließlich mit eigenen oder frei lizenzierten Assets.

**Architecture:** Der Rune-Launcher ist die einzige sichtbare Oberfläche für schwere Arbeit auf Desktop (Express-Installation, HD-Pakete, Full-Upscaling, Updates, Reparatur, Bug-Report). Die ScummVM-Engine bekommt in den Game Options einen Tab "COMI HD" mit Schaltern und Status, aber keine Netzwerk- oder Pipeline-Logik. Die bestehende Python-Pipeline bleibt genau eine Pipeline und wird über einen dokumentierten JSON-Zeilen-Helfer angesprochen. Android ist mittelfristig vorgesehen, wird aber in dieser Runde nur architektonisch vorbereitet, nicht gebaut.

**Tech Stack:** Rune (anomalyco/rune, MIT, Pre-Release) für die UI, Rust 2024 für Launcher-Logik, ScummVM-Fork in C++18/C++17 (ScummVM-Standard) mit eigenem GUI-Widget-System, Python 3 Pipeline als on-demand nachinstallierter Helfer auf Desktop, GitHub Actions CI, GitHub Releases, Python unittest, CxxTest, Rune headless Rendering/Snapshots.

**Stand:** 2026-12-15. Dieser Plan ist ein Entwurf zur Freigabe. Keine Datei außer diesem Plan wurde für die Umsetzung geändert.

---

## 1. Verbindliche Anforderungen

### 1.1 Launcher-Oberfläche und Gestaltung

- **Ein Download für Nutzer.** Windows x64, Linux x64, macOS arm64. Das Launcher-Paket enthält ausschließlich den Rune-Launcher. Das Manifest liegt als kleines Release-Asset und wird beim Start oder Update geladen. Engine, HD-Pakete, Pipeline, Werkzeuge, Modelle und ffmpeg werden erst bei Bedarf als separate Komponenten nachgeladen. Kein Installer, kein Admin, kein Python auf dem Nutzersystem nötig.
- **Self-Update des Launchers ist Pflicht.** Er prüft beim Start (abschaltbar) und per Knopf auf eine neue offizielle Version, lädt nur neue Launcher-Binary und den kleinen Update-Helfer on demand, prüft SHA-256, tauscht sich nach eigenem Beenden sicher aus und startet sich neu. Bei jedem Fehler bleibt die alte exe startfähig und wird wiederhergestellt. Der Nutzer muss nie manuell eine Release-Datei nachladen.
- **Rune als UI-Framework.** Rune-Repository auf einen exakten `dev`-Commit gepinnt, nicht auf einen beweglichen Branch. Maschinenlesbare Datei `launcher/RUNE_REV` und Workspace-Pin in `launcher/Cargo.toml`.
- **Monkey-Island-Stil.** Eigene Gestaltung: warme Pergament-, Rum-, Ozean- und Goldtöne, seemännische Ornamente, Kompassrose, Karten, Holz- und Seilrahmen, ggf. dezente Animation. Keine kopierten LucasArts- oder Disney-Assets, keine COMI-Schriftarten, keine gerippten Hintergründe im Launcher. Fonts nur mit OFL oder gleichwertig freier Lizenz inklusive Lizenzdatei. Wenn ein HD-Pack des Nutzers installiert ist, darf der Launcher dessen Raumvorschau lokal anzeigen, aber nie mitliefern.
- **Flüssigkeit.** Headless-Render und Elementbaum-Dump in Tests; alle Screens bei 60 Hz Zielbild ohne Layoutsprünge. Keine WebView, kein Electron.
- **Sprachfähigkeit.** Alle Strings in `launcher/src/i18n.rs` (oder gleichwertig), Englisch als Standard und Deutsch automatisch bei deutscher Systemsprache, manuell umschaltbar.
- **Bedienbarkeit.** Maus, Tastatur und Touch-taugliche Mindestgrößen; fokussierbare Buttons, klare Disabled-Zustände, sichtbarer Fokus; Kontrast geprüft.
- **Screens, mindestens:**
  1. Start/Übersicht mit Status (Spiel bereit, HD-Version, Engine-Version, Launcher-Version, Updates verfügbar) und primärem "Spielen".
  2. Einrichtungsassistent: Spielordner, Installationsordner, Modus (`express`, `full`, `bring-your-own`), Vorabprüfung.
  3. Versionen/Pakete: Tabs für HD-Texturversionen und Engine-Builds, jeweils alle veröffentlichten Versionen mit Datum, Release-Notes-Link, Größe, Delta-Upload, installierter Markierung und Knopf Installieren/Wechseln/Aktualisieren.
  4. HD-Pakete/Installation: Basisversion, Patchstand, angewendete Patches, Reparatur, Update.
  5. Upscaler/Full-Pipeline: alle Optionen, Fortschritt pro Schritt, Live-Log, Abbrechen, Wiederaufnehmen.
  6. Extras: 4K-Videos, CD-Musik, Bug-Report, Logs.
  7. Einstellungen: Sprache, Theme-Helligkeit falls sinnvoll, Speicherorte, Update-Kanal, offizielle Build-Erkennung.
  8. Quellcode-Build: lokaler Repo-Ordner oder Remote-Ref (main, Tag, Commit), Toolchain-Status, Fortschritt und Build-Log, Ergebnis als lokale Engine-Version installieren und später wieder auf offizielle Builds wechseln.
  9. Update-Dialog mit Release-Notes-Link und Rollback-Hinweis.
- **Fehlerzustände.** Jeder Fehler nennt Klartext, was passiert ist, was der Nutzer tun kann, und bietet einen passenden Knopf (Erneut versuchen, Reparieren, Release-Seite öffnen, Log ansehen). Kein nackter Stacktrace.

### 1.2 Spiel und Installation

- **Spielordner finden:** Ordnerauswahl, Erkennung üblicher Steam-/GOG-Pfade, Registry unter Windows. Validierung: `COMI.LA0`, `COMI.LA1`, `COMI.LA2`, `RESOURCE/`, `MUSIC`, `SOUND`, `VOXDISK1.BAT` (mindestens die Dateien, die der Fork tatsächlich braucht; Liste einmal zentral definieren und testen).
- **Keine Spieldaten im Launcher-Paket.** Fehlt das Spiel, erklärt der Launcher das und verlinkt zu Steam/GOG.
- **Installationsordner frei wählbar**, muss beschreibbar sein. Schreibtest vor Beginn. Portable Standard: alles im gewählten Ordner, Zustandsdatei `comi-hd-state.json` neben Engine und HD.
- **Engine einrichten:** `scummvm.ini` mit `[comi]`, `path`, `hd_path`, Renderer und sinnvollen Standardwerten erzeugen; bestehende Nutzerwerte erhalten.
- **Spiel starten:** Engine als Kindprozess starten, Prozess überwachen, Updates und Reparaturen blockieren solange das Spiel läuft. Prozessbaum sauber beenden.
- **Statusmodell:** Ein Zustandsfile mit `launcher_version`, `engine_version`, `engine_file_hashes`, `engine_channel`, `install_dir`, `game_dir`, `hd_version`, `hd_base_version`, `hd_patches`, `package_cache`, `videos` (Dateien/Version), `music` (Cue-Abdeckung), `last_check`, `official_build`. Atomar schreiben, Schema versionieren.
- **Spielpfad und HD-Pfad** sind auch in ScummVM selbst einstellbar; der Launcher liest und respektiert die Werte aus `scummvm.ini`, statt sie zu ignorieren.

### 1.3 Express-Installation und HD-Pakete

- Manifest als einzige Quelle für Basis- und Änderungspakete, mit Größe und **SHA-256 für jedes Paket**, nicht nur für Patches. Bestehende `scripts/assets_manifest.txt` und `scripts/patches_manifest.txt` werden weiterverwendet oder von einem Generator daraus erzeugt, nicht doppelt gepflegt. Neu hinzu kommt ein Versionskatalog, der alle `hd_assets_v*`-Releases und ihre Bausteine beschreibt.
- **Alle Texturversionen sehen und auswählen:** Der Launcher listet jede veröffentlichte HD-Texturversion (aktuell z. B. `hd_assets_v1.0.3` bis `hd_assets_v1.0.11`, künftige automatisch dazu) mit Release-Titel, Datum, Notes-Link, enthaltenen Bausteinen, Paketgröße und Markierung "installiert" oder "verfügbar". Zusätzlich zeigt jedes Release seine einzelnen Assets (z. B. `hd_assets_part1.zip`, `hd_textures_v1.0.5_objects_layers.zip`, `hd_patch_*.zip`, `comi-original-assets.zip`) mit Bausteinen und Verwendung; nicht für die Version nötige Assets werden als optional gekennzeichnet. Der Nutzer wählt eine Zielversion und sieht vor der Aktion, was aus dem lokalen Paket-Cache wiederverwendet wird und was geladen wird.
- **Versionsrezepte:** Für jede Version steht im Katalog ein von einem Generator gepflegtes Rezept, welche Basis- und Patch-Pakete diese Version ergeben (z. B. Basis 1.0.7 plus Kostüme/Fonts aus 1.0.4 plus Patchkette bis 1.0.11; ältere Versionen mit ihren damaligen Basisassets). Das Rezept wird beim Erstellen des Katalogs gegen die Release-Assets geprüft. Versionen, deren Dateien nicht vollständig über Release-Assets verfügbar sind, werden klar als "nicht vollständig verfügbar" gekennzeichnet und nicht als funktionierend angeboten.
- **Update und Versionswechsel ohne Volldownload:** Der Launcher vergleicht den installierten Stand mit dem Rezept der Zielversion. Fehlen nur Änderungspakete, werden nur diese geladen und angewendet. Bereits geladene Pakete liegen versioniert im Paket-Cache und werden bei erneutem Bedarf nicht nochmal geladen. Ein voller Basisdownload passiert nur, wenn kein Patchweg oder Cache-Treffer existiert, und der Launcher zeigt die Größe vorher an. Ein Versionswechsel sichert geänderte Dateien, lässt `hd/audio`, `hd/videos` und unbekannte Nutzerdateien unangetastet und rollt bei Fehler auf den vorherigen Stand zurück. Löschen von Dateien nur nach ausdrücklicher Bestätigung.
- Download mit Fortschritt, Resume, Retry, Größen- und Hashprüfung, Schreiben in `.part`, atomarem Umbenennen, Plattenplatzprüfung.
- Entpacken sicher: nur relative Pfade, keine `..`, keine absoluten Pfade, keine Symlinks, Größenlimits, Zielliste.
- Patch-Kette idempotent anwenden, Ergebnis in Zustandsfile und `hd/.patches` führen. Reihenfolge deterministisch.
- Basis-Bausteine: `backgrounds`, `objects`, `objects_layers`, `fonts`, `costumes`; getrennt behandeln, damit `--aktualisieren` nur Texturen holt. Videos und Musik getrennt.
- Packprüfung nach Installation: `hd.json` schreiben oder prüfen, Dateizählung, fehlende Bausteine melden, nicht still ein halbes HD starten.
- **Reparatur:** Prüfen, welche Bausteine/Patches/Engine-Dateien fehlen oder falsch sind, nur Fehlendes nachladen, Ergebnis anzeigen. Kein Löschen von Nutzerdaten ohne Bestätigung.
- **Bring-your-own:** Ordner mit eigenen HD-PNGs auswählen, Struktur prüfen, `hd.json` schreiben, optional gegen Pack-Manifest prüfen.

### 1.4 Full-Upscaler im Launcher

- **Nichts wird gebündelt.** Der Launcher enthält keine Python-Laufzeit, keine Werkzeuge und keine Modelle. Erst wenn der Nutzer Full-Upscaling startet, lädt der Launcher das passende Pipeline-Paket (Python-Laufzeit plus Pipeline-Code und nötige Pakete, als geprüftes Release-Asset) on demand nach. Fehlt nur eine Option oder ein Schritt (z. B. Alpha-Bleed mit Torch), wird genau diese Komponente nachinstalliert, nicht blind das ganze Set.
- **On-Demand-Komponenten einzeln:** Engine, HD-Basispakete, Patches, Pipeline-Paket, NUTcracker, RealESRGAN-NCNN-Vulkan, Alpha-Bleed-Modell/Torch, ffmpeg, Videos und Musik werden als getrennte Komponenten geführt. Jede Komponente hat Version, URL, Größe, SHA-256, Plattform, Lizenz und wird nur geladen, wenn die Funktion benutzt wird und sie lokal fehlt oder veraltet ist. Ablage im Launcher-Datenordner, nicht im Repo.
- **Konfiguration vollständig in der UI:** `mode`, `upscale.engine`, `upscale.model`, `scale`, `gpu`, `tile_size`, `backend` (`local`, optional versteckt `kaggle` mit Token-Eingabe), `alpha.filter`, `alpha.edge`, `keyfill`, `key_distance`, `key_transparent`, `repair_white`, Zielordner, Engine-Quelle. Kein YAML- oder config.yaml-Editieren nötig.
- **Pipeline bleibt eine Pipeline:** Rune startet einen Helfer, der `setup_wizard/pipeline.py` aufruft. Keine zweite Asset-Pipeline, keine neuen Einzelskripte, die ein Pack erzeugen können. Helferskripte nur intern.
- **JSON-Zeilen-Protokoll** zwischen Launcher und Helfer: `{"event":"step","id":"extract","status":"start|done|skipped|failed"}`, `{"event":"progress","done":123,"total":456,"unit":"files"}`, `{"event":"log","line":"..."}`, `{"event":"result","ok":true,"hd_dir":"..."}`, `{"event":"error","code":"...","message":"..."}`. Storno über Abbruchsignal oder Sentinel-Datei, kein `kill -9` als Standard.
- **Vorflug:** OS, Architektur, Vulkan/GPU, RAM, freier Platz (Rohdaten, Upscales, Modelle, HD-Pack), vorhandene Komponenten, Modus `full` nur anbieten, wenn Mindestanforderungen erfüllt; sonst klare Erklärung und Express anbieten.
- **Nur ein HD-Lauf pro Maschine** mit Lock-Datei. Zweiter Lauf wird abgelehnt oder wartet, nicht parallel gestartet.
- **Fortschritt, Log, Abbrechen, Wiederaufnehmen:** Schritte `detect`, `find_game`, `extract`, `upscale`, `alpha`, `deploy`, `manifest`, `packcheck`, `summary`. Teilergebnisse bleiben in Arbeitsordnern, Wiederaufnahme setzt am Schritt an.
- **Nach Lauf:** HD-Pack im Zielordner prüfen, Engine-Installation aktualisieren, Übersicht mit erzeugten Dateien und Fehlern zeigen.
- **Optional: Engine aus Quellcode im Launcher bauen (Dev- und Repo-Builds).** Nur Desktop. Quellen: lokaler Repo-Ordner (Checkout mit `build/build-all.sh`, auch dirty mit Warnung) oder Remote-Ref (main, Tag, Commit) als on demand geladener Source-Tarball. Vor dem Bau Commit-SHA, Ref und Abhängigkeiten anzeigen; Bau nur im Arbeitsordner, nichts am installierten offiziellen Stand ändern, bis der neue Build erfolgreich und geprüft ist. Toolchain-Prüfung und optionales On-Demand-Nachinstallieren: Linux/macOS Systempakete über vorhandenes `build/install-deps.sh` mit Elevation (pkexec/osascript, Passwortabfrage im Systemdialog), Windows MSYS2/MinGW oder WSL erkennen und portable Build-Komponente nur nach Bestätigung nachladen. Fortschritt und Live-Build-Log im Launcher, Abbrechen beendet nur eigene Prozesse. Ergebnis als lokale Engine-Version (`official_build=false`, Commit/Ref sichtbar) in die Installation übernehmen, optional parallel zum offiziellen Build vorhalten und im Versionsbildschirm umschalten. Solche Dev-/Repo-Builds updaten sich nie automatisch über offizielle Releases, sie zeigen nur den Hinweis auf Selbstbau oder offiziellen Wechsel. Kein Versprechen für Android.

### 1.5 Extras im Launcher

- **4K-Cutscenes:** Dateiliste von archive.org (`COMI_4k`) abrufen, Auswahl optional, Größe anzeigen, Resume, Ziel `hd/videos`, Dateinamen-Prüfung `<SAN>.mp4`, Status in State, einzeln nachladbar. Ohne Videos Hinweis, dass SD läuft.
- **CD-Musik:** OST-Ordner mit FLAC/MP3 auswählen oder Download-Link öffnen. Beim ersten Musik-Import wird die ffmpeg-Komponente on demand nachgeladen, dann `tools/music_map/convert_ost.py` aufrufen, WAVs nach `hd/audio`, Abdeckung der 125 Cues anzeigen, vorhandene Dateien nicht ungefragt überschreiben.
- **Logs:** `hd_state.log`, Pipeline-Log, ScummVM-Log im Launcher lesbar (Tail, Suche, Kopieren), Datei öffnen.
- **Bug-Report:** Systeminfo, Versionen, relevante Logs sammeln, Pfade und Benutzernamen redigieren, ZIP bauen, GitHub-Issue mit Template und vorausgefülltem Text öffnen. Keine Tokens, keine Spieldateien, keine privaten Pfade im Report.
- **Hilfe/Info:** Kurztexte was Express/Full/BYOD bedeuten, wo Saves liegen, wo Logs liegen, rechtliche Hinweise (GPL v3 Code, Spieldaten und HD-Assets nicht lizenziert).

### 1.6 Updates, Self-Update, Rollback

- **Release-Einheit:** Ein Release pro Build veröffentlicht getrennte Assets: Launcher-Binary, Engine-Paket pro Plattform, Pipeline-Paket pro Plattform und `release.json` mit `SHA256SUMS.txt`. Das Launcher-Asset selbst enthält nur den Launcher. HD-Pakete bleiben eigene Releases mit eigenem Manifest.
- **Prüfung:** GitHub Releases API oder `releases/latest`-Redirect als Rate-Limit schonender Erstweg, API als Fallback. Nur stabile Releases für Standard, optional Beta-Kanal.
- **Nur offizielle Builds updaten sich.** Repo-Checkout und dev/source Builds werden nicht durch offizielle Releases ersetzt, sie zeigen nur Hinweis mit Link und können im Launcher per Quellcode-Build optional neu gebaut, aktualisiert und gegen den offiziellen Build umgeschaltet werden.
- **Self-Update mit Helfer (Pflicht, auch aus frischer Installation):** Staging neben der Installation, Download mit Größenlimit, SHA-256 Pflicht, Paketvalidierung (erlaubte Dateien, keine Symlinks, kein Pfad-Ausbruch, Reservierte Namen), Lock, Backup pro Datei, Atomartiger Tausch, Rollback bei Fehler, Ergebnisdatei, die beim nächsten Start gelesen wird. Der Update-Helfer ist eine kleine On-Demand-Komponente und nicht im Launcher-Paket. Im Ausgangszustand existiert nur die alte Launcher-exe; sie lädt Helper und neue Binary, prüft beide, beendet sich, der Helper tauscht aus und startet die neue Version. Scheitert irgendetwas, startet die alte Version weiter und der Fehler wird angezeigt.
- **Windows-Dateilock:** Ersetzen der laufenden exe über externen Helfer oder Rename-Trick; Linux/macOS analog mit Re-Exec.
- **Engine-Build-Katalog und gezieltes Engine-Update:** Der Launcher listet alle veröffentlichten Engine-Builds (`v0.0.x`) mit Datum, Notes-Link, Plattform und installerbarer Markierung. Ein Engine-Update lädt nur die Engine-Komponenten, die sich gegenüber der installierten Version geändert haben (Binary, Startdateien, nötige DLLs), nie die HD-Pakete. Ein Paket trägt dafür ein Manifest mit Hash je Datei; gleiche Dateien werden aus der Installation oder dem Cache übernommen und nicht erneut geladen. Der Nutzer kann eine andere installerbare Engine-Version wählen, zurückrollen oder auf "neueste stabile" aktualisieren; Engine-Wechsel und HD-Paketstand bleiben unabhängig voneinander.
- **Rollback:** mindestens eine vorherige stabile Engine+Launcher-Kombination und eine vorherige Engine-Version wiederherstellbar, Dateien des Nutzers (Saves, eigene HD-Patches, eigene Videos/Musik) bleiben. HD-Versionswechsel läuft über Rezepte, Cache und Backup; echte Reverse-Patches gibt es nur, wo sie veröffentlicht sind, sonst wird der nötige Paketweg vorher mit Größe angezeigt. Bestätigung vor jedem Löschen von Nutzerdaten.
- **HD-Update:** Texturen aktualisieren über Patch-Kette, Base-Packs nur bei neuem Schnitt oder Versionswechsel; Zustand, `hd_version` und `.patches` korrekt fortschreiben. Schon geladene Pakete aus dem Cache nicht erneut herunterladen.
- **Checksummen:** SHA-256 verpflichtend; fehlt sie, Abbruch mit Meldung, kein "weiter ohne Prüfung".

### 1.7 ScummVM-Einstellungen

- **Neuer Tab "COMI HD" in `EditGameDialog`**, nur sichtbar für `gameid == "comi"` (auch `comi-de`/andere Domains mit gleicher Engine prüfen).
- **Schalter und Felder im Tab:**
  - Checkbox `hd_enabled` (Config-Key, Default `true`, HD-Modus an/aus).
  - Checkbox `hq_music` (CD-Musik an/aus, ersetzt das derzeit hart auf `true` gesetzte `_hqMusic`).
  - Pfadfeld `hd_path` mit "Durchsuchen"-Knopf, Standard ist bisherige Auflösung (Domain, `comi`, `comi-de`, Geschwisterordner `hd`). Klartext-Hinweis, wo HD-Pakete erwartet werden.
  - Statuszeile (read-only): HD-Paket gefunden?, `hd.json` Version, Hintergründe/Objekte/Kostüme grob gezählt oder "kein HD-Paket".
  - Knopf "Check HD Pack" lokal: prüft `hd.json` und Basisordner, zeigt Ergebnis in einem Hinweisdialog, kein Netzwerk.
  - Optional Knopf "HD-Ordner öffnen" über vorhandenes File-Browser-API, nur wenn sauber umsetzbar.
- **Keine Netzwerk-Downloads, kein Updater, kein Pipeline-Aufruf in ScummVM.** Downloads, Updates und Upscaler bleiben im Rune-Launcher. Damit kein Konflikt mit ScummVMs verbotenen `system()`-Aufrufen und kein doppelter Updater.
- **Engine-Verhalten:**
  - `hd_enabled=false` überspringt HD-Laden vollständig, startet 8-Bit-Rendering, keine HD-Fehlerlogs.
  - `hd_enabled=true` und kein `hd_path` oder Ordner fehlt: klare Warnung im Log und Start in 8-Bit, kein Crash.
  - `hq_music=false` spielt Originalmusik; `true` nutzt `hd/audio` wie bisher.
  - Bestehende `getenv`-Test-Schalter bleiben unverändert, werden nicht zu UI-Schaltern umgebaut.
- **GUI-Integration:** neue Widgets in `gui/editgamedialog.cpp`/`.h` mit eigenen Kommandos, Layouts in den Theme-Dateien unter `gui/themes/`, damit kein Layout-Fehler bei niedriger/hoher Auflösung. Keine tiefen Änderungen an `gui/options.cpp` außer nötig.
- **Persistenz:** Werte in `scummvm.ini` unter der jeweiligen Domain, Defaults in `ScummMetaEngine::registerDefaultSettings` oder `ScummEngine`-Init, damit auch Kommandozeilenstart ohne GUI dieselben Defaults hat.

### 1.8 Tests und Belege

- **Rune Unit/Integration:** `cargo test` für Manifest, State, Download/Hashing, Patch-Kette, Pfadlogik, Game-Erkennung, On-Demand-Komponenten, Versions- und Rezeptauflösung, Delta-Berechnung, Cache-Wiederverwendung, Engine-Dateihashes, Update-Validierung, Bug-Report-Redaktion.
- **Rune Headless-UI-Tests:** Jeder Screen rendert ohne Fehler bei mindestens 1280x800 und 390x844 (Mobile-Größe), Elementbaum enthält erwartete Labels/Buttons, Snapshots in `launcher/tests/snapshots/` mit Pixel-Toleranz. Kopfzeilen-Themes laden alle Fonts.
- **Vertrags-Tests Launcher/Python:** `tests/test_launcher_contract.py` startet die Bridge mit Fake-Helfer und prüft JSON-Zeilen, Fortschritt, Storno, Fehlercodes, dass `pipeline.py` nur einmal existiert, und dass keine Shell-Aufrufe mit Nutzereingaben gebaut werden.
- **Fake-HTTP-Integration:** lokaler Server liefert Manifeste, Zips, absichtlich falsche SHA-256, zu großes Zip, Pfad-Ausbruch-Zip, abgebrochene Downloads; Launcher muss jeweils korrekt abbrechen und Zustand sauber lassen. Zusätzlich prüft ein Test, dass der Express-Weg weder Pipeline-Paket noch ffmpeg anfordert, der Musik-Knopf nur ffmpeg zieht und der Full-Knopf nur die Pipeline-Komponenten zieht.
- **Launcher-Self-Update-Test:** Eine frische Installation mit nur der alten Launcher-exe führt das Self-Update gegen einen Fixture-Server aus: Helper und neue Binary werden geladen und geprüft, der Tausch passiert nach Beenden, Neustart zeigt die neue Version. Fehlerfälle (falscher Hash, gesperrte exe, Abbruch mitten im Tausch) lassen die alte Version startfähig und bytegleich zurück; zweiter Lauf lädt nichts erneut.
- **Self-Build-Tests:** Bau aus lokalem Fixture-Repo-Ordner und aus Remote-Tarball mit gepinntem Commit; Ref/Commit wird im Ergebnis angezeigt; fehlende Toolchain zeigt klaren Status und (mit Zustimmung) On-Demand-Installationsweg; Build-Fehler lässt installierten offiziellen Build unangetastet; Abbruch beendet nur eigene Prozesse; Dev-Build zeigt `official_build=false`, lehnt automatisches Self-Update ab und lässt sich im Versionsbildschirm gegen den offiziellen Build zurückschalten. Test prüft, dass Launcher-Release-Asset weder Quelle noch Toolchain enthält.
- **Versions- und Delta-Tests:** Katalog zeigt alle Fixture-HD-Releases vollständig an. Rezept für jede Version wird geprüft; fehlende Assets werden als nicht verfügbar markiert. Update von 1.0.10 auf 1.0.11 lädt nur den 1.0.11-Patch (Fixture-Größe), nicht das Basis- oder Kostüm-Paket. Wechsel auf eine ältere Version lädt nur den nötigen Weg und nutzt gecachte Pakete wieder. Engine-Update lädt nur geänderte Engine-Dateien, keine HD-Dateien; unveränderte DLL bleibt unangetastet. Ein abgebrochener Versionswechsel stellt den vorherigen HD- und Engine-Stand wieder her.
- **ScummVM CxxTest:** Tests für `hd_enabled`-Default, `hd_path`-Auflösung (Domain vor `comi` vor Geschwisterordner), `hd_enabled=false` liefert keinen HD-Pfad/Status, fehlende Dateien erzeugen Warnung statt Crash, `hq_music` Default. Testdatei unter `test/engines/scumm/*.h`, Eintrag in `test/module.mk`, Lauf `make test`.
- **ScummVM GUI-Test:** Dialog mit `comi`-Domain öffnen und Werte setzen/speichern/neu laden; `gui/dump-all-dialogs` oder Screenshot mit Testdaten prüfen, dass Tab vorhanden und für andere Engines nicht sichtbar ist. Sichtprüfung als gesammelte HTML an Kolja, bevor GUI-Änderungen committet werden.
- **Build/CI:** Linux-, macOS-, Windows-Jobs bauen Launcher, führen Unit- und Headless-Tests aus. ScummVM-CI baut weiter Matrix und `make test`; neuer GUI-Tab bricht keine anderen Engines.
- **End-to-End-Abnahme pro Plattform:** Frischer Ordner, nur Launcher-Paket, kein Python:
  1. Spielordner wählen, Validierung;
  2. Express-Installation inkl. Download, SHA, Entpacken, Patchkette, `hd.json`;
  3. Spiel starten, HD im Bild sichtbar, Schalter in ScummVM auf aus -> 8-Bit, wieder an -> HD;
  4. Versionsbildschirm öffnen: alle Texturversionen und Engine-Builds sichtbar; eine ältere HD-Version wählen und zurückwechseln, dabei prüfen, dass gecachte Pakete nicht erneut geladen werden und `hd/audio` sowie `hd/videos` erhalten bleiben;
  5. Textur-Update und Reparatur;
  6. Engine-Update auf einen neueren Build ohne erneutes Laden der HD-Pakete, danach Engine-Rollback;
  7. Launcher-Self-Update von einer älteren Version ohne manuellen Download: Launcher lädt Helper und neue Binary, ersetzt sich selbst, startet neu mit neuer Versionsnummer; danach Fehlerfall mit falschem Hash und Rollback;
  8. Optionaler Quellcode-Build aus lokalem Repo bzw. Remote-Ref, Ergebnis als Dev-Build starten, offiziellen Build zurückwählen und prüfen, dass kein Auto-Update den Dev-Build überschreibt;
  9. Bug-Report erzeugen, keine privaten Pfade im ZIP;
  10. Full-Modus mit kleinem Testsatz/Fake-Pipeline oder echtem Lauf auf Testmaschine bis Abschluss;
  11. Videos/Musik soweit verfügbar testen.
- **Ehrliche Kennzeichnung:** Was nicht auf echter Hardware getestet wurde, wird als "nicht gemessen" gekennzeichnet. Keine Aussage "läuft auf allen Plattformen" ohne CI-Beleg.

### 1.9 Release, CI, Rechtliches

- Release-Workflow erzeugt bei Tag automatisch: Pakete pro Plattform, `SHA256SUMS.txt`, `release.json`, Release-Notes und den Versionskatalog (`hd_versions.json` mit allen HD-Releases und Rezepten). Kein manuelles Release.
- Ein CI-Prüflauf vergleicht den Katalog mit den tatsächlich vorhandenen GitHub-Releases und schlägt fehl, wenn ein neues `hd_assets_*`-Release oder Engine-Release fehlt oder ein Rezept auf ein fehlendes Asset zeigt.
- Launcher-Build in CI für Windows/Linux/macOS. Android-Build später, Code so strukturieren, dass UI und Kern ohne Desktop-only APIs laufen.
- Assets-Release-Pipeline bleibt `scripts/release_patch.sh` plus Manifest; Launcher darf keine Assets neu bauen oder abweichend behandeln. Der Katalog-Generator ergänzt die Rezepte, ohne Dateien umzubenennen oder doppelt zu pflegen.
- Nur GPL-v3-kompatibler Code und Assets im Repo. Rune ist MIT, Fonts OFL, Tools/Modelle Lizenzangaben im Manifest. Keine Spielkunst im Launcher ohne Nutzerdaten.
- macOS-Notarisierung und Windows-Code-Signing sind nicht automatisch vorhanden. Entweder Schlüssel/Identitäten von Kolja oder ehrliche SmartScreen-/Gatekeeper-Hinweise in Release Notes und UI.

### 1.10 Nicht-Ziele dieser Runde

- Kein Android-Build der Engine und kein Android-Launcher-Binary. Nur Architektur, die Android später nicht blockiert.
- Kein lokaler Full-Upscaler auf Android/iOS.
- Keine ScummVM-Netzwerkfunktionen im neuen Tab, keine Downloads im ScummVM-GUI.
- Keine Änderung an der bestehenden Pflicht, dass Änderungspakete nie einen Volldownload ersetzen.
- Keine copyrighted Monkey-Island-Dateien im Repo.

---

## 2. Architektur und Datenfluss

```
Rune Launcher (Rust)
  ├─ services/manifest      liest release.json + HD-Manifest
  ├─ services/state         comi-hd-state.json
  ├─ services/download      Resume, SHA-256, .part, Limits
  ├─ services/archive       sichere ZIP-/tar.gz-Extraktion
  ├─ services/game          Spieldateien erkennen und prüfen
  ├─ services/engine        scummvm.ini lesen/schreiben, Engine starten
  ├─ services/pipeline      startet Helfer, liest JSON-Zeilen, loggt
  ├─ services/components    On-Demand-Komponenten: Bedarf, Cache, Versionen
  ├─ services/catalog       HD-Versionskatalog, Rezepte, Delta-Berechnung, Cache-Treffer
  ├─ services/engine_versions Engine-Build-Katalog und dateiweises Update
  ├─ services/updater       Prüfung, Staging, Helfer-Vertrag
  └─ services/report        Logs redigieren, ZIP, Issue-URL

Helfer (Desktop) = on demand geladenes Pipeline-Paket (Python-Laufzeit + Pipeline-Code + setup_wizard/bridge.py) -> setup_wizard/pipeline.py
Engine = ScummVM-Fork C++ mit HD-Tab in EditGameDialog
```

- **Eine Pipeline:** `setup_wizard/pipeline.py` bleibt der einzige Erzeugerweg für HD-Packs. Der Launcher startet ihn nur und zeigt Ereignisse an. `setup.sh` und `scripts/install.sh` bleiben Übergangs-Wrapper oder werden als deprecated markiert, nicht parallel weiterentwickelt.
- **Kommunikation:** JSON-Zeilen über stdout/stderr, stabile Event-Typen und Fehlercodes. Die Bridge kennt den Installationsordner und den Zielordner als Argumente, nicht über globalen Zustand.
- **Zustandsdatei:** Eine Datei im Installationsordner, von Launcher geschrieben, von ScummVM nur über `hd.json` und `scummvm.ini` gelesen.
- **Sicherheit:** Kein Shell-Aufruf mit Nutzertexten, nur argv-Listen an gepinnte Binaries. Alle Downloads mit Zwangs-SHA-256. Alle Entpacker mit Pfad-/Symlink-/Größenprüfung.
- **Updates:** `release.json` wird von CI erzeugt und über ein GitHub Release veröffentlicht. Launcher nutzt GitHub-API `digest` oder die `SHA256SUMS.txt` des Releases, prüft aber immer selbst.
- **On-Demand-Regel:** Das Launcher-Release-Asset enthält ausschließlich den Launcher. Jede weitere Datei ist eine Komponente im Manifest und wird beim ersten Bedarf installiert, nur wenn lokal nicht vorhanden oder veraltet. Vor jedem Download zeigt der Launcher Größe, Grund und Ziel; danach wird versioniert gecacht. Ohne Netz funktioniert alles, was schon installiert ist; fehlende Funktionen nennen die benötigte Komponente und bieten Retry.

---

## 3. Voraussichtlich betroffene Dateien

### Neu: Launcher (`launcher/`)

- `launcher/Cargo.toml` (Workspace, Rune-Pin, `[patch.crates-io]` laut Rune-README)
- `launcher/rust-toolchain.toml`
- `launcher/RUNE_REV`
- entfallen (Rune-CLI-Konventionen werden heute über `launcher/RUNE_REV` und `launcher/Cargo.toml` geführt)
  - Status 2026-12-18: Pfadangabe entfallen; heute `launcher/RUNE_REV` und `launcher/Cargo.toml` (Liste: `ls launcher`).
- `launcher/src/main.rs`, `launcher/src/app.rs`, `launcher/src/theme.rs`, `launcher/src/i18n.rs`
- entfallen: Screen-Einzeldateien (home, setup, versions, packs, upscaler, extras, build, settings, update)
  - Status 2026-12-18: entfallen; heute `launcher/src/screens.rs` (Liste: `ls launcher/src`).
- `launcher/src/services/{manifest,state,download,archive,game,engine,engine_versions,catalog,build,pipeline,updater,report,music,videos}.rs`
- `launcher/src/platform/mod.rs` für kleine native Shims (weitere Plattform-Einzeldateien entfallen)
  - Status 2026-12-18: Plattform-Einzeldateien entfallen; heute `launcher/src/platform/mod.rs` (Liste: `ls launcher/src/platform`).
- `launcher/assets/fonts/` plus Lizenzdateien, `launcher/assets/art/` mit eigenen SVG/PNG
- `launcher/tests/` Unit- und Integrationstests, `launcher/tests/snapshots/`

### Neu: Pipeline-Bridge und Komponenten

- `setup_wizard/bridge.py` (JSON-Zeilen-Protokoll, ruft `pipeline.run`)
- `setup_wizard/components.py` oder `pipeline_components.json` (gepinnte URLs, Größe, SHA-256, Plattform, Lizenz)
- `scripts/generate_release_catalog.py` und erzeugter `release_catalog.json` / `hd_versions.json` (alle HD-Release-Versionen, Rezepte, Bausteine, Größen, Hashes)
- `tests/test_launcher_contract.py`
- `tests/test_release_catalog.py` (Katalog gegen Fixture-Releases und Rezeptvollständigkeit)
- `scripts/fetch_upscaler.sh` wird auf die zentrale Komponentenquelle umgestellt oder als interner Aufruf markiert
- `model`-Download für `RealESRGAN_x4plus_anime_6B.pth` in die Komponentenliste aufnehmen, nicht mehr undokumentiert lassen
  - Status 2026-12-18: erledigt; `setup_wizard/pipeline_components.json` Eintrag `alpha-bleed-model` ist belegt (`url`, `bytes`, `sha256`, `license`, `status` `vollstaendig`). Der Wizard-Schritt `step_models` in `setup_wizard/pipeline.py` holt fehlende Gewichte nach `models/` und prueft Groesse und sha256. Die bestehenden Pfad-Overrides `COMI_MODEL_PATH` und `COMI_MODELS_DIR` (siehe `docs/TEXTURE_MASK_PIPELINE.md:185`) gelten fuer das Entwicklerwerkzeug `scripts/upscale_esrgan.py`.
  - Status 2026-12-18 (Fortsetzung): Der Wizard-Schritt `step_versions` (`setup_wizard/pipeline.py:422-485`, in `PIPELINE_STEPS` bei Zeile 1096) liest `hd_versions.json` und die installierte Version aus `hd.json` bzw. `.patches`, meldet installierte/verfuegbare vollstaendige HD-Texturversion und Update-Kennung ohne Netz und schreibt Platzhalter- oder veraltete Versionen atomar in `hd.json` nach. `step_packcheck` gibt die erkannte Version an `scripts/pack_manifest.py` weiter und schreibt `hd.json` atomar. Videos bleiben unangetastet (Lane #32).
  - Status 2026-12-18 (Fortsetzung 2): Der Wizard-Schritt `step_music` (`setup_wizard/pipeline.py:799-969`, in `PIPELINE_STEPS` bei Zeile 1101) liest `tools/music_map/hq_music_map.json` (125 Cues), zaehlt bestehende `hd/audio/*.wav` und konvertiert einen in `music.ost_dir` konfigurierten OST-Ordner lokal ueber `tools/music_map/convert_ost.py`; vorhandene WAVs bleiben unangetastet. Ohne OST-Ordner, ffmpeg oder passende Quellen gibt es klare Warnungen und keinen Download. `setup_wizard/config.py:46,177-178` und `setup_wizard/config.yaml:62-67` fuehren `music.enabled`/`music.ost_dir`.
  - Status 2026-12-18 (Fortsetzung 3): Bestandsaufnahme Issue #40 ohne Videopfad vollstaendig (Tabelle in `reports/konform/issue40/wizard_teil4.md`): HD-Textur, Musik und Versionierung sind abgedeckt, kein weiterer Wizard-Umbau noetig; Videos bleiben ausdruecklich Lane #32. Unveraendert 21 `getenv` in `scummvm/fork/engines/scumm/gfx.cpp`, 0 in `setup_wizard/` und `launcher/src/`.
  - Status 2026-12-18 (Fortsetzung 4, Issue #32): Der Wizard-Schritt `step_videos` (`setup_wizard/pipeline.py:786-986`, in `PIPELINE_STEPS` nach `step_upscale`) erkennt vorhandene `<hd_path>/videos/<SAN>.mp4`, ignoriert `.ia.mp4`-Derivate, holt fehlende Videos ueber den bestehenden `hole_videos`-Schritt in `scripts/install.sh` (`--holen --ziel`; Trockenlauf ohne Netz ueber `dry_run=True` zeigt nur Stand und Befehl) und prueft `ffmpeg` aus `PATH` oder `[comi] ffmpeg_path` in `scummvm.ini`; ohne ffmpeg warnt er vor dem stillen 8-Bit-Rueckfall (`smush_player.cpp:1307`). Keine neuen `getenv`-Schalter, kein zweiter Download-Weg.

### Geändert: ScummVM-Fork (`scummvm/fork/`)

- `engines/scumm/scumm.cpp` (hd_enabled, hq_music aus Config)
- `engines/scumm/metaengine.cpp` (Default-Settings für comi)
- `engines/scumm/hd_settings.h/.cpp` (neu, testbare Auflösung von Pfad/Status/Toggles)
- `engines/scumm/module.mk` (falls neue Datei nötig)
- `engines/scumm/imuse_digi/...` (hq_music-Lesepfad, konkrete Datei im Task prüfen)
- `gui/editgamedialog.cpp`, `gui/editgamedialog.h` (Tab, Widgets, Kommandos)
- `gui/themes/default/*.stx` oder zuständige Theme-Dateien (Layouts)
- `test/engines/scumm/hd_settings.h` und `test/module.mk` (CxxTest)
- ggf. `engines/scumm/hd_asset_manager.cpp/.h` für Status/Validierung

### Geändert: CI, Doku, Release

- `.github/workflows/build.yml` (Launcher-Jobs, Tests, Release-Job)
- neues `.github/workflows/launcher-release.yml`, falls getrennte Workflow-Datei sauberer
- `docs/LAUNCHER.md`, `docs/RELEASE-PROCESS.md`, `README.md`
- `scripts/release_patch.sh` nur anfassen, wenn Manifest-Erzeugung angepasst werden muss
- `scripts/generate_release_catalog.py` (neu, erzeugt den Versionskatalog aus GitHub-Releases und Rezepten)
- `projects/comi-hd/` Projektnotizen nach Abschluss

---

## 4. Arbeitsplan in Phasen und Tasks

Jeder Task endet mit Test und Commit unter der echten GitHub-Identität (`harrytyp <125975248+harrytyp@users.noreply.github.com>`). Kein Push ohne Koljas Sichtfreigabe bei sichtbaren UI-Änderungen.

### Phase 0: Rune-Grundlage und Plattform-Spike

**Ziel:** Beweisen, dass Rune auf allen drei Desktop-Zielen baut, headless rendert und die benötigten nativen Fähigkeiten hat, bevor Produktcode entsteht.

- **Task 0.1: Rust-Toolchain und Rune-Pin dokumentieren**
  - Dateien: `launcher/RUNE_REV`, `launcher/rust-toolchain.toml`, `launcher/Cargo.toml`
  - Vorgehen: Rust stable installieren/ci-mäßig nutzen, Rune `dev`-Commit pinnen (Startwert `10bb7a6ce9b1091a23865652ffe6fefdb19ce8fd`, bei Umsetzung den neuesten dev-Commit prüfen und dokumentieren), `[patch.crates-io]` exakt wie Rune-README verlangt.
  - Test: `cargo metadata --manifest-path launcher/Cargo.toml` exit 0; `cargo check --manifest-path launcher/Cargo.toml`.
- **Task 0.2: Hello-Window und Headless-Render**
  - Dateien: `launcher/src/main.rs`, `launcher/tests/smoke.rs`
  - Vorgehen: Rune-Projekt aus `examples/hello` minimal aufsetzen, CLI-Flags `--selftest`, `--headless --page <id> --size WxH --out <png>`, Elementbaum-Dump.
  - Test: `cargo run --manifest-path launcher/Cargo.toml -- --selftest` exit 0; Headless-PNG entsteht, Datei > 0 Bytes, `file` erkennt PNG.
- **Task 0.3: Plattform-Fähigkeiten prüfen**
  - Dateien: Notiz `docs/LAUNCHER.md` Abschnitt "Plattform-Spike"
  - Prüfen: Ordnerdialog, Prozessstart und Prozessbaum-Beendigung, Tray (optional), Datei-URL öffnen, Benachrichtigungen, Pfadauflösung, Fenstericon, Installation in beschreibbaren Ordner. Für fehlende Fähigkeiten kleinen Platform-Shim planen.
  - Test: Mini-Programm startet `echo`-artigen Helfer ohne Shell, liest exit code; unter Windows Prozessbaum beenden; Linux/macOS analog. Wenn eine Fähigkeit in Rune fehlt, wird das im Plan als Shim-Task ergänzt, nicht ignoriert.
- **Task 0.4: CI-Spike**
  - Dateien: `.github/workflows/build.yml` (Launcher-Job zunächst nur `cargo check`/`--selftest`)
  - Test: CI-Jobs grün auf ubuntu-22.04, macos-latest, windows-latest; Job-Dauern notieren. Rune-Build-Abhängigkeiten aus Rune-Installationsdoku in Workflow übernehmen.

### Phase 1: Theme, Screens und Headless-Snapshot-Tests

**Ziel:** Die sichtbare Oberfläche steht als Gerüst im Monkey-Island-Stil, ohne echte Downloads.

- **Task 1.1: Design-Tokens und Original-Assets**
  - Dateien: `launcher/src/theme.rs`, `launcher/assets/art/*`, `launcher/assets/fonts/*` plus `LICENSES/`
  - Vorgehen: Farbpalette (tiefes Ozeanblau, warmes Pergament, Messing/Gold, Rum-Braun, Tropengrün), Typografie (zwei freie Fonts, OFL), eigene SVG-Ornamente: Kompassrose, Karte, Seilrahmen, Papagei/Welle nur als eigene Zeichnungen, keine kopierten Spielmarken. Button-, Karten-, Fortschritts-, Dialog- und Tab-Styles zentral.
  - Test: `cargo test theme_contrast` prüft WCAG-AA-Kontrast für Text/Hintergrund; Test lädt alle Fonts und schlägt bei fehlender Lizenzdatei fehl.
- **Task 1.2: App-Shell und Navigation**
  - Dateien: `launcher/src/app.rs`, entfallen: Screen-Einzeldateien (home, settings)
  - Status 2026-12-18: entfallen; heute `launcher/src/screens.rs` (Liste: `ls launcher/src`).
  - Vorgehen: Fensterrahmen mit eigenem Look, Navigation zwischen Home, Setup, Pakete, Upscaler, Extras, Einstellungen, Update, Zurück-Verhalten, Fenstergröße merken. State-Halter für Demo-/Echtzustand.
  - Test: `--headless --page home` und `settings` rendern ohne Fehler; Elementbaum enthält Navigation und "Spielen"-Button; Snapshot-Test mit Toleranz.
- **Task 1.3: Setup-, Paket-, Upscaler-, Extras-Screens als Zustandsvarianten**
  - Dateien: entfallen (Screens setup, packs, upscaler, extras, update)
  - Status 2026-12-18: entfallen; heute `launcher/src/screens.rs` (Liste: `ls launcher/src`).
  - Vorgehen: Jeder Screen mit mindestens den Zuständen leer, läuft, Fehler, erfolgreich, deaktiviert; responsive Layouts für 1280x800 und 390x844; Logfenster scrollbar, Fortschrittsbalken mit Schrittliste.
  - Test: Headless-Render aller Screens/Zustände, Dump prüft Labels/Buttons/Disabled, Snapshot-Pixeltoleranz; ein Test bricht bei überlappenden Elementen oder abgeschnittenem Text (Element-Bounds).
- **Task 1.4: Sichtprüfung an Kolja**
  - Dateien: HTML-Sichtprüfung (Pfad entfallen; heute `reports/sicht/`) nach Projektregel `visual-review-html.md`
  - Status 2026-12-18: Pfadangabe entfallen; heutige Sichtbelege unter `reports/sicht/` und `reports/launcher/`.
  - Test/Abnahme: Screenshots aller Hauptscreens in voller Auflösung als gesammelte HTML, Original-Assets und Fonts genannt; Freigabe durch Kolja vor weiterem UI-Commit.

### Phase 2: Kernservices, Manifest, Download, State, Patchkette

**Ziel:** Alle lokalen Datenoperationen ohne UI und ohne Netzwerk laufen und sind testbar.

- **Task 2.1: Manifest- und State-Typen**
  - Dateien: `launcher/src/services/manifest.rs`, `state.rs`, Testfixtures entfallen
  - Status 2026-12-18: Testfixture-Pfad entfallen; heute `launcher/tests/` ohne Fixture-Unterordner (Liste: `ls launcher/tests`).
  - Vorgehen: Schemas definieren: `release.json` (Launcher, Engine je Plattform, Version, URL, Größe, SHA-256), `hd_packages.json` (Basis- und Patch-Pakete, Bausteine, Größe, SHA-256), `comi-hd-state.json`. Versionierte Deserialisierung, unbekannte Felder tolerieren, Pflichtfelder ablehnen.
  - Test: Unit-Tests für gültige/fehlende/kaputte Manifeste, atomares Schreiben von State (tmp + rename), Erhalt unbekannter Nutzerfelder nicht nötig, aber klare Fehlermeldungen.
- **Task 2.2: Sichere Archive und Pfade**
  - Dateien: `launcher/src/services/archive.rs`, `launcher/src/services/lock.rs`
  - Vorgehen: ZIP- und tar.gz-Entpacker mit Größenlimits, relativen Pfaden, Ablehnung von `..`, absoluten Pfaden, Symlinks, doppelten Einträgen, reservierten Namen; Lock-Datei mit Stale-Erkennung.
  - Test: Böswillige Test-Zips (Pfadausbruch, Symlink, Bombe/zu groß, doppelter Eintrag) werden abgelehnt und hinterlassen kein Ziel; guter Zip entpackt; zweiter Lock-Erwerb schlägt fehl.
- **Task 2.3: Download mit Hash, Resume, Retry**
  - Dateien: `launcher/src/services/download.rs`
  - Vorgehen: HTTP-Client mit Redirect, User-Agent, Timeout, Content-Length, Resume/Range nur wenn geprüft, `.part`, SHA-256 streaming, atomarer Move, Fortschritts-Callbacks, Abbruch.
  - Test: lokaler HTTP-Testserver: Erfolg, falsche Größe, falscher Hash, Abbruch mitten im Download, Resume, Retry nach 500, zu große Antwort. Kein Ziel bleibt bei Fehler sichtbar beschädigt liegen.
- **Task 2.4: Patch-Kette und HD-Pack-Prüfung**
  - Dateien: `launcher/src/services/patch.rs`, `packcheck.rs`
  - Vorgehen: Patch-Manifest in Reihenfolge anwenden, Datei-Hashes aus `SHA256SUMS` im Paket prüfen, Marker `.patches` führen, idempotent; `hd.json` schreiben/prüfen, Bausteine zählen; BYOD-Paket akzeptieren.
  - Test: Zweiter Lauf wendet 0 Patches an; falscher Dateihash bricht ab; fehlender Basisordner meldet den Baustein; BYOD-Ordner bestehen/failt korrekt.
- **Task 2.5: On-Demand-Komponentenmanager**
  - Dateien: `launcher/src/services/components.rs`, Tests entfallen
  - Status 2026-12-18: Testdatei-Pfad entfallen; heutige Tests unter `launcher/tests/` (Liste: `ls launcher/tests`).
  - Vorgehen: Bedarfsauflösung pro Funktion (Basis-Engine, Express-HD, Full-Pipeline, Alpha-Bleed, Musik-ffmpeg, Videos), Status je Komponente vorhanden/fehlt/veraltet/korrupt, versionierter Cache im Launcher-Datenordner, Pfad je OS, Prüfung per SHA-256, Reparatur, Belegung anzeigen. Keine Komponente im Launcher-Binary oder Release-Paket.
  - Test: Frischer Cache lädt nur die Komponente, die die angeforderte Funktion braucht; zweiter Aufruf lädt nichts; manipulierte Datei wird als korrupt erkannt und neu geladen; Offline-Aufruf mit vorhandener Komponente klappt, ohne vorhandene Komponente gibt klare Meldung mit Bedarf; Release-Paket-Test stellt sicher, dass Launcher-Asset keine Python-, Tool-, Modell- oder ffmpeg-Dateien enthält.

### Phase 3: Spielordner, Express-Installation, Engine-Start, Versionsverwaltung, Reparatur, Bug-Report

**Ziel:** Ein frischer Nutzer kann ohne Terminal eine Express-Installation machen, Versionen von HD-Paket und Engine wählen, aktualisieren und spielen.

- **Task 3.1: Spielerkennung und Validierung**
  - Dateien: `launcher/src/services/game.rs`
  - Vorgehen: Dateienliste zentral (`COMI.LA0..LA2`, `RESOURCE`, `MUSIC`, `SOUND`, `VOXDISK1.BAT`), Ordner wählen, Steam/GOG-Kandidaten suchen, Pfad normalisieren, Fehlende Dateien einzeln melden.
  - Test: Testordner mit allen Dateien besteht, jeder einzelne fehlende Fall wird gemeldet; Linux/macOS-Pfade und Windows-Pfade in Unit-Tests (plattformneutral konstruiert).
- **Task 3.2: Express-Installationsfluss**
  - Dateien: Screen-Datei entfallen, `services/install.rs`, Integrationstests entfallen
  - Status 2026-12-18: Screen- und Integrationstest-Pfad entfallen; heute `launcher/src/screens.rs` und `launcher/tests/` (Listen: `ls launcher/src`, `ls launcher/tests`).
  - Vorgehen: Zielordner prüfen/schreiben, Engine-Komponente nur laden wenn nicht vorhanden oder veraltet, HD-Basis- und Patch-Pakete nur für fehlende Bausteine laden, entpacken, manifest, packcheck, State schreiben, `scummvm.ini` erzeugen. UI zeigt Phase und Fortschritt.
  - Test: Lokaler Server liefert Fixture-Pakete; kompletter Lauf in Temp-Ordner exit 0, State korrekt, `hd.json` korrekt, `.patches` korrekt, erneuter Lauf lädt nichts neu; Hashfehler bricht mit klarer Meldung und sauberem State ab; frischer Lauf lädt nur Engine und HD-Pakete, kein Pipeline-Paket, kein ffmpeg.
- **Task 3.3: Spiel starten und Prozess überwachen**
  - Dateien: `launcher/src/services/engine.rs`, `platform/*`
  - Vorgehen: `scummvm.ini` `[comi]` schreiben/lesen, Engine-prozess starten mit Argumenten, Exit-Code/Log verarbeiten, "läuft" Status in UI, Update/Reparatur blockiert, sauber beenden mit Prozessbaum.
  - Test: Fake-Engine-Skript, das Argumente und Exit-Code ausgibt, wird korrekt gestartet und überwacht; parallel gestarteter Update-Aufruf wird abgelehnt; Kill/Stop beendet nur eigenen Prozessbaum.
- **Task 3.4: Logs und Bug-Report**
  - Dateien: `launcher/src/services/report.rs`, Logs-Screen entfallen
  - Status 2026-12-18: Screen-Datei entfallen; heute `launcher/src/screens.rs` (Liste: `ls launcher/src`).
  - Vorgehen: Logquellen sammeln (Launcher-Log, Pipeline-Log, hd_state.log, Engine-Log, Systeminfo), Home-Pfade und Benutzernamen ersetzen, ZIP mit Datum, Issue-URL mit Template-Parametern, Größenlimit.
  - Test: Fixture-Logs mit Username/Home/UNC-Pfaden werden redigiert; ZIP enthält keine Originalpfade; fehlende Logs blockieren nicht; Issue-URL korrekt kodiert.
- **Task 3.5: HD-Versionskatalog, Rezepte und Versionswechsel**
  - Dateien: `launcher/src/services/catalog.rs`, Screen-Datei entfallen, Tests `launcher/tests/version_catalog.rs`, `tests/test_release_catalog.py`
  - Status 2026-12-18: Screen-Datei entfallen; heute `launcher/src/screens.rs` (Liste: `ls launcher/src`).
  - Vorgehen: Katalog von `hd_versions.json` laden (mit Cache, offline nutzbar), alle `hd_assets_v*`-Releases mit Datum, Notes-Link, Bausteinen, Größe und Rezept anzeigen; installierte und gewählte Version markieren. Delta rechnen: aus installiertem Stand, `.patches`, Paket-Cache und Rezept ergibt sich die minimale Liste noch nötiger Pakete. Update und Wechsel nur diesen Weg laden; Cache-Treffer nicht erneut herunterladen; Zielgröße vorher anzeigen. Versionswechsel mit Backup/Staging, Nutzerordner `hd/audio`, `hd/videos` und unbekannte Dateien bleiben, Rollback bei Fehler; Löschen nur nach Bestätigung.
  - Test: Fixture-Katalog mit mehreren Versionen, Notes und Rezepten; 1.0.10 auf 1.0.11 lädt nur den 1.0.11-Patch; Wechsel auf ältere Version nutzt gecachte Pakete und lädt nur den fehlenden Weg; Version ohne vollständige Assets ist sichtbar, aber als nicht installierbar markiert und nicht auswählbar; Abbruch im Wechsel stellt vorherigen Stand wieder her; `hd/audio` und `hd/videos` bytegleich erhalten; UI-Snapshot der Versionsliste.
- **Task 3.6: Engine-Build-Katalog und dateiweises Engine-Update**
  - Dateien: `launcher/src/services/engine_versions.rs`, Screen-Datei entfallen, Tests `launcher/tests/engine_versions.rs`
  - Status 2026-12-18: Screen-Datei entfallen; heute `launcher/src/screens.rs` (Liste: `ls launcher/src`).
  - Vorgehen: Alle Engine-Releases (`v0.0.x`) mit Datum, Notes-Link und Plattform-Assets listen; installierte Version markieren; Zielversion wählbar. Engine-Paket trägt Dateihashes je Datei; vor dem Download mit vorhandenen Dateien und Cache vergleichen und nur fehlende/geänderte Dateien laden. Unveränderte DLLs/Startdateien werden aus Installation oder Cache übernommen. Engine-Update berührt keine HD-Pakete, keine Saves und kein `hd/audio`/`hd/videos`; `scummvm.ini` bleibt erhalten. Rollback auf frühere Engine-Version über Backup/Cache.
  - Test: Fixture-Engine-Releases v1 und v2 mit Dateihash-Manifest; Update lädt nur geänderte Binary, nicht unveränderte DLL, und stellt keinerlei HD-Requests; Wechsel auf alte Engine-Version funktioniert, `scummvm.ini`, Saves und HD-Dateien bleiben unverändert; falscher Hash und Abbruch mit Rollback; UI-Snapshot des Engine-Tabs.
- **Task 3.7: Sichtprüfung Versionsbildschirm**
  - Vorgehen: Screenshots beider Tabs mit echten Fixture-Versionen (mindestens 1.0.3 bis 1.0.11 und zwei Engine-Builds) als gesammelte HTML an Kolja, bevor der Screen in einen Release-Commit geht.
  - Test: HTML enthält alle Versionen, Datum, Größe, Delta-Hinweis und klare Disabled-Markierung für nicht verfügbare Versionen.

### Phase 4: ScummVM-Spieleinstellungen

**Ziel:** HD an/aus, CD-Musik, HD-Pfad und Status stehen in ScummVMs Game Options für COMI.

- **Task 4.1: Config-Auflösung als testbare C++-Logik**
  - Dateien: `engines/scumm/hd_settings.h`, `engines/scumm/hd_settings.cpp`, `engines/scumm/scumm.cpp`
  - Vorgehen: Helper `resolveHdConfig(domain, conf)` liefert `enabled`, `hdPath`, `hqMusic`, `source`. Reihenfolge `hd_enabled` Default true, `hd_path` aktive Domain, `comi`, `comi-de`, Geschwisterordner. `hd_enabled=false` liefert keinen Pfad. `hq_music` Default true und in `ScummEngine` verwenden statt hart `true`.
  - Test: CxxTest `test/engines/scumm/hd_settings.h` deckt alle Reihenfolgen/Defaults/false ab; Engine-Build kompiliert; `make test` grün.
- **Task 4.2: Statusprüfung HD-Pack**
  - Dateien: `engines/scumm/hd_settings.cpp`, `engines/scumm/hd_asset_manager.*`
  - Vorgehen: Lesefunktion für `hd.json` und Basisordner, gibt Version und Zähler zurück, wirft keine Exception, keine Netzwerkzugriffe.
  - Test: CxxTest mit Temp-Ordner: gültiges `hd.json`, fehlendes `hd.json`, kaputtes JSON, fehlende Ordner; Statusmeldung deutsch/englisch? ScummVM nutzt bestehende Übersetzungsmechanik `_()`, Strings in `po/` aufnehmen.
- **Task 4.3: GUI-Tab in EditGameDialog**
  - Dateien: `gui/editgamedialog.h`, `gui/editgamedialog.cpp`, `gui/themes/...`
  - Vorgehen: Tab nur für COMI-Domains, Widgets Checkbox HD, Checkbox CD-Musik, Pfadfeld + Browse-Knopf, Statuslabel, "Check HD Pack"-Knopf. Kommandos `kCmdHdBrowser`, `kCmdHdCheck`; Load/Save in Domain; bestehende Save/Apply-Logik nutzen. Layouts für Standard- und Lowres-Theme definieren.
  - Test: Build aller Themes; `gui/dump-all-dialogs` oder GUI-Screenshot mit COMI-Domain; Nicht-COMI-Domain zeigt Tab nicht; Werte speichern in `scummvm.ini` und nach erneutem Öffnen wieder da; Layoutkontrolle auf kleiner Auflösung.
- **Task 4.4: Sichtprüfung und Engine-Regression**
  - Vorgehen: Screenshot des Tabs und eines 8-Bit-vs-HD-Laufs mit `hd_enabled=false/true` als gesammelte HTML an Kolja. Danach `build-all.sh` betroffene Plattform, `make test`, bestehende `regress`-Nachweise (wie im Projekt üblich) fahren, keine bestehende Option kaputt.
  - Test: 8-Bit-Start mit `hd_enabled=false` zeigt kein HD-Log und kein HD-Bild; `hd_enabled=true` wie bisher; `hq_music=false` nutzt Originalmusik.

### Phase 5: Updates, Self-Update, Rollback, Release-CI

**Ziel:** Launcher, Engine und HD-Patches kommen automatisch und sicher an.

- **Task 5.1: Update-Prüfung und Release-Metadaten**
  - Dateien: `launcher/src/services/updater.rs`, `launcher/tests/update_check.rs`
  - Vorgehen: Releases API oder Redirect, stabile/prerelease Filter, Plattform-Assetauswahl, Versionvergleich, `official_build`-Flag aus Build-Metadaten; Update-UI-Zustände. Rate-Limit-Fallback wie bei CNF (Redirect zuerst, API nur wenn nötig) einplanen.
  - Test: Fixture-API-Antworten: neuer Patch, gleiche Version, prerelease, fehlendes Plattform-Asset, Rate-Limit-Fehler mit Fallback, offline.
- **Task 5.2: Self-Update-Helfer mit Rollback**
  - Dateien: `launcher/src/services/updater.rs`, `launcher/src/bin/update_helper.rs` (separates kleines Binary, als eigenes Release-Asset mit dem Update on demand geladen), Tests `launcher/tests/update_apply.rs`
  - Vorgehen: Frische Installation mit nur der Launcher-exe als Ausgangspunkt. Launcher lädt Update-Helfer und neue Launcher-Binary on demand (beide im Release-Manifest mit SHA-256), prüft beide, startet Staging neben Installation mit Lock, beendet sich; Helfer wartet, sichert alte Dateien, tauscht atomar, startet neu, schreibt Ergebnisdatei, räumt beim nächsten Start. Rollback bei jedem Fehler, alte Version bleibt startfähig. Kein manueller Download nötig, Helper nicht im Launcher-Paket.
  - Test: Echte Prozesskette und Simulations-Helfer mit Fake-Dateien: Erfolg aus frischer Installation (nur alte exe da), keine erneuten Downloads beim zweiten Lauf, Abbruch, Absturz mitten im Tausch, gesperrte Datei (Windows-Verhalten simulieren), falscher Hash, fehlender Helper-Fetch, Rollback stellt Byte-Identität wieder her; zweiter Start liest Ergebnis und zeigt die neue oder restaurierte Version.
- **Task 5.3: Rollback auf vorherige Version**
  - Dateien: `launcher/src/services/updater.rs`, Settings-Screen entfallen
  - Status 2026-12-18: Screen-Datei entfallen; heute `launcher/src/screens.rs` (Liste: `ls launcher/src`).
  - Vorgehen: Liste früherer stabiler Releases, Download, Prüfung, Paar aus Launcher+Engine, Nutzerdaten bleiben.
  - Test: Rollback auf Fixture-Release, State zeigt alte Version, Saves und eigenes `hd/audio` bleiben unverändert.
- **Task 5.4: CI-Release-Job und Katalog-Generator**
  - Dateien: `.github/workflows/build.yml` oder neuer Workflow, `scripts/release_manifest.py`, `scripts/generate_release_catalog.py`, `launcher/tests/catalog_freshness.rs`
  - Vorgehen: Engine- und Launcher-Artefakte pro Plattform sammeln, `SHA256SUMS.txt`, `release.json` und `hd_versions.json` erzeugen, Release bei Tag anlegen, Notes aus Commits/Issues; offizieller Build-Stempel in Launcher und Engine. Katalog-Generator liest alle GitHub-Releases (`hd_assets_v*`, Engine-Tags) und die Rezepttabelle, prüft jede Asset-URL/Größe/Hash gegen die Realität und markiert unvollständige Versionen explizit.
  - Test: Trockenlauf im PR erzeugt Manifest/Summen/Katalog als Artefakt; Tag-Lauf legt Release an; ein kaputter Plattform-Job verhindert kein falsches "alle Pakete" Manifest; Katalog-Frische-Test schlägt fehl, wenn ein neues HD- oder Engine-Release auf GitHub existiert, aber im Katalog/Rezept fehlt, oder ein Rezept auf ein fehlendes Asset zeigt.
- **Task 5.5: Engine-Versionswechsel und Rollback-Historie**
  - Dateien: `launcher/src/services/engine_versions.rs`, `launcher/src/services/updater.rs`, Tests `launcher/tests/engine_rollback.rs`
  - Vorgehen: Frühere Engine-Builds im Cache/Backup vorhalten (mindestens die vorherige Version), Auswahl im Versionsbildschirm, Update nur des Engine-Anteils ohne HD-Paket-Download; Engine und Launcher bleiben getrennt versionierbar. Anzeige, welche Dateien getauscht werden und welche aus Cache/Installation bleiben.
  - Test: Hin- und Rückwechsel zwischen zwei Fixture-Engine-Versionen lädt beim zweiten Mal nur noch Fehlendes; HD-Dateien bleiben bytegleich und werden nicht angefragt; gesperrte Datei simuliert Fehler mit Rollback; State zeigt korrekte `engine_version` und `engine_file_hashes`.


### Phase 6: Full-Upscaler-Bridge und On-Demand-Herstellung

**Ziel:** Der Launcher richtet Python, Tools und Modelle selbst ein und fuhr die bestehende Pipeline mit Fortschritt und Abbruch aus.

- **Task 6.1: Komponentenliste und Bereitstellung**
  - Dateien: `setup_wizard/components.py` oder `pipeline_components.json`, `launcher/src/services/components.rs`
  - Vorgehen: Einträge für das Pipeline-Paket (enthält Python-Laufzeit und den unveränderten Pipeline-Code aus dem Repo, on demand geladen), NUTcracker, RealESRGAN-NCNN-Vulkan je OS, Alpha-Bleed-Modell inkl. `.pth` und Torch nur wenn Alpha-Bleed gebraucht wird, ffmpeg nur für Musik, Kaggle optional. URLs, Versionen, Größen, SHA-256, Lizenz, Ziel-Unterordner. Download, Prüfung, Auspacken, "installiert/veraltet"-Status. Der Launcher selbst bleibt frei von diesen Dateien.
  - Test: Manifest-Validierung; Fixture-Downloads landen am erwarteten Ort; falscher Hash/lizenzpflichtige Datei fehlt -> Fehler; Offline-Zustand zeigt fehlende Komponenten.
- **Task 6.2: JSON-Bridge zur Pipeline**
  - Dateien: `setup_wizard/bridge.py`, Änderungen in `setup_wizard/pipeline.py` nur für Fortschritts-Callbacks, `tests/test_launcher_contract.py`
  - Vorgehen: CLI-Entrypoint mit `--config`, `--target`, `--json-events`, Storno-Sentinel; Events für jeden Step, Fortschritt, Log, Ergebnis, Fehler. Bestehende `pipeline.run`-Logik bleibt einzige Ausführung. Keine Shell-Konkatenation.
  - Test: `python3 tests/test_launcher_contract.py` mit Monkeypatch-Pipeline: Reihenfolge der Events, Fortschritt, Fehler, Abbruch; `python3 setup.py --version` und bestehende Pipeline-Aufrufe funktionieren weiter; Test beweist, dass genau ein Pipeline-Modul existiert.
- **Task 6.3: Upscaler-Screen und Laufsteuerung**
  - Dateien: Screen-Datei entfallen, `launcher/src/services/pipeline.rs`
  - Status 2026-12-18: Screen-Datei entfallen; heute `launcher/src/screens.rs` (Liste: `ls launcher/src`).
  - Vorgehen: Optionen aus Config vollständig abbilden, Vorflug (GPU/Vulkan, RAM, Plattenplatz, Komponentenstatus), Fortschritt je Step, Log, Abbrechen, Wiederaufnehmen, ein Lauf pro Maschine, Ergebnis in State, Zielordner. Kaggle nur versteckt/optional.
  - Test: Fake-Helfer sendet Events; UI-Zustände geprüft; Abbrechen beendet Prozess sauber und Lock wird frei; zweiter Start blockiert; fehlender Platz zeigt Fehler vor Start.
- **Task 6.4: Echter Full-Lauf-Nachweis**
  - Vorgehen: Auf einer Testmaschine mit kleinem Testdatensatz oder vorhandenem Spiel (nicht in CI) Full-Modus starten, bis Extraktion, Alpha, Deploy, Packcheck durchlaufen. Dauer, Speicher, Fehler notieren. Wenn Alpha-Bleed auf NCNN umgezogen wird, separater Task mit Messvergleich.
  - Test: Belegbericht mit Exit-Code, erzeugten Dateien, `hd.json`, Log; nicht getestete Plattformen als "nicht gemessen" markieren.

### Phase 7: Extras: Videos, Musik, BYOD, Profi-Selbstbau

- **Task 7.1: 4K-Videos**
  - Dateien: `launcher/src/services/videos.rs`, Screen-Datei entfallen
  - Status 2026-12-18: Screen-Datei entfallen; heute `launcher/src/screens.rs` (Liste: `ls launcher/src`).
  - Vorgehen: archive.org-Liste holen, Auswahl, Größe, Resume, Hash/Sollgröße soweit verfügbar, Ziel `hd/videos`, Status.
  - Test: Fixture-Liste und lokale Datei, korrupte/abgebrochene Datei, Resume, bereits vorhandene Dateien werden nicht neu geladen; fehlendes Netz zeigt klare Meldung.
- **Task 7.2: Musik-Import**
  - Dateien: `launcher/src/services/music.rs`, Screen-Datei entfallen
  - Status 2026-12-18: Screen-Datei entfallen; heute `launcher/src/screens.rs` (Liste: `ls launcher/src`).
  - Vorgehen: OST-Ordner wählen, ffmpeg-Komponente bei Bedarf nachladen, Aufruf `convert_ost.py`, Abdeckung der 125 Cues, vorhandene WAVs nicht ohne Bestätigung ersetzen, Ergebnis in State.
  - Test: Kleine Fixture-FLAC/WAV-Kette mit nachgeladenem ffmpeg; fehlendes ffmpeg/FLAC korrekte Meldung; Cue-Abdeckung stimmt mit Fixture.
- **Task 7.3: Bring-your-own**
  - Dateien: Screen-Datei entfallen, `services/packcheck.rs`
  - Status 2026-12-18: Screen-Datei entfallen; heute `launcher/src/screens.rs` (Liste: `ls launcher/src`).
  - Test: Eigener HD-Ordner mit korrekter/fehlerhafter Struktur, `hd.json` wird geschrieben, keine Extraktion/Upscaling-Schritte laufen.
- **Task 7.4: Optionaler Quellcode-Build im Launcher (Dev- und Repo-Builds)**
  - Dateien: `launcher/src/services/build.rs`, Screen-Datei entfallen, Tests `launcher/tests/self_build.rs`
  - Status 2026-12-18: Screen-Datei entfallen; heute `launcher/src/screens.rs` (Liste: `ls launcher/src`).
  - Vorgehen: Zwei Quellen: (a) lokaler Ordner mit Repo-Checkout, erkannt an `build/build-all.sh` und `scummvm/fork`; (b) Remote-Ref von `harrytyp/comiupscale` (`main`, Tag, Commit) als Source-Tarball on demand laden, Commit-SHA festhalten. Vorflug: Toolchain-Check (gcc/clang, make, cmake, pkg-config, git/bash; Windows MSYS2/MinGW oder WSL), Systempakete über `build/install-deps.sh` mit Elevation (pkexec/osascript) nur nach Bestätigung, optionale portable Build-Toolchain-Komponente on demand für Windows, sonst klare Anzeige was fehlt. Baukommando `bash build/build-all.sh native` in eigenem Arbeitsordner, Live-Log, Fortschritt, Abbrechen nur eigener Prozessbaum. Erfolgreiche Artefakte nach `build/out` prüfen (PE/ELF/Mach-O, `--version`, HD-Check wie CI), dann als lokale Engine-Version mit `official_build=false`, Commit/Ref und Build-Zeit in die Installation übernehmen. Offizieller Engine-Stand bleibt bis zur erfolgreichen Übernahme unangetastet; HD-Pakete, Saves und `scummvm.ini` bleiben unberührt. Kein Shell-Aufruf mit ungeprüften Nutzertexten.
  - Test: Fixture-Repo mit `build/build-all.sh`, das ein Fake-Binary erzeugt: lokaler Ordner baut und übernimmt; Remote-Tarball wird geladen, SHA-geprüft und gebaut; fehlender Commit/Ref und fehlende Toolchain erzeugen klaren Zustand; Abbruch tötet nur eigene Prozesse und lässt alten Stand intakt; fehlschlagender Build ändert nichts; Dev-Build trägt `official_build=false`, wird nicht von Self-Update ersetzt und ist im Versionsbildschirm gegen offiziellen Build umschaltbar. Test stellt sicher: Launcher-Release-Asset enthält weder Quellcode noch Toolchain.
- **Task 7.5: Android-vorbereitete Trennung**
  - Dateien: `launcher/src/services/platform_caps.rs`
  - Vorgehen: Fähigkeitenmatrix (Desktop ja/nein), Screens blenden Full-Upscaler, Selbstbau, lokale Videos/Musik-Konvertierung auf Android aus; Kernservices bleiben UI-nah ohne Desktop-API. Kein Android-Build in dieser Runde.
  - Test: Kompilierter Desktop zeigt alle Fähigkeiten; Unit-Test mit `Platform::Android` blendet genau die verbotenen Fähigkeiten aus.

### Phase 8: Abnahme, Doku, Aufräumen

- **Task 8.1: End-to-End-Tests und Abnahmebericht**
  - Dateien: `reports/launcher/acceptance.md`, Screenshot-HTML
  - Vorgehen: Abschnitt 1.8 pro Plattform, soweit Hardware verfügbar, abhaken; alles andere als "nicht gemessen" kennzeichnen. Sichtprüfung an Kolja.
  - Test: Kommandos und Exit-Codes im Bericht, Screenshots, Logs.
- **Task 8.2: Doku aktualisieren**
  - Dateien: `README.md`, `docs/LAUNCHER.md`, `docs/RELEASE-PROCESS.md`, `docs/ASSET_PIPELINE.md`, `docs/BUILD_MATRIX.md`
  - Inhalt: Ein-Klick-Weg, was Launcher kann/nicht kann, ScummVM-Tab, portable Pfade, Updates, Rollback, Full-Lauf-Voraussetzungen, HD-Versionskatalog und Rezepte, Engine-Build-Auswahl, rechtliche Hinweise.
- **Task 8.3: Alte Einstiege markieren**
  - Dateien: `setup.sh`, `scripts/install.sh`, `setup.py`, `setup_wizard/gui.py`
  - Vorgehen: Nicht löschen ohne Freigabe. Als "deprecated, wird vom Launcher aufgerufen/nicht mehr der Nutzerweg" dokumentieren; Wrapper bleiben funktionsfähig für Entwickler. Keine zweite Pipeline bauen.
- **Task 8.4: Abschlussbericht an Kolja**
  - Dateien: `reports/launcher/summary.md`
  - Test: Alle Akzeptanzkriterien aus Abschnitt 1 mit Status, Beleg, offenen Punkten.

---

## 5. Test- und Verifikationskommandos (Zielbild)

Diese Kommandos werden mit den Tasks eingeführt. Sie müssen in CI laufen, soweit CI sie ausführen kann.

```bash
# Launcher
cargo test --manifest-path launcher/Cargo.toml
cargo run --manifest-path launcher/Cargo.toml -- --selftest
cargo run --manifest-path launcher/Cargo.toml -- --headless --page home --size 1280x800 --out launcher/tests/snapshots/home.png
cargo run --manifest-path launcher/Cargo.toml -- --headless --page setup --state error --size 390x844 --out launcher/tests/snapshots/setup-mobile.png

# Python Bridge und bestehende Skripttests
python3 tests/test_launcher_contract.py
python3 tests/test_pack_manifest.py

# ScummVM
# im konfigurierten Build-Baum des Forks
make -j"$(nproc)" test
bash build/build-all.sh native
# GUI-Tab mit Testdaten prüfen, danach Sicht-HTML an Kolja

# Regressionsschutz nach Projektregel
# bestehende Mess- und Sichtläufe mit hd_enabled=true und hd_enabled=false fahren
# und im Abschlussbericht mit Exit-Code und Logpfad belegen
```

**Akzeptanzkriterium:** Kein Task gilt als fertig, wenn der zugehörige Test nicht tatsächlich gelaufen ist. Kein Bericht behauptet eine Plattform funktioniert, wenn sie nicht in CI oder auf echter Hardware gelaufen ist.

---

## 6. Risiken, Annahmen und offene Entscheidungen

1. **Rune ist Pre-Release.** APIs können sich ändern, der Build braucht einen gepinnten `dev`-Commit und `[patch.crates-io]`-Einträge. Wir pinnen und dokumentieren jede Aktualisierung als eigenen Commit mit vorher/nachher `--selftest` und Snapshots. Falls Rune in Phase 0 eine nötige native Fähigkeit nicht liefert (z. B. Dateidialog oder Prozesssteuerung), wird ein kleiner Platform-Shim ergänzt und im Plan vermerkt, bevor Feature-Code entsteht.
2. **Rust-Toolchain fehlt auf dem aktuellen Host.** Vor Phase 0 muss Rust stable installiert oder ein Build-Container genutzt werden. Das ist eine Voraussetzung, kein Implementierungsdetail.
3. **Torch-Größe.** Full-Modus braucht aktuell sowohl NCNN-Vulkan als auch Torch für Alpha-Bleed. Option A: Torch CPU als zusätzliche On-Demand-Komponente laden, die nur beim Alpha-Bleed-Schritt gebraucht wird (größerer Download, mehr Plattenplatz, wird nur bei Bedarf installiert). Option B: Alpha-Bleed auf die NCNN-Binary umziehen (weniger Laufzeit, braucht Messvergleich mit bestehenden Ergebnissen). Vorschlag: Option B nur nach Messvergleich, sonst Option A. Entscheidung in Phase 6 vor Umsetzung.
4. **ScummVM-Tab ohne Downloads.** Der Plan hält Netzwerk, Patch-Anwendung und Updater aus ScummVM heraus, weil ScummVMs `system()`-Verbot, mobile Sandboxes und das eigene Update-System es unnötig kompliziert machen. Die Schalter und lokale Prüfung sind drin. Falls Kolja Download-Knöpfe auch im Tab will, ist das ein eigener Zusatzauftrag mit C++-Netzwerk-/Patch-Code und klarer Wartungsgrenze.
5. **Upstream-Merge-Kosten.** Änderungen an `gui/editgamedialog.cpp` bleiben klein und in eigenen Kommandos gekapselt; neue Logik liegt in `engines/scumm/hd_settings.*`. So bleiben ScummVM-Updates mergbar.
6. **Signierung.** Ohne Windows-Codesignatur und macOS-Notarisierung zeigen Systeme Warnungen. Der Plan ändert das nicht heimlich. Entweder Kolja stellt Zertifikate/Apple-Identität bereit oder die Warnung wird dokumentiert und im UI-Text erklärt.
7. **Sprach- und Kunstlizenz.** Monkey-Island-Stil wird durch eigene Motive, Farben und freie Fonts erreicht. Keine LucasArts-Dateien. Kolja sieht die Screens vor dem ersten Commit.
8. **Android.** Die UI-Wahl Rune passt laut README auf Android, ist aber dort neu. Der Plan baut in dieser Runde nur die Fähigkeitsmatrix und verbietet Desktop-only Annahmen in Kernservices. Ein Android-Build braucht später einen Engine-Build und Android-Storage-Konzept, das ist nicht Teil dieser Planfreigabe.
9. **On-Demand heißt Netzabhängigkeit beim ersten Mal.** Ohne Verbindung bleiben nur bereits installierte Komponenten nutzbar. Der Launcher muss das klar anzeigen und Retry bieten. Alle Komponenten-URLs müssen dauerhaft erreichbar sein oder über einen gepflegten Mirror-Fallback geführt werden; das wird im Manifest-Schema als optionales Feld vorgesehen.
10. **Toolchain-Beschaffung ist plattformabhängig.** Selbstbau bleibt optional. Linux/macOS brauchen Systempakete und Rechte, Windows MSYS2/MinGW oder WSL. Der Launcher darf nichts ohne Zustimmung installieren und muss bei fehlender Toolchain ehrlich blockieren. Portable Toolchain-Komponenten sind groß und werden nur auf ausdrücklichen Klick geladen.
11. **Alte Versionen sind nur so gut wie ihre Release-Assets.** Nicht jede HD- oder Engine-Version ist aus vorhandenen Assets vollständig rekonstruierbar. Der Katalog prüft Rezepte gegen echte Assets und markiert Lücken ehrlich als nicht installierbar. Alte Rezepte müssen beim Anlegen neuer Releases mitgepflegt werden; der Katalog-Frische-Test in CI verhindert, dass eine vorhandene Version stillschweigend fehlt. Der Paket-Cache kann mehrere GB groß werden; der Launcher zeigt seine Größe und erlaubt das Entfernen einzelner nicht installierter Versionen nur auf ausdrückliche Freigabe.

---

## 7. Empfohlene Reihenfolge und Freigabepunkte

1. Phase 0 (Rune-Spike) und Phase 4 (ScummVM-Logik/Helper) können parallel starten, weil sie unabhängig sind. Der GUI-Tab folgt nach dem Spike und wird erst nach Koljas Sichtprüfung committet.
2. Danach Phase 1 (Theme/Screens), direkt mit Sicht-HTML an Kolja. Erst nach Freigabe weiter.
3. Phase 2 und 3 bauen den Express-Weg. Danach erster echter End-to-End-Test ohne Python auf dem Nutzersystem.
4. Phase 5 bringt Updates und Release-CI. Vor jedem Push an Nutzer fließen hier die Versionen.
5. Phase 6 bringt den Full-Upscaler. Entscheidung Torch/NCNN und Zuschnitt des On-Demand-Pipeline-Pakets vorher mit Kolja abstimmen.
6. Phase 7 und 8 schließen Extras, Selbstbau, Doku und Abnahme ab.

**Freigabe durch Kolja:** Diesen Plan bestätigen oder Änderungen nennen. Danach starte ich mit Phase 0 und Phase 4 ohne UI-sichtbare Änderungen; die ersten UI-Screens kommen als gesammelte HTML zur Sichtprüfung, bevor sie in einen Release-Commit gehen.
