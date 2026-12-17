# Befund: docs/OFFENE-FEHLER.md am Baum geprueft

Basis: `origin/main` = `954aeb9b94a1b68d95657923e8a1877c9422a14a` (17.12.2026).
Rolle: coder; keine Builds, Tests, Emulator- oder ScummVM-Laeufe. Geprueft wurde nur der
Quelltext und die Git-Historie im Worktree.

## 1. Gemischte Szene in der Banjo-Sequenz

- **Status:** behoben.
- **SHA:** `3109d2f8b4ed5fa57efa130b1564b7242014d72c` (21.10.2026), Ausschnitt ist der
  fruehe Rueckzug in `renderHDComposite`; die Stelle selbst stammt aus diesem Commit.
- **Datei:Zeile:** `scummvm/fork/engines/scumm/gfx.cpp:2560-2563` (zweite Sperre
  `:2742-2743`, Begruendung `:2550-2553`). `if (isSmushActive()) { hdSkipReason("smush");
  return; }` verhindert HD-Hintergrund und HD-Figuren ueber dem Videobild.
- **Pruefbefehl:** `git show 3109d2f8 -- scummvm/fork/engines/scumm/gfx.cpp` und
  `rg -n "isSmushActive" scummvm/fork/engines/scumm/gfx.cpp`.
- **Offener Rest:** keiner fuer SMUSH-Zwischensequenzen; Sonderbilder ausserhalb von
  SMUSH waren nicht Teil der beschriebenen Fundstelle und wurden nicht neu gesucht.

## 2. Streifen-Offsets statt einem Kamera-Offset

- **Status:** behoben.
- **SHA:** `bb5b2032f693855b3e86fb8290fbf2d8de0ac40b` (24.10.2026) fuehrt `hdWindowLeft()`
  ein und ersetzt `camX = vs->xstart * scale`; senkrecht `70b540f3` (27.09.2026) und
  `39326ce3` (19.10.2026).
- **Datei:Zeile:** `scummvm/fork/engines/scumm/gfx.cpp:2058-2074` (`hdWindowLeft()` prueft
  Streifenring-Wrap gegen Kameraposition), benutzt in `:2782-2783` fuer `sdLeft`/`camX`
  und in `:2797-2799` fuer `sdTop`/`camY` (Kommentar nennt Raum 41, Seeschlacht und
  Raum 82).
- **Pruefbefehl:** `git log -S 'hdWindowLeft' -- scummvm/fork/engines/scumm/gfx.cpp`,
  `git blame -L 2046,2074 scummvm/fork/engines/scumm/gfx.cpp` und
  `rg -n "hdWindowLeft|sdLeft|sdTop" scummvm/fork/engines/scumm/gfx.cpp`.
- **Offener Rest:** keiner; die feste `vs->xstart * scale`-Rechnung ist nicht mehr im Baum,
  und der Streifenring-Sonderfall wird in `hdWindowLeft()` behandelt.

## 3. Flimmern: 8-Bit-Rueckfall unter Cutscenes

- **Status:** behoben.
- **SHA:** `3109d2f8b4ed5fa57efa130b1564b7242014d72c` (21.10.2026).
- **Datei:Zeile:** `scummvm/fork/engines/scumm/gfx.cpp:4653-4654` setzt
  `if (_hdCostumeManager->hasCostumeId(a->_costume)) hdActorDrawn[ai & 0xFF] = 2;`
  (Kommentar `:4649-4652`, Wirkung in Step 2.6b `:5550`: `if (!hdActorDrawn[...])
  continue;`). Die Figur hat HD-Bilder, nur dieses Cel fehlt; der 8-Bit-Rueckfall bleibt aus.
- **Pruefbefehl:** `git blame -L 4645,4660 scummvm/fork/engines/scumm/gfx.cpp` und
  `git log -1 --format='%H %ad %s' --date=short 3109d2f8`.
- **Offener Rest:** keiner fuer den beschriebenen Cutscene-Rueckfall.

## 4. Loecher innerhalb der Segel

- **Status:** behoben.
- **SHA:** `3109d2f8b4ed5fa57efa130b1564b7242014d72c` (21.10.2026).
- **Datei:Zeile:** `scummvm/fork/engines/scumm/hd_costume_manager.cpp:850` definiert
  `hdFillAlphaHoles` (Kommentar `:845-849`: nur von mindestens zwei deckenden Seiten
  gefuellt, aeusserer Rand bleibt, Rueckholung greift nur aussen); Aufruf fuer Kostueme
  `:1015` und fuer Raumobjekte `scummvm/fork/engines/scumm/hd_object_manager.cpp:129`
  (Kommentar: "Segel und andere grosse Flaechen sind Raumobjekte"), Batch-Pfad `:519`.
- **Pruefbefehl:** `git grep -n hdFillAlphaHoles -- scummvm/fork/engines/scumm` und
  `git blame -L 845,855 scummvm/fork/engines/scumm/hd_costume_manager.cpp`.
- **Offener Rest:** keiner fuer kleine Innenloecher; sehr grosse Loecher ueber drei
  Durchgaenge bleiben laut Kommentar `hd_costume_manager.cpp:1010-1013` bewusst unberuehrt.

## Abgrenzung

`docs/OFFENE-FEHLER.md` Abschnitt "Was am Pruefstand fehlt" blieb unveraendert; `harness/` wurde nicht angefasst. Der Diff beruehrt nur
`docs/OFFENE-FEHLER.md` und diesen Bericht.

## Build- und Testpruefung (build-Lane, 17.12.2026)

- **Zeilen und SHAs:** alle Angaben aus `docs/OFFENE-FEHLER.md` und diesem Bericht gegen
  `954aeb9b` nachgezaehlt: `gfx.cpp:2058-2074`, `:2560-2563`, `:2742-2743`, `:2782-2783`,
  `:2797-2799`, `:4653-4654`, `:5550` (Step 2.6b `if (!hdActorDrawn[ai & 0xFF]) continue;`);
  `hd_costume_manager.cpp:845-855`, `:1010-1017`; `hd_object_manager.cpp:129`, `:519`.
  `git log -1` bestaetigt `3109d2f8` (21.10.2026), `bb5b2032` (24.10.2026), `70b540f3`
  (27.09.2026), `39326ce3` (19.10.2026). Keine Abweichung, kein Korrektur-Commit.
- **Diff-Umfang:** `git diff 954aeb9b..docs/offene-fehler --stat` = 2 Dateien,
  `docs/OFFENE-FEHLER.md` +8 und dieser Bericht; keine ausfuehrbare Zeile.
- **Testlauf:** `./launcher/cargo.sh test` mit SwiftShader (`VK_ICD_FILENAMES`,
  `LD_LIBRARY_PATH`): rc=0, 260 passed, 0 failed. Fuer den Testlauf wurden
  `LICENSES scripts tests tools launcher setup_wizard` in den Sparse-Checkout genommen.
- **Build-Check:** im Slot-Worktree ist kein `build-x11` konfiguriert; `make -j1` im
  konfigurierten `/opt/data/local/comi-hd-repo/scummvm/fork/build-x11` (main) unter
  `build.lock`: rc=0, nichts zu bauen (Branch beruehrt kein C++).
- **Offene Punkte:** keine; Doku-Branch `docs/offene-fehler` ist freigegeben.
