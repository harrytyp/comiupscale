# Befund M5: die fuenf Dateien ausserhalb von gfx.cpp an die eine Maske (Masken-Rest)

Ausgangsstand `63b56388` (Branch `m4-daten`), Lane `/opt/data/worktrees/comi-b`.
Kein Push, kein Merge. Grundlage: `docs/MASKEN-MODELL.md` (Abschnitt Grenzen:
"0 `getenv` im Zeichenweg. Erlaubt bleiben: ein `HD_DEBUG`-Bitmaskenwert,
einmal gelesen, und der Aufnahmekanal."). Vorbild Etappe 1 (`BEFUND_M1.md`).

## Zaehhlung vorher / nachher (HD-Debug-`getenv`, Aufnahmekanal zaehlt nicht)

| Datei | vorher | nachher | Rest nachher |
|---|---|---|---|
| `object.cpp` | 5 (`HD_SPY`, `HD_TRACE_DRAW` x2, `HD_NO_OBJECTS`, `HD_TRACE_INVVERBS`) | **0** | 0 `getenv` gesamt |
| `actor.cpp` | 5 (`HD_TRACE_ACTORS` x3, `HD_NO_ACTORS`, `HD_SPY`) | **0** | 0 `getenv` gesamt |
| `verbs.cpp` | 11 (`HD_TRACE_INVKEY` x8, `HD_TRACE_DRAW` x2, `HD_TRACE_INVVERBS`) | **0** | 0 `getenv` gesamt |
| `script.cpp` | 5 (`HD_TRACE_EFFEKT` x2, `HD_TRACE_INVOPEN` x2, `HD_TRACE_INVKEY`) | **0** | 5 = nur `JEV_NO_DEBUGGER` (Harness, unveraendert) |
| `room.cpp` | 1 (`HD_TRACE_ARM`) | **0** | 5 = Aufnahmekanal (`HD_CAPTURE_ROOM` x2, `HD_JUMP_ROOM` x2, `HD_LOAD_SLOW_MS`) |
| **Summe** | **27** | **0** | Ziel `27 -> 0` erreicht |

`gfx.cpp`: 17 `getenv(`-Aufrufe vorher und nachher (nie mehr). Die
Tabelleneintraege in `hdDebugFlags`: 44 -> **49** (die fuenf neuen Namen als
Zeilen; die literal im Code stehenden `getenv("...")`-Namen bleiben 15, die
fuenf neuen werden von der vorhandenen Schleife ueber `f.name` gelesen).

## Umbau

- Zugang: `bool hdDbgBit(uint64 bit);` in `gfx.h`, Definition in `gfx.cpp`
  neben `hdDbg()` (`return hdDbg(bit);`). Kein zweiter Leseweg, kein zweiter
  Cache: die Maske wird weiterhin einmal in `hdDbg()` gebaut
  (`hdDebugMaskBuild`), danach nur gelesen. Alle fuenf Dateien sehen die
  Deklaration bereits ueber `scumm.h` -> `gfx.h`; kein neuer Include.
- Die zehn von ausserhalb gefragten Bits stehen jetzt als Enum `HdDbgBitExt`
  in `gfx.h` (eine Wahrheit statt zwei: die fuenf vorhandenen Nummern
  unveraendert uebernommen - `HD_TRACE_ACTORS` 22, `HD_TRACE_ARM` 33,
  `HD_TRACE_EFFEKT` 38, `HD_SPY` 40, `HD_TRACE_DRAW` 41 - und die fuenf
  fehlenden neu: `HD_NO_OBJECTS` 53, `HD_NO_ACTORS` 54, `HD_TRACE_INVKEY` 55,
  `HD_TRACE_INVOPEN` 56, `HD_TRACE_INVVERBS` 57). In den privaten Enums in
  `gfx.cpp` ersetzen Kommentarzeilen die fuenf umgezogenen Eintraege; keine
  Nummer wird neu vergeben oder umnummeriert. Kein neuer Schaltername.
- Die 27 Aufrufe sind ersetzt (`getenv("...") != nullptr` bzw. nacktes
  `getenv("...")` -> `hdDbgBit(kHdDbg...)`). Die `static const bool`-Zeilen
  bleiben `static const bool` mit derselben Initialisierungssemantik (Maske
  einmal gebaut, dann gelesen). Einzige bewusste Semantikaenderung, wie in
  M1 festgelegt: die frueher pro Aufruf lesenden Stellen (verbs/script/room,
  nicht-`static`) sehen jetzt ebenfalls die einmal gebaute Maske; eine
  Umgebungsaenderung zur Laufzeit wirkt nicht mehr nach.
- Nicht umgezogen (Aufnahmekanal/Harness, unveraendert): `JEV_NO_DEBUGGER`,
  `JEV_CMD_FIFO`, `HD_CAPTURE_ROOM`, `HD_JUMP_ROOM`, `HD_LOAD_SLOW_MS`,
  `HD_DUMP_*`, `HD_LOAD_SLOT`.
- `HD_LAYER_MODEL` (Bit 52), sein Default (aus) und alle Zeichenpfade sind
  unangetastet. `docs/MASKEN-MODELL.md`, `docs/RENDER-RULES.md`, `hd/`,
  `config/object_map.json`, Assets und `release/` ebenfalls.

## Diff-Nachweis (Zeichenweg unberuehrt)

`git diff` der fuenf Dateien: 54 geaenderte Zeilen, **jede** enthaelt
`getenv(` oder `hdDbgBit(` - keine Zeile aus einem Zeichen-, Objekt- oder
Kompositpfad. In `gfx.cpp` nur: Enum-Kommentarzeilen (Umzug nach `gfx.h`),
fuenf Tabellenzeilen und `hdDbgBit()`; in `gfx.h` nur Enum + Deklaration.

## Trace-Gleichheit (Raum 9, `autopilot/sicht.sh`)

Gleicher Lauf vorher (Binary vor dem Umbau, `make`-Stand `63b56388`) und
nachher (Lane-Binary): `HD_DUMP_SEQ=1 HD_TRACE_INVKEY=1 HD_TRACE_DRAW=1
HD_TRACE_ACTORS=1`, `--boot-param=9`. Gezaehlt in `hd_state.log` (Zeilen mit
dem Praefix), beide Laeufe 33 h-Frames:

| Praefix | vorher | nachher |
|---|---|---|
| `INVKEY` | 195 | 195 |
| `ACTORS` | 7760 | 7760 |
| `DRAW8` | 377 | 377 |
| `DRAWHC` | 377 | 377 |
| `8BITDRAW` | 2 | 2 |
| `INITACTOR` | 83 | 83 |
| `INVVERB` / `INVOPEN` / `EFFEKT` | 0 / 0 / 0 | 0 / 0 / 0 |

Zeilenzahl je Trace-Praefix gleich. Ehrlich dazu: `INVVERB`/`INVOPEN`/
`EFFEKT` haben in diesem Leerlauf (kein Inventar-Klick) in beiden Laeufen
0 Zeilen - die Gleichheit ist fuer diese drei Schalter hier nur 0=0, kein
lebender Treffer. Uebrige Praefixe ausserhalb der Trace-Schalter differieren
laufzeitbedingt (`hdperf` +11, `DRAW`/`TRACE41` je +1 am Abbruchrand).
Eingangsgleiche Frames: `r*.ppm` indexgleich in den Frames 0..3, dort ist
auch `h*.ppm` md5-identisch (4/4); der Indexvergleich ueber alle 33 Frames
ist wie in M1-M4 phasenbedingt nicht indexgleich. Sichtpaar-Korrelation:
vorher 0.942, nachher 0.943, beide "sicher".

## Build und Regress

- `make -j4` in `scummvm/fork/build-x11`: Exit 0 (`LINK scummvm`).
- `harness/regress.py` (Haupt-Repo
  `/opt/data/projects/comi-hd/harness/regress.py`, Baseline
  `/opt/data/projects/comi-hd/harness/baseline.json`, Aufruf aus
  `/opt/data/local/comi-hd-repo`): Exit 0, "33 Baseline, 38 jetzt,
  5 neu (19, 30, 65, 66, 67), keine Regression" - wie in M1-M4.

## Score-Zahlen

Keine Bewegung, wie im Auftrag festgelegt (Vorarbeit): diese Aenderung
fasst keine Issues, keine HD-Objekte und keine State-Dateien an; die
Score-Zahlen bleiben 26 / 982 / 790. Sie raeumt den letzten zweiten
Leseweg ausserhalb `gfx.cpp` ab (zehn Schalternamen, ein Leseweg) und
macht den Weg frei fuer den Folgelauf (A-Probe Bit 52, danach Schliessen
nach Koljas Ja) - beides haengt an Koljas Entscheidung zum Layer-Modell,
nicht an diesem Lauf.

Nicht angefasst: `docs/MASKEN-MODELL.md`, `docs/RENDER-RULES.md`, Default
von `HD_LAYER_MODEL`, alle Zeichenpfade, Bit 52 selbst, `hd/`, Assets,
`release/`, `config/object_map.json`. Nichts geloescht, keine neue Datei
ausser diesem Bericht, keine Umbenennung, keine Formatierung fremder
Zeilen. Sicht-Laeufe liegen unter `reports/sicht/m5vorher` bzw.
`m5nachher` im Haupt-Repo (uncommittet).
