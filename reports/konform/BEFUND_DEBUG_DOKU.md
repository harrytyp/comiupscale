# BEFUND DEBUG-DOKU – Debug-Features an HD_DEBUG-Bitmaske und M1-M4-Stand

**Stand:** Branch `debug-doku`, Basis `origin/main` `08867b8d` (07:37Z-Stand).
**Geaendert:** nur `docs/DEBUG-FEATURES.md` (Doku) und dieser Bericht. Keine
Code-Zeile in `scummvm/`, `launcher/`, `scripts/`, `harness/` geaendert; kein Build,
keine Emulation, keine Messung. Fremde Aenderungen im Worktree
(`scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat`, `opencode.json`, `run/`) bleiben
unberuehrt.

## 1. Gezaehlte Ausgangslage (Befehl und Zahl)

| Gegenstand | Befehl | Ergebnis |
|---|---|---|
| Doku vorher | `git show HEAD:docs/DEBUG-FEATURES.md \| wc -l` | **78** Zeilen |
| Bit-Tabelleneintraege | `awk 'NR>=176 && NR<=226' scummvm/fork/engines/scumm/gfx.cpp \| grep -c '^\s*{'` | **49** |
| Bitnamen (eindeutig) | Parsing `hdDebugFlags[]` (`gfx.cpp:176-226`) gegen Enums `gfx.cpp:110-169` und `gfx.h:45-56` | **49** Namen, **49** eindeutige Bits |
| `getenv`-Trefferzeilen | `grep -n 'getenv' scummvm/fork/engines/scumm/gfx.cpp \| wc -l` | **21** Zeilen |
| `getenv`-Aufrufzeilen | `grep -n 'getenv' .../gfx.cpp \| grep -v '^[0-9]*:\s*//' \| wc -l` | **16** Aufrufe |
| Namen der Aufrufe | `grep -o 'getenv("[^"]*")' .../gfx.cpp \| sort -u \| wc -l` | **15** literale Namen (plus `getenv(f.name)` `:247`) |

Die 21 `getenv`-Zeilen sind 16 Aufrufe (15 Namen je einmal plus der Tabellenlauf
`getenv(f.name)` in `gfx.cpp:247`) und 5 Kommentarzeilen (`gfx.cpp:269`, `:3218`, `:4212`,
`:5040`, `:5070`). Die 15 Namen: `HD_DEBUG`, `HD_TRACE_FG`, `HD_STATE_OFFSET`, `HD_DUMP_AT`,
`HD_VERIFY_OBJECTS`, `HD_CAPTURE_FRAME`, `HD_CAPTURE_TIME`, `HD_DUMP_DIR`, `HD_DUMP_DIV`,
`HD_CAPTURE_STEP`, `HD_CAPTURE_MS`, `HD_CAPTURE_SKIP_MS`, `HD_DUMP_MAX`, `HD_SPAN_MARGIN`,
`HD_CLIP8_TOL`.

## 2. Ergebnis in `docs/DEBUG-FEATURES.md`

- **HD_DEBUG numerisch** (`gfx.cpp:242-245`): `strtoul(v, nullptr, 0)`, dezimal/hex, per OR
  in die Maske; jeder Tabellenname wird zusaetzlich als gesetztes Umgebungswort geprueft
  (`gfx.cpp:246-249`); die Maske wird einmal in `static const` gebaut (`gfx.cpp:263-266`).
- **49 Bitnamen mit Bitnummer** aus `gfx.cpp:176-226` als Tabelle (Bit, Name, Konstante,
  Zeile). Kontrolle per Skript: 49 Quellzeilen = 49 Dokuzeilen, keine fehlende, keine
  zusaetzliche, 49 eindeutige Bitnummern. Entfallene Bits 1,2,5,7,19,21,27,28,37 sind als
  nicht neu vergeben genannt (`gfx.cpp:112-152`); Bits 22,33,38,40,41,53..57 stammen aus
  `gfx.h:45-56`.
- **15 Umgebungsnamen mit Lesestelle und Wirkung** in eigener Tabelle (21 Fundstellen/16
  Aufrufe, s. o.).
- **HD_LAYER_MODEL als Bit 52, Default aus:** Bit 52 in `gfx.cpp:166`, Tabelleneintrag
  `:220`, `hdLayerModelOn()` `:277-279`, Default aus (Maske startet 0, `:243`, Kommentar
  `:274-276`); bei Bit 52 loescht `hdDebugMaskBuild()` die sieben Alpha-Bits 16,45,46,47,
  48,49,51 (`gfx.cpp:256-259`). Verweis auf `docs/MASKEN-MODELL.md:116`; Entfernen als
  Koljas Entscheidung gekennzeichnet.

## 3. Gegen den Code geprueft und berichtigt

- **`HD_LEGACY_CAMX` entfernt:** Der alte Eintrag behauptete einen Schalter, den es im
  Code nicht mehr gibt. `grep -RIn 'HD_LEGACY_CAMX' scummvm/fork/engines/scumm` liefert 0
  Treffer; weder `getenv` noch Bit vorhanden. Die Zeile ist gestrichen und der Grund im
  Doku-Abschnitt Diagnose vermerkt.
