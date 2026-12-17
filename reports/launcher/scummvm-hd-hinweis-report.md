# COMI ScummVM HD-Tab: Klartext-Hinweis auf erwarteten HD-Pfad

Rolle coder, Branch `scummvm-hd-hinweis`, Basis `origin/main` bzw. Kopf `0a061cff`.
Kein Build, kein CxxTest-Lauf, keine Emulation in diesem Lauf; Build und Testlauf
sind der Builder-Lauf.

## Ausgangslage

- `docs/LAUNCHER_PLAN.md:101` verlangt fuer das Pfadfeld einen Klartext-Hinweis,
  wo HD-Pakete erwartet werden; `:104` nennt den optionalen Knopf "HD-Ordner
  oeffnen" (nicht Teil dieses Auftrags).
- Der HD-Tab (`scummvm/fork/gui/editgamedialog.cpp:333-350`) hatte Checkboxen,
  Pfadfeld, Clear-Knopf, Statuslabel (`GameOptions_HD.HdStatus`, aus
  `metaEngine.checkHdPack`) und Check-Knopf, aber keinen dauerhaften Hinweis auf
  den erwarteten HD-Pfad bzw. seine Herkunft.
- `scummvm/fork/engines/scumm/hd_settings.cpp:58-81` loest den Pfad bereits auf
  (Domain-`hd_path` aus `scummvm.ini` fuer die aktive Domain, `comi`, `comi-de`,
  sonst Geschwisterordner `hd`); `source` ist `domain:<domain>`, `domain:comi`,
  `domain:comi-de` oder `sibling`.
- COMI-Stand unveraendert: 12 offene Issues / 982 HD-Objekte / 0 fehlende
  State-Dateien; keine Score-Zahl wird bewegt.

## Aenderung

- `scummvm/fork/engines/scumm/hd_settings.h:95-100`
  - neue Deklaration `Common::String hdExpectedHint(const Common::String &resolvedPath, const Common::String &source)`
    (nur `Common::String`, keine GUI-Abhaengigkeiten).
- `scummvm/fork/engines/scumm/hd_settings.cpp:84-90`
  - Implementierung: "HD packs are expected in <path> (source: <source>); empty
    path uses automatic detection." Bei leerem Pfad wird kein leerer Pfad
    eingesetzt, sondern "the automatically detected folder" (Quelle bleibt
    benannt); leere Quelle faellt auf `automatic` zurueck.
- `scummvm/fork/engines/metaengine.h:436-440`, `scummvm/fork/engines/metaengine.cpp:476-478`
  - virtuelle Standardmethode `MetaEngine::getHdExpectedHint(target, currentPath)`
    (Basis liefert leeren String).
- `scummvm/fork/engines/scumm/metaengine.h:47`, `scummvm/fork/engines/scumm/metaengine.cpp:731-742`
  - `ScummMetaEngine::getHdExpectedHint` loest aus der aktiven Domain, dem
    aktuellen Pfadfeld (leer = automatisch), `comi`, `comi-de` und dem
    Spielordner die Pfad/Quelle auf und ruft `Scumm::hdExpectedHint` auf.
    Die bestehende Pfadaufloesung `resolveHdConfig` selbst bleibt unveraendert.
- `scummvm/fork/gui/editgamedialog.h:73,106`
  - `updateHdHint()` und Member `_hdHintLabel`.
- `scummvm/fork/gui/editgamedialog.cpp:344-345,594,601-608,725,734,747`
  - `StaticTextWidget` `GameOptions_HD.HdHint` unter den Pfad-Widgets angelegt;
    Text aus der aufgeloesten Pfad/Quelle beim Aufbau, in `loadHdSettings()`
    sowie nach `kCmdHdBrowser`, `kCmdHdPathClear` und `kCmdHdCheck` gesetzt.
    Kein neues Kommando, kein "HD-Ordner oeffnen"-Knopf, keine Engine-Logik.
- Theme-Layouts innerhalb des HD-Tabs um `HdHint` ergaenzt:
  `scummvm/fork/gui/themes/common/highres_layout.stx:1894`,
  `lowres_layout.stx:1721`, `scummvm/fork/gui/themes/scummclassic/classic_layout.stx:1529`,
  `classic_layout_lowres.stx:1550`, `default.inc:2860,5365`.
- `scummvm/fork/test/engines/scumm/hd_settings.h:183-216`
  - zwei neue CxxTest-Faelle:
    - `test_hint_domain_path_and_source`: Domain-`hd_path` aus Config-Manager,
      Pfad `/from/config/hd`, Quelle `domain:hd_settings_test_hint_domain`,
      Hinweis enthaelt Pfad, Quelle und Automatic-Text.
    - `test_hint_sibling_path_and_source`: Geschwisterfall `<parent>/hd`
      (`/games/hd`) mit Quelle `sibling`; zusaetzlich leerer Pfad ohne leeren
      Pfadeinsatz (`in  (` kommt nicht vor).

## Was der Builder pruefen muss

1. `make -j1 test` in `scummvm/fork/build-x11` unter
   `/opt/data/projects/comi-hd/autopilot/build.lock`: rc=0.
   Erwartet werden **412 CxxTest-Faelle** (410 bestehende gruen plus 2 neue:
   `test_hint_domain_path_and_source`, `test_hint_sibling_path_and_source`),
   0 failed.
2. `make -j1 scummvm` in `scummvm/fork/build-x11` unter derselben Sperre: rc=0,
   insbesondere kompiliert/linkt die neue MetaEngine-Methode und der
   `HdHint`-Widget-Aufruf im GUI.
3. Optional Sichtpruefung des HD-Tabs: Der Hinweis nennt Pfad und Quelle;
   nach Clear/Browser/Check aktualisiert er sich; kein leerer Pfad im Text.
4. `scummvm/fork/engines/scumm/gfx.cpp` bleibt unberuehrt (16 `getenv`-Aufrufe
   unveraendert), ebenso `launcher/`, `scripts/`, `third_party/`, `psp/`, Assets.

## Offene Punkte

- Layout bei kleinen Aufloesungen (z.B. 320x200) nicht gemessen; der lange
  Hinweis nutzt eine Zeile (`Globals.Line.Height`) und kann dort gekuerzt
  werden (StaticTextWidget-Ellipsis).
- Manuelle Tipp-Aenderungen im Pfadfeld aktualisieren den Hinweis erst beim
  Check-Knopf bzw. den Pfad-Kommandos, nicht pro Tastendruck.
- Der optionale Knopf "HD-Ordner oeffnen" (`docs/LAUNCHER_PLAN.md:104`) ist
  ausdruecklich nicht Teil dieses Auftrags.
