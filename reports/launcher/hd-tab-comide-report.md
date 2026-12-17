# COMI HD-Tab: Sprachvariante `comi-de` als COMI-HD-Domain

## Aenderung

- `scummvm/fork/engines/scumm/hd_settings.cpp:85`
  - `isComiHdDomain` akzeptiert jetzt neben `comi` (case-insensitive) auch die
    exakte Domain `comi-de`:
    `engineId.equalsIgnoreCase("scumm") && (gameId.equalsIgnoreCase("comi") || gameId.equalsIgnoreCase("comi-de"))`.
  - Keine Praefix-/Wildcard-Regel; `comi2`, `monkey` und fremde Engines bleiben
    falsch. Kein neues `getenv`, kein neues `-D`.
- `scummvm/fork/test/engines/scumm/hd_settings.h:183-191`
  - `test_domain_detection` prueft zusaetzlich:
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
- `gfx.cpp` und andere Dateien unberuehrt (`getenv`-Aufrufe in `gfx.cpp` bleiben 15).

## Was der Builder ausfuehren muss

1. Build: `make -j4` im Baum `scummvm/fork/build-x11`.
2. CxxTest-Lauf fuer `test/engines/scumm/hd_settings.h` (z.B. den Testlauf des
   build-x11-Baums, der dieses Suite-File uebersetzt/ausfuehrt); erwartet werden
   die neuen positiven `comi-de`/`COMI-DE`-Faelle und die negativen
   Gegenproben (`monkey`, `comi2`, `agos`/`comi`, `agos`/`comi-de`).