- **`HD_DUMP_AT` berichtigt:** nicht „Einzelaufnahme nach n Bildern“, sondern Spielzeit-
  Schwelle (`VAR_TIMER_TOTAL >= Wert`, Ersatz `_hdFrameCount`; `gfx.cpp:2844-2856`) und
  Laufende bei `Wert+70` (`scumm.cpp:3342-3348`).
- **`HD_DUMP_SEQ`** ist Bit 34 (`gfx.cpp:203`), wird scharf geschaltet beim Laden des
  Zielraums (`room.cpp:371-385`) bzw. nach `startScene` (`scumm.cpp:3396`); der
  Gesundheitscheck liest zusaetzlich direkt `getenv("HD_DUMP_SEQ")` (`scumm.cpp:3325`).
  Beides so dokumentiert, statt „erst ab dem Raumsprung“.
- **`hd_fg.log`:** Spalten und Nenner gegen `gfx.cpp:3365-3377` geprueft;
  `von8bit = visW * visH` (`:3373`). Die alte Formulierung „8-Bit-Pixel / 8-Bit-Pixel“ ist
  durch die tatsaechlichen Felder ersetzt.
- **`hd_skip.log`:** altes Beispiel `hd_off_until` existiert im Code nicht
  (`grep -RIn 'hd_off_until' scummvm/fork/engines/scumm` = 0). Tatsaechliche Gruende:
  `draw ...` (`gfx.cpp:820-827`), `smush` (`:2560-2562`), `vis leer ...` (`:2832-2835`),
  `capture-skip inv=1 ...` (`:6367-6371`).
- **Protokolldateien:** Schreibstellen mit Datei:Zeile ergaenzt (`room.cpp:405-408`,
  `gfx.cpp:3368-3376`, `object.cpp:707-712`, `actor.cpp:2578-2582`,
  `hd_object_manager.cpp:284-287`, `:380-384`); Pfad im Code ist
  `/opt/data/projects/comi-hd/work/dumps/`.
- **Gesundheitscheck:** Zaehlerbedingung `geschrieben && _hdComposite.w > 0 &&
  _hdComposite.h > 0` (`gfx.cpp:6487-6492`), `fatalError()` (`scumm.cpp:3324-3335`);
  `aufnahme_wache.sh` Rueckgabe 2 (`harness/aufnahme_wache.sh:57-62`).
- **Pruefwerkzeuge:** Die fuenf alten Eintraege `harness/hd_anteil.py`,
  `harness/achtbit_check.py`, `harness/hd_check.py`, `harness/ausschnitt.sh`,
  `harness/einzel.sh` existieren weder im Baum noch in `git ls-tree HEAD harness/`
  (`find`/`git ls-files` = 0 Treffer). Sie sind durch vorhandene Werkzeuge ersetzt
  (`room_by_room.py`, `final_sweep.py`, `steps_room.py`, `steps_diff.py`, `shift_probe.py`,
  `crop_pair.py`, `make_steps_image.py`, `dumps.py`, `aufnahme_wache.sh`; alle per `ls`
  vorhanden). Keine Datei geloescht, nur die Doku-Tabelle berichtigt.
- **Diagnose-Bits:** `HD_TINT_8BIT` Bit 39 (`gfx.cpp:3264-3265`), `HD_SPY` Bit 40
  (`object.cpp:673`, `:707-712`; `actor.cpp:2573`, `:2578-2582`), `HD_TRACE_DRAW` Bit 41
  (`gfx.cpp:2479`, `:4792`, `:4827`; `object.cpp:673-674`, `:756`, `:1896`;
  `verbs.cpp:1076`, `:1290`), `HD_SKIP_SMUSH` direkte Variable
  (`smush/smush_player.cpp:1252-1254`).

## 4. Nebenbefund (nicht geaendert, nur fuer die naechsten Laeufe)

Einige Bitnamen werden ausserhalb von `gfx.cpp` noch direkt per `getenv` gelesen statt
ueber `hdDbgBit()`:

- `HD_SPY`: `hd_object_manager.cpp:274` (steuert `hd_missing.log`; im Doku-Abschnitt
  Diagnose ausdruecklich vermerkt).
- `HD_TRACE_INVKEY`: `input.cpp:645`, `:677`.
- `HD_TRACE_INVOPEN`: `script_v6.cpp:1079`; `script_v8.cpp:274`, `:319`.
- `HD_TRACE_EFFEKT`: `script_v8.cpp:753`, `:1122`; `palette.cpp:825`, `:1062`.
- `HD_SCROLL_TEST`: `script_v6.cpp:1474`; `scumm.cpp:4110`.

Damit gilt der eine Masken-Leseweg fuer den Aufbau in `gfx.cpp`; diese Aufrufer sind
eigene `getenv`-Stellen ausserhalb des Auftrags und wurden nicht angefasst.

## 5. Builder-Hinweis

Nur Dokumentation und Bericht geaendert, kein Build und keine Messung noetig. Zu pruefen
ist hoechstens, ob die genannten Zeilen in `gfx.cpp`, `gfx.h`, `scumm.cpp`, `room.cpp`,
`object.cpp`, `actor.cpp`, `verbs.cpp`, `hd_object_manager.cpp`, `smush_player.cpp` und
`harness/aufnahme_wache.sh` im gemergten Stand gleich geblieben sind.
