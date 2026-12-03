# BEFUND 39 – Pfadtrenner-Kollision der HD-Pfade

**Ergebnis:** Der HD-Code baut Pfade intern mit `/`, uebergab sie aber mit
`Common::Path::kNativeSeparator` an `Common::Path`. Unter Windows ist das `\`; dadurch wurden die
vorhandenen `/` als literales Zeichen in einer Pfadkomponente escaped (`C:|\Games|\COMI|\hd`) und
`common/path.cpp` meldete die Kollision. Der Fix entfernt diesen Zwiespalt strukturell: HD-Pfade
werden aus `Common::Path`-Komponenten aufgebaut und intern ausschliesslich kanonisch mit `/`
gespeichert. Ein `replaceAll`-Pflaster ueber fremde Pfade gibt es nicht mehr.

## Ursache

`Common::Path(str, '\\')` behandelt `\` als Trenner. Ist `str` vorher mit `/` gebaut, sieht
`encode()` die kanonischen `/` als Zeichen *innerhalb* einer Komponente und escaped sie zu `|\`.
Beim spaeteren `toString('\\')` entsteht daraus die Warnung aus `common/path.cpp:112`:

```
Collision in path "C:|\Games|\COMI|\hd" with separator \
```

Der Base-Stand `5876cb1f` enthielt bereits den Commit `8fa8810b` („normalise HD paths"): ein
`hdNativePath()`-Helfer, der unter Windows per Schleife jedes `/` durch `\` ersetzte. Das ist
genau das laut Auftrag unerwuenschte `replaceAll`-Pflaster und deckte nur 7 Stellen ab;
`hd_font_manager`, `hd_object_manager`, `hd_batch_decode.h`, `hd_video_player`, `gfx`-Rest,
HQ-Audio und SMUSH-Video blieben offen.

## Aufrufstellen vorher (Stand HEAD `5876cb1f`)

| Datei:Zeile | Bauart |
|---|---|
| `engines/scumm/hd_asset_manager.h:35` | `hdNativePath()` ersetzt `/` durch `\` (Pflaster) |
| `engines/scumm/hd_asset_manager.cpp:55,71,118` | `Common::Path(hdNativePath(...), kNativeSeparator)` |
| `engines/scumm/hd_asset_manager.cpp:70` | `_hdPath + "/backgrounds"` |
| `engines/scumm/hd_costume_manager.cpp:71-73` | `_hdPath + "/costumes/..."` (buildCostumePath) |
| `engines/scumm/hd_costume_manager.cpp:119,303-304` | `Common::Path(hdNativePath(...), kNativeSeparator)` |
| `engines/scumm/hd_font_manager.cpp:81-84` | `_hdPath + "/fonts/..."` → `Common::Path(..., kNativeSeparator)` |
| `engines/scumm/hd_object_manager.cpp:59-66` | `_hdPath + "/objects..."` (buildObjectPath/buildLayerPath) |
| `engines/scumm/hd_object_manager.cpp:71,134-135` | `_hdPath + "/object_map.json"` → `kNativeSeparator` |
| `engines/scumm/hd_batch_decode.h:38` | `Common::Path(path, kNativeSeparator)` |
| `engines/scumm/hd_video_player.cpp:103,117-118,154` | Config/Sibling-Pfad bzw. MP4-Pfad mit `kNativeSeparator` |
| `engines/scumm/gfx.cpp:4970,4990,5177` | `Common::Path(hdNativePath(...), kNativeSeparator)` |
| `engines/scumm/scumm.cpp:1017-1040` | `hdPath` aus Config roh bzw. Sibling `gp + "/hd"` |
| `engines/scumm/imuse_digi/dimuse_bndmgr.cpp:191` | `hdPath + "/audio/..."` → `kNativeSeparator` |
| `engines/scumm/imuse_digi/dimuse_sndmgr.cpp:324` | `hdPath + "/audio/..."` → `kNativeSeparator` |
| `engines/scumm/smush/smush_player.cpp:1275-1314` | `gp + "/hd"`, `mp4Path + "videos/"`, `kNativeSeparator` |

## Fix

Neu: `engines/scumm/hd_path.h`

- `hdPathFromString()` zerlegt einen String an `/` **und** `\`, baut ihn mit
  `Common::Path::appendComponent()` aus Komponenten neu auf und erhaelt POSIX-/UNC-Wurzeln.
  Damit kann kein Trenner mehr als Literal in einer Komponente landen; kein `replaceAll` ueber
  fremde Pfade.
- `hdPathString()` liefert die kanonische Stringform (nur `/`).
- `hdPathJoin()` verbindet Basis und relativen Pfad ueber `Common::Path::join()`.

Die Manager speichern `_hdPath` jetzt kanonisch (`hdPathString()`), Unterpfade entstehen mit
`join()`/`appendComponent()`, und `FSNode`/`Common::Path` bekommen nur noch kanonische Pfade ohne
`kNativeSeparator`. `hdNativePath()` wurde entfernt.

## Aufrufstellen nachher

| Datei:Zeile | Bauart |
|---|---|
| `engines/scumm/hd_path.h:44-85` | `hdPathFromString/hdPathString/hdPathJoin` (Komponenten) |
| `engines/scumm/hd_asset_manager.cpp:50,55` | `_hdPath = hdPathString(path)`; `FSNode(hdPathFromString(_hdPath))` |
| `engines/scumm/hd_asset_manager.cpp:70,89,117` | `join("backgrounds")`; Datei via `join(name)`; `FSNode(hdPathFromString(bgPath))` |
| `engines/scumm/hd_costume_manager.cpp:74,118,294,298` | `join("costumes").appendComponent(filename)`; `hdPathString()`; `join("costumes")` |
| `engines/scumm/hd_font_manager.cpp:83,129` | `join("fonts").appendComponent(filename)`; `hdPathString()` |
| `engines/scumm/hd_object_manager.cpp:61,66,70,128,131` | `join("objects"/"objects_layers")`; `hdPathString()`; `appendComponent("object_map.json")` |
| `engines/scumm/hd_batch_decode.h:40` | `FSNode(hdPathFromString(path))` |
| `engines/scumm/hd_video_player.cpp:104,112,149` | Config via `hdPathFromString`; Sibling via `appendComponent("hd")`; MP4 via `hdPathFromString` |
| `engines/scumm/gfx.cpp:4971,4991,5178` | `FSNode(hdPathFromString(...))` |
| `engines/scumm/scumm.cpp:1018,1029` | Config via `hdPathString`; Sibling via `appendComponent("hd")` |
| `engines/scumm/imuse_digi/dimuse_bndmgr.cpp:192` | `join("audio").appendComponent(...)` |
| `engines/scumm/imuse_digi/dimuse_sndmgr.cpp:325` | `join("audio").appendComponent(...)` |
| `engines/scumm/smush/smush_player.cpp:1278,1284,1286,1305` | Config via `hdPathFromString`; Sibling `appendComponent("hd")`; `join("videos")` |

Verbliebene Treffer von `kNativeSeparator` in `scumm.cpp:1285,1293,2425` sind ausschliesslich
`toString(kNativeSeparator)` fuer Fehler-/Logausgaben, keine Pfadkonstruktion. In den HD-Dateien
gibt es keinen `kNativeSeparator` mehr.

## Beleg ohne Windows

Testprogramm: `reports/konform/issue39/path_collision_test.cpp`. Es setzt einen Log-Watcher auf
`Common::warning`, instanziiert `Common::Path` mit den Windows-artigen Pfaden
`C:/Games/COMI/hd`, `C:\Games\COMI\hd` und `C:/Games\COMI/hd` und zaehlt
`Collision in path`-Meldungen. Der „before"-Modus emuliert die alten Aufrufstellen
(`Common::Path(str, '\\')`), der „after"-Modus nutzt `Scumm::hdPathFromString()`.
`before`/`after` laufen als getrennte Prozesse, weil `Common::Path` die Warnung nur einmal pro
Prozess zeigt.

Build:
```
g++ -std=c++11 -DPOSIX -DUSE_SDL2 -DSDL_BACKEND \
    -Iscummvm/fork/engines -Iscummvm/fork \
    -I/opt/data/tmp/sdl-x11/include/SDL2 \
    -I/opt/data/local/comi-hd-repo/build/install/native-prefix/include \
    reports/konform/issue39/path_collision_test.cpp \
    scummvm/fork/build-x11/common/libcommon.a \
    scummvm/fork/build-x11/common/formats/po_parser.o \
    -lpthread -o /tmp/issue39_path_test
