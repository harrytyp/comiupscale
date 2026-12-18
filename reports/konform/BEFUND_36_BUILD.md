# BEFUND 36 BUILD – Text hinter HD-Objekt: frische Laeufe, Entscheidung Reihenfolge

**Stand:** Branch `issue36-text-objekt`, Lane `/opt/data/worktrees/comi-build`,
Basis `origin/main` `e1adfbf1` (fast-forward von `b888da35`, Codebaum identisch zu
`25390558`; `git diff --stat 25390558 origin/main -- scummvm/fork` leer).
Kein Quelltext, kein `hd/`, `config/`, `scripts/`-Produktionsdatei und kein
Produktionspack geaendert; kein neuer `getenv`-Schalter. Binary
`scummvm/fork/build-x11/scummvm` sha256
`1b25db7290bb92579d9b97a199a784d3422dd0b05af9e008732f021046cd758d`.
Das frische Lane-Verzeichnis hatte kein `build-x11`; die Build-Konfiguration und
Objekte wurden aus dem Haupt-Repo (gleicher Codebaum) uebernommen. `ccache` fehlt
im PATH (`build-lane.sh` scheitert mit `ccache: not found`), danach direkt
`cd scummvm/fork/build-x11 && flock /opt/data/projects/comi-hd/autopilot/build.lock
make -j1`: **rc=0** (304 Objekte uebersetzt + `LINK scummvm`).

## Ergebnis (Zahl)

- **Gefundener verdeckender Fall:** Raum 9, offenes Inventar (Spielstand 16,
  FIFO `room 9`, `key i`, `gmove 140 208`), Hover-SAY **„Heliumballons“**
  (`JEV SAY: x=320 y=400 color=19 ... Heliumballons`). Mit `hdfontoff=true` in
  beiden INI-Sektionen liegt der Text im 8-Bit-`r`-Dump (640 Pixel) und fehlt im
  HD-`h`-Dump vollstaendig (**0 Textpixel**, verdeckt **2561 Pixel** in der
  HD-Textflaeche).
- **Verdeckendes Objekt:** `obj=114 inventory-bg-object`, HD-Textur
  `hd/objects/0003_inventory-bg-object_0000.png` (2560x1888, `hdperf: lade objekt
  obj=114 room=3 state=0 ... w=2560 h=1888 call=render-raumobj`), im Log
  `F=51 DRAW objekt obj=114 hd=(0,0) 8bit=(0,0) sz=(2560x1888)`,
  `F=51 INV-BLAST obj=114 art=inv room=3 img=1 pstate=0 ... loaded=1 skip=0`,
  `F=51 INVBOARD overlay deferred=1 surf=2560x1888 pos=(0,0) room=9 frame=51`;
  Zaehler `F=30 step2.5 objects: loaded=2 skipped=2 culled=7`,
  `F=30 step2.5b blast-inventory: loaded=6 skipped=0`,
  `F=30 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4140408`.
- **Vergleich ohne das verdeckende Objekt:** temporaere `hd`-Kopie mit
  `object_map[114].suppress=true` und `rooms={}`. `suppress=true` allein wirkt
  im 2.6c-Brettpfad nicht (`isSuppressed` wird nur in 2.5/2.5b abgefragt,
  `gfx.cpp:4144,4412`; 2.6c `gfx.cpp:5641` fragt es nicht), deshalb wurde 114 in
  derselben temporaeren Kopie zusaetzlich aus `rooms` genommen (Produktions-`hd/`
  unberuehrt). Ergebnis: **2561 Textpixel sichtbar** im HD-Bild
  (`F=86 INVBOARD signal obj114 ... surf=0 deferred=0`).
- **Schaltervergleich:** `HD_LAYER_MODEL=1` gegen ohne ergibt im selben Fall
  eine **bytegleiche** HD-Aufnahme (`sha256 90b2cf72...` in beiden Laeufen) und
  **0 sichtbare Textpixel / 2561 verdeckt**. Der Schalter aendert die 2.6b-Maske
  bzw. UI/HD-Objekt-Reihenfolge, nicht den nach 2.6b laufenden 2.6c-Brettschritt.

Messung mit `measure_issue36_text_cover.py`, Textflaeche HD (1280x960)
`(400,760)-(880,880)` (= 8-Bit `(200,380)-(440,440)`), Textfarbe `255,211,83`,
Toleranz 55:

