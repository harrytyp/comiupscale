# Phase 4.3: COMI HD-Spieleinstellungen Tab in EditGameDialog

## Umsetzung

### Layering-Entscheid

`gui/` bindet weiterhin keine `engines/scumm/*`-Header ein. Der Tab nutzt einen schmalen MetaEngine-Hook (Vorbild `buildEngineOptionsWidget`): `gui/editgamedialog.cpp` kennt nur `MetaEngine::getHdSettings` / `saveHdSettings` / `checkHdPack`. Die COMI-Erkennung (`engineId=scumm`, `gameId=comi`), das Lesen/Schreiben der drei Domain-Schluessel und die `checkHdPack`-Statusmeldung bleiben in `engines/scumm/hd_settings.*` bzw. `ScummMetaEngine`; der Default-Hook in `MetaEngine` ist ein No-op/false. Damit bleibt die Plugin-Grenze fuer Release mit `DYNAMIC_MODULES` intakt, und die Logik ist in der bestehenden Scumm-Test-Suite testbar.

`hd_settings` wurde nur um die kleine Lese-/Schreibhilfe (`isComiHdDomain`, `loadHdSettings`, `saveHdSettings`, `HdSettingsValues`) erweitert; die bestehende Aufloesung `resolveHdConfig` und `checkHdPack` blieben unveraendert.

### Dateien und Stellen

- `scummvm/fork/engines/scumm/hd_settings.h:69,74,80` / `.cpp:84,88,97`: Domain-Erkennung, Laden der Rohwerte (Defaults `true`/`true`/leer), Speichern unter der Domain; leerer `hdPath` ruft `ConfMan.removeKey("hd_path", domain)`.
- `scummvm/fork/engines/scumm/metaengine.cpp:703,706,716,727`: `ScummMetaEngine` implementiert die Hooks; `getHdSettings` liefert zusaetzlich `resolvedHdPath` aus `resolveHdConfig(...)` fuer die Statusanzeige.
- `scummvm/fork/engines/metaengine.h:71,424,429,434` / `.cpp:467,469,472`: schmale Default-Hooks `HdGameSettings`, `getHdSettings`, `saveHdSettings`, `checkHdPack`.
- `scummvm/fork/gui/editgamedialog.h:72,101-110`: `loadHdSettings()` und Tab-/Widget-Zeiger.
- `scummvm/fork/gui/editgamedialog.cpp:81-83`: Kommandos `kCmdHdBrowser='PHDB'`, `kCmdHdCheck='PHDC'`, `kCmdHdPathClear='PHDX'`.
- `scummvm/fork/gui/editgamedialog.cpp:325-353`: Tab `GameOptions_HD` ("HD") nur wenn `getHdSettings()` true liefert; Widgets:
  - HD-Checkbox `GameOptions_HD.HdEnabledCheckbox` (`hd_enabled`) `:335-336`
  - CD-Musik-Checkbox `GameOptions_HD.HqMusicCheckbox` (`hq_music`) `:338-339`
  - Pfadfeld `GameOptions_HD.HdPathText` (editierbar) `:342`, Browse-Button `GameOptions_HD.HdPath` mit `kCmdHdBrowser` `:341`, Clear-Button mit `kCmdHdPathClear` `:343`
  - Statuslabel `GameOptions_HD.HdStatus` `:345-348` (Initialpruefung ueber `checkHdPack(resolvedHdPath)`)
  - Knopf `GameOptions_HD.HdCheck` ("Check HD Pack") mit `kCmdHdCheck` `:350`
- `scummvm/fork/gui/editgamedialog.cpp:500,580-596`: `open()` laedt die Werte erneut in die Widgets (`loadHdSettings()`).
- `scummvm/fork/gui/editgamedialog.cpp:565-571`: Speichern in `apply()` ueber `_metaEngine->saveHdSettings(_domain, ...)` unter der Domain; `OptionsDialog::apply()`/`ConfMan.flushToDisk()` folgen wie bisher.
- `scummvm/fork/gui/editgamedialog.cpp:706-738`: `handleCommand` fuer Browse (`BrowserDialog`, Muster `kCmdGameBrowser`), Pfad leeren, Check HD Pack (`checkHdPack`, Fallback auf aufgeloesten Pfad bei leerem Feld).
- `scummvm/fork/gui/themes/common/highres_layout.stx:1874`, `common/lowres_layout.stx:1701`, `scummvmclassic/classic_layout.stx:1509`, `scummvmclassic/classic_layout_lowres.stx:1530`: Layouts `GameOptions_HD`.
- `scummvm/fork/gui/themes/default.inc:2840,5342`: generierter HD-Block (Highres und Lowres). `scummtheme.py default common` wurde ausgefuehrt; da der eingecheckte Stand stark von der Skriptausgabe abweicht (CRLF/aelterer Upstream-Inhalt), wurden nur die erzeugten `GameOptions_HD`-Bloecke in den bestehenden `default.inc`-Stand uebernommen, um keinen unrelated 11k-Zeilen-Diff zu erzeugen.
- `scummvm/fork/gui/dump-all-dialogs.cpp:92-110,177-182`: `--dump-all-dialogs` dumpt zusaetzlich fuer jede konfigurierte Spiel-Domain die `EditGameDialog`-Tabs; Dateiname enthaelt Screen- und Overlay-Aufloesung, damit Lowres-Layouts nicht von spaeteren Aufloesungen ueberschrieben werden.
- `scummvm/fork/test/engines/scumm/hd_settings.h:183,189,210,245`: neue Tests `test_domain_detection`, `test_load_settings_defaults`, `test_save_settings_writes_domain`, `test_ui_status_message_temp_folder`.

