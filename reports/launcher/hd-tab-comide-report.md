# COMI HD-Tab: Sprachvariante `comi-de` als COMI-HD-Domain

## Aenderung

- `scummvm/fork/engines/scumm/hd_settings.cpp:85`
  - `isComiHdDomain` akzeptiert jetzt neben `comi` (case-insensitive) auch die
    exakte Domain `comi-de`:
    `engineId.equalsIgnoreCase("scumm") && (gameId.equalsIgnoreCase("comi") || gameId.equalsIgnoreCase("comi-de"))`.
  - Keine Praefix-/Wildcard-Regel; `comi2`, `monkey` und fremde Engines bleiben
    falsch. Kein neues `getenv`, kein neues `-D`.
- `scummvm/fork/test/engines/scumm/hd_settings.h:183-191`
  - neue `TS_ASSERT`-Zeilen in `test_domain_detection` bei 185, 186, 188 und 190:
    - positiv: `("scumm", "comi-de")`, `("scumm", "COMI-DE")`
    - negativ: `("scumm", "comi2")`, `("agos", "comi-de")` (bestehende
      Gegenproben `monkey` und `agos`/`comi` bleiben).

## Pruefung der Nachbarpfade (nur gelesen, keine Aenderung noetig)

Domain wird in allen Pfaden explizit uebergeben, nicht geraten:

- `hd_settings.cpp:88-106`: `loadHdSettings`/`saveHdSettings` lesen/schreiben
  `hd_enabled`, `hq_music`, `hd_path` unter der uebergebenen Domain (`comi-de`).
- `hd_settings.cpp:108-124`: `resolveHdConfig` uebernimmt die aktive Domain und
  loest `hd_path` bereits fuer `comi` und `comi-de` auf.
- `metaengine.cpp:703,717`: rufen `isComiHdDomain("scumm", ConfMan.get("gameid", target))`;
  mit der neuen Erkennung liefern `getHdSettings`/`saveHdSettings` fuer
  `gameid=comi-de` nicht mehr `false`/early-return, sondern nutzen `target`
  (Domain) wie fuer `comi`.

## Diff-Umfang

- `scummvm/fork/engines/scumm/hd_settings.cpp` (1 Zeile geaendert)
- `scummvm/fork/test/engines/scumm/hd_settings.h` (+4 Testzeilen)
- diese Berichtsdatei
- `gfx.cpp` und andere Dateien unberuehrt (`getenv`-Aufrufe in `gfx.cpp` bleiben 16:
  Zeilen 244, 247, 327-335 und 337-345; Zeile 5040 ist nur ein Kommentar, kein Aufruf).

## Was der Builder ausfuehren muss

1. Build: `make -j4` im Baum `scummvm/fork/build-x11`.
2. CxxTest-Lauf fuer `test/engines/scumm/hd_settings.h` (z.B. den Testlauf des
   build-x11-Baums, der dieses Suite-File uebersetzt/ausfuehrt); erwartet werden
   die neuen positiven `comi-de`/`COMI-DE`-Faelle und die negativen
   Gegenproben (`monkey`, `comi2`, `agos`/`comi`, `agos`/`comi-de`).

## Builder-Pruefung (17.12.2026)

- Der Slot-Worktree hatte kein `scummvm/fork/build-x11`. Konfiguration und Objekte
  des vorhandenen Baums aus `/opt/data/local/comi-hd-repo/scummvm/fork/build-x11`
  in den Slot uebernommen, `srcdir` auf
  `/opt/data/worktrees/comi-build/scummvm/fork` umgestellt und die ALSA-Option
  (`USE_ALSA=1`, `-lasound`) aus dem main-Stand beibehalten. Fuer den Link
  `LIBRARY_PATH=/opt/data/local/staging/usr/lib/x86_64-linux-gnu:/opt/data/local/comi-hd-repo/build/x11link`
  gesetzt (`-lasound` liegt dort nur als Ersatzverweis).
- Einmaliger configure-Lauf von `make` (rc=0), weil `configure.stamp` aelter als
  die Slot-`configure` war; danach `config.mk`/`config.h` auf den main-Stand
  abgeglichen, weil die ALSA-Header im Slot-Build nicht gefunden wurden.
- `make -j1 test` (unter `build.lock`): rc=0, `Running cxxtest tests (410 tests)
  ... OK!`, 0 failed. `test_domain_detection` laeuft mit den neuen
  `comi-de`/`COMI-DE`- und Gegenproben-Faellen (neue Assertions 185, 186, 188, 190).
  Der main-Bestandsbaum meldet ebenfalls 410 Tests (nicht 406).
- `make -j1 scummvm` (unter `build.lock`): rc=0, Binary `build-x11/scummvm`
  gelinkt (68 MB).
- Zeilenstichprobe: `hd_settings.cpp:85` reproduziert; `metaengine.cpp:703,717`
  passend. Einzige korrigierte Berichtsangabe: `gfx.cpp` hat 16 `getenv`-Aufrufe,
  nicht 15 (siehe Diff-Umfang).
