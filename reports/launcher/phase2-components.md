# COMI Launcher Phase 2.5: On-Demand-Komponenten

Stand 2026-12-15, auf `main` (`fa1c0daf`, Phase 2.4 wurde parallel eingebracht).
Task 2.5 aus `docs/LAUNCHER_PLAN.md:301-304`.

## Dateien

- `launcher/src/services/components.rs` (neu):
  - `Component` (engine, hd-express, full-pipeline, alpha-bleed, ffmpeg, videos)
    und `Feature` (base-engine, express-hd, full-pipeline, alpha-bleed,
    music-ffmpeg, videos) mit `Feature::needs()`.
  - `ComponentSpec` (Version, Dateiname, URL, Groesse, SHA-256), versionierter
    Cache-Pfad `<cache>/<component>/<version>/<datei>`, `default_cache_dir()`
    je OS (`LOCALAPPDATA`, `~/Library/Caches`, `XDG_CACHE_HOME`/`~/.cache`).
  - `status()`: Present, Missing, Corrupt (Groesse oder SHA-256 falsch),
    Outdated (andere Version im Cache).
  - `ensure_feature()`: laedt nur fehlende/korrupte/veraltete Komponenten ueber
    einen uebergebenen Fetcher in `<ziel>.download`, prueft Groesse und
    SHA-256 selbst und benennt erst dann in den Cache um; Fehler nennen
    Komponente und Feature. `usage_bytes()` und `status_report()`.
- `launcher/src/services/mod.rs`: Modul `components` ergaenzt.

## Tests

`cargo test --manifest-path launcher/Cargo.toml --bin comi-hd-launcher`:
45 Tests gruen, davon 5 neue in `components::tests`:
1. Frischer Cache: music-ffmpeg laedt nur ffmpeg (Engine/HD unberuehrt, kein
   File angelegt); zweiter Aufruf laedt nichts; express-hd laedt nur Engine
   und hd-express.
2. Manipulierte Datei (gleiche Groesse, gekipptes Byte) gilt als Corrupt und
   wird neu geladen; danach Present.
3. Offline: ohne Cache klare Meldung mit Komponente, Feature und „offline“;
   mit Cache klappt es ohne Fetcher-Aufruf.
4. Veraltete Version (1.0 im Cache, 2.0 gewuenscht) wird erkannt und ersetzt.
5. Launcher-Ordner enthaelt keine Python-, Modell- oder Tool-Dateien
   (kein `.py/.pth/.pt/.onnx/.gguf/.exe`, kein Name mit ffmpeg/esrgan/ncnn).

## Offene Punkte

- Phase 2 ist damit abgeschlossen. Als Naechstes Phase 3 (Spielerkennung,
  Express-Installation, Engine-Start, Logs/Bug-Report, Versionskataloge).