## Tests und Builds

1. CxxTest (`make -j1 test` im bestehenden `scummvm/fork/build-x11`):
   - Exit `0`, **410 Tests** (vorher 406, +4 neue), `OK!`
   - Log: `reports/launcher/phase4-hd-tab/logs/make-test.log`
2. Build (`make -j1 scummvm` im bestehenden `scummvm/fork/build-x11`):
   - Exit `0`, Binary `scummvm/fork/build-x11/scummvm`
   - Logs: `reports/launcher/phase4-hd-tab/logs/make-scummvm.log` (finaler No-op-Lauf), `logs/make-scummvm-build.log` (Kompilieren/Link), `logs/make-scummvm-dump-helper-build.log`
3. Kein neues `getenv`, kein neues `-D`, kein Push, kein Merge.

## GUI-/Screenshot-Belege

Lauf mit Xvfb und `--dump-all-dialogs` ueber zwei Test-Domains (`comi-test` mit `engineid=scumm`, `gameid=comi`; `monkey-test` mit `gameid=monkey`), Theme `gui_theme=builtin` ("ScummVM Classic Theme (Builtin Version)"). Exit `0`; 5200 Snapshots erzeugt.

- COMI, Standard-/Highres-Layout (800x600, Builtin-Theme, Tab 9 = HD):
  `reports/launcher/phase4-hd-tab/comi-hd-tab-standard-800x600-en.png`
- COMI, Lowres-Layout (Basis 320x200, Overlay 640x480, Builtin-Theme, Tab 9 = HD):
  `reports/launcher/phase4-hd-tab/comi-hd-tab-lowres-320x200-overlay640x480-en.png`
- Nicht-COMI (`monkey`), Standard-/Highres-Layout, letzter Tab (8 Tabs, kein HD-Tab):
  `reports/launcher/phase4-hd-tab/monkey-no-hd-tab-standard-800x600-en.png`
- Nicht-COMI (`monkey`), Lowres-Layout, letzter Tab (8 Tabs, kein HD-Tab):
  `reports/launcher/phase4-hd-tab/monkey-no-hd-tab-lowres-320x200-overlay640x480-en.png`

### Apply-/Reopen-Lauf mit Test-`scummvm.ini`

Echter GUI-Lauf unter Xvfb (`:96`, 640x480-Fenster, Lowres-Layout) mit nur `comi-test`: HD-Tab per Tab-Taste geoeffnet, beide Checkboxen umgeschaltet, Pfad `/opt/data/cache/scratch/hdtab-apply/newhd` eingetippt, OK geklickt, Launcher-Dialog geschlossen und erneut geoeffnet.

- Vor Apply (Defaults true/true, leeres Pfadfeld): `reports/launcher/phase4-hd-tab/apply-before.png`
- Nach Apply und erneutem Oeffnen (unchecked/unchecked, Pfad sichtbar): `reports/launcher/phase4-hd-tab/apply-reopened.png`
- Geschriebene Test-`scummvm.ini` nach Apply: `reports/launcher/phase4-hd-tab/apply-scummvm-after-apply.ini`
  - `[comi-test]`: `hd_enabled=false`, `hq_music=false`, `hd_path=/opt/data/cache/scratch/hdtab-apply/newhd`
- Zusatz: Pfadfeld geleert + OK -> `hd_path` entfernt, `hd_enabled`/`hq_music` bleiben:
  `reports/launcher/phase4-hd-tab/apply-scummvm-after-clear.ini`

## Offene Punkte

- Task 4.4 (Sichtpruefung durch Kolja, 8-Bit-/HD-Regressionslauf, `build-all.sh`, Push-Freigabe) ist nicht Teil dieses Laufs.
- Die Theme-Zips (`scummclassic.zip` etc.) wurden nicht neu gebaut; der Screenshot nutzt das eingebettete Builtin-Theme aus `default.inc`. Die `.stx`-Layouts fuer Classic Highres/Lowres sind ergaenzt, aber nicht separat gesichtet.
- Neue UI-Strings nutzen `_()`; ein Eintrag in `po/`/`translations.dat` wurde in diesem Lauf nicht vorgenommen.

Naechster Schritt: Task 4.4 Sichtpruefung mit den Screenshots und dem 8-Bit-vs-HD-/Musik-Regressionslauf fahren und danach die Push-Freigabe einholen.