```

Ausgabe (`reports/konform/issue39/path_collision_output.txt`):
```
=== BEFORE (old pattern: Common::Path(builtWithSlash, "\\")) ===
mode: before
inputs:
  log: Collision in path "C:|\Games|\COMI|\hd" with separator \
  C:/Games/COMI/hd -> C:/Games/COMI/hd
  C:\Games\COMI\hd -> C:\Games\COMI\hd
  C:/Games\COMI/hd -> C:/Games\COMI/hd
collision warnings: 1
exit=1

=== AFTER (Scumm::hdPathFromString, components) ===
mode: after
inputs:
  C:/Games/COMI/hd -> C:\Games\COMI\hd
  C:\Games\COMI\hd -> C:\Games\COMI\hd
  C:/Games\COMI/hd -> C:\Games\COMI\hd
collision warnings: 0
exit=0
```

## Build und Lauf

Build im vorgegebenen Verzeichnis mit globalem Slot:
```
cd /opt/data/local/comi-hd-repo/scummvm/fork/build-x11 && \
  flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1
```
→ `MAKE_RC=0`, `LINK scummvm`.

Lauf unter Xvfb `:99` (`reports/konform/issue39/run_after.log`):
```
HD path from game-dir sibling: ./hd
HDAssetManager: HD mode ENABLED at ./hd
HdCostumeManager: 25302 HD costume frames available
HDAssetManager: Scanned ... backgrounds
HD: loaded bg for room 87 (2560x1920) scale=4
OBJQUEUE: 982 object textures queued for lazy loading
```
`Collision in path`: **0 Treffer**. Der Lauf wurde nach 60 s durch `timeout` beendet (`RUN_RC=124`,
also kein Absturz); HD-Modus, Hintergrund, Kostueme, Objekt-Queue und Audio-Pfad (`./hd/audio/...`)
wurden dabei aufgebaut.

## Fazit

- Alle HD-Pfadkonstruktionen im SCUMM-HD-Umfeld auditiert; die fünf gemeldeten Stellen waren nur
  ein Teil der Kandidaten.
- Gemischte Trenner sind strukturell unmoeglich: interne Strings kanonisch `/`, `Common::Path`
  aus Komponenten, keine `kNativeSeparator`-Uebergabe und kein `replaceAll`-Pflaster mehr.
- Reproduzierbarer Vorher/Nachher-Beleg liegt bei; Windows-Hardware war nicht noetig.