| Lauf | Datei/Frame | sha256 | Textpixel in Box | verdeckt |
|---|---|---|---:|---:|
| `open_8off` (hdfontoff, Brett da) | `h00006` F=51 | `90b2cf7200219dce391d32e7b20a95d56f715ba6bb5e4a1f66d64b98af1e1126` | **0** | 2561 |
| `open_8off` 8-Bit-Referenz | `r00006` F=51 | `f3b183dd949290640201d1f557ca8f5dfbf10b2b821502d189305d44538c6b9a` | **640** bbox `(225,407,388,435)` | – |
| `open_8off_noboard` (ohne 114) | `h00013` F=86 | `f162db2761e93065c2bd1a310a1f9a386225d383def4a554ad60186c41c6af25` | **2561** bbox `(450,768,777,871)` | 0 |
| `open_8off_layer` (`HD_LAYER_MODEL=1`) | `h00006` F=51 | `90b2cf7200219dce391d32e7b20a95d56f715ba6bb5e4a1f66d64b98af1e1126` | **0** | 2561 |

Rohdumps und vollstaendige Logs: `/opt/data/projects/comi-hd/work/dumps/issue36-build/`;
kompakte Auszuege, Frames und SHA256 in
`reports/konform/issue36/repro/belege/`; Messausgabe
`reports/konform/issue36/repro/belege/messung.txt`; Läufe:
`reports/konform/issue36/repro/run_inventory_open.sh` (je Lauf exit 0).

## Entscheidung: Reihenfolge, nicht Puffer

Der 8-Bit-Fallback (`hdfontoff`) zeichnet die Glyphe in den 8-Bit-Hauptpuffer
(`charset.cpp:2146-2175`, Aufruf `string_v7.cpp`); dieser geht in Schritt 2 als
Vordergrund in `_hdComposite` ein. Schritt 2.6b schreibt die 8-Bit-UI
(`gfx.cpp:5508-5633`, enthaelt den Hover-Text) in das Komposit. **Danach** malt
Schritt 2.6c das HD-Inventarbrett deckend darueber (`gfx.cpp:5641-5694`,
`dstRow[mx] = pix` fuer Alpha>=128 in `:5658`), ohne 8-Bit-Rueckholung. Es wird
also kein Textpuffer spaeter ersetzt: der Text ist korrekt im 8-Bit-Puffer und
im Schritt-2/2.6b-Komposit, wird aber von einem spaeteren HD-Schritt (2.6c)
ueberdeckt. Der HD-Schriftweg (Schritt 2.7, `gfx.cpp:5804-5838`, `drawChar`
`:5828`) laeuft nach 2.6c und ist von diesem Fall nicht betroffen (vgl.
`BEFUND_TEXT_BIT52.md`).

## Negativkontrolle #32-Kandidat Raum 87 / Objekt 1366

Boot-Frame (`--boot-param=87`) hat `ROOM OBJ: oi=9 obj=1366 fl=0 state=0` und
`step2.5 objects: loaded=0 ... culled=6` (1366 als Nicht-FLOBJ state=0
uebersprungen). Mit `HD_JUMP_ROOM=87 HD_QUEUE_TEST=1366` wird Zustand 1 gesetzt
und gezeichnet:
`F=46 8BITDRAW oi=9 nr=1366 state=1`,
`F=46 DRAW raumobj obj=1366 room=87 state=0 hd=(448,352) 8bit=(112,88) sz=1440x256 surf=1440x256 fl=0`,
`F=60 step2.5 objects: loaded=1 ...`.
Der 8-Bit-Text bleibt im HD-Bild trotzdem sichtbar: Textpixel in Box
`(224,176)-(944,304)` (HD 1280x960) mit 1366 = **3512** (bbox `(468,234,943,275)`),
ohne 1366 = **3512**, verdeckt **0** (`h00025` sha
`ee9f140641e3f99322afdb5e9e5892263786175fb1cdcf5841e9906737189905`, `r00025` sha
`dbdbff21bfb129a8ba32efc8e748bc4462cb238a1802e62d36366ff3a8dcdffb`). Ursache:
Schritt 2.5 holt 8-Bit-Vordergrund im Objektkasten zurueck
(`gfx.cpp:4176-4211`), also auch die Textpixel. Der #32-Kandidat 1366 ist damit
kein Beleg fuer verdeckten Text; der positive Beleg ist das 2.6c-Inventarbrett
114 (Raum 9).

## Nicht angefasst

Kein Fix in `scummvm/`, `third_party/`, `psp/`, `src/`; kein neuer Schalter;
keine Assets/Produktionspack-Aenderung; `reports/konform/BEFUND_36.md` und
`reports/konform/issue36/repro/repro_issue36.sh` unveraendert. Issue #36 bleibt
offen (Beweisaufnahme, kein Sicht-Gate).
