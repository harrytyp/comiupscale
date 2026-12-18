# Debug-Features der HD-Engine

Stand: `origin/main` `08867b8d`, M1 bis M4 gemergt. Die HD-Boolean-Schalter laufen seit
M1 über die Bitmaske `HD_DEBUG` (`scummvm/fork/engines/scumm/gfx.cpp:103-109`, `:242-266`);
sie ändern nur das Verhalten für Aufnahmen und Diagnose, nie das Spiel selbst. In `gfx.cpp`
bleiben 15 Umgebungsnamen an 16 `getenv`-Aufrufen (21 `getenv`-Fundstellen im Quelltext,
davon 5 Kommentarzeilen); sie stehen unten vollständig mit Lesestelle. Bitnamen und
Bitnummern stammen unverändert aus `gfx.cpp:176-226`, die Bits aus `gfx.cpp:110-169` und
`gfx.h:45-56`.

## `HD_DEBUG`: die Bitmaske, einmal gelesen

- `HD_DEBUG` wird numerisch gelesen (`strtoul(v, nullptr, 0)`, dezimal oder hex mit `0x`),
  und die gelesene Zahl per OR in die Maske übernommen (`gfx.cpp:242-245`). Bit `n` hat den
  Wert `1ull << n`; die Maske ist `uint64`.
- Zusätzlich läuft `hdDebugMaskBuild()` über `hdDebugFlags[]` und setzt `f.bit`, wenn der
  Tabellenname als gesetztes Umgebungswort existiert (`gfx.cpp:246-249`). Beide Wege
  landen in derselben Maske; es gibt keinen zweiten Cache in `gfx.cpp`.
- `hdDbg(bit)` baut die Maske einmal in `static const` (`gfx.cpp:263-266`), `hdDbgBit(bit)`
  gibt denselben Wert nach außen (`gfx.cpp:270-272`). Wert- und Pfadschalter stehen
  einmalig im `HdEnvValues`-Cache (`gfx.cpp:307-350`).
- Entfallene Bits werden nicht neu vergeben: 1, 2, 5, 7, 19, 21, 27, 28 und 37
  (`gfx.cpp:112`, `:116`, `:118`, `:130`, `:132`, `:138`, `:139`, `:152`).
- Die Bits 22, 33, 38, 40, 41 und 53..57 stehen in `HdDbgBitExt` (`gfx.h:45-56`), alle
  übrigen im `HdDebugBit`/`HdDebugBit2` in `gfx.cpp:110-169`.

### Bitnamen aus `hdDebugFlags[]` (`gfx.cpp:176-226`)

Alle 49 Einträge, Nummer und Schreibweise wie in der Quelle:

| Bit | Name | Konstante | Zeile |
|---:|---|---|---|
| 0 | `HD_TRACE_SKIP` | `kHdDbgTraceSkip` | `gfx.cpp:177` |
| 3 | `HD_LOG_FLUSH` | `kHdDbgLogFlush` | `gfx.cpp:178` |
| 4 | `HD_FG_DIRTY` | `kHdDbgFgDirty` | `gfx.cpp:179` |
| 6 | `HD_TRACE_CURSOR` | `kHdDbgTraceCursor` | `gfx.cpp:180` |
| 8 | `HD_DUMP_STEPS` | `kHdDbgDumpSteps` | `gfx.cpp:181` |
| 9 | `HD_DUMP_FULL` | `kHdDbgDumpFull` | `gfx.cpp:182` |
| 10 | `HD_TRACE_ANIM` | `kHdDbgTraceAnim` | `gfx.cpp:183` |
| 11 | `HD_TRACE_MISSING` | `kHdDbgTraceMissing` | `gfx.cpp:184` |
| 12 | `HD_STATE_LOG_OFF` | `kHdDbgStateLogOff` | `gfx.cpp:185` |
| 13 | `HD_SCROLL_TEST` | `kHdDbgScrollTest` | `gfx.cpp:186` |
| 14 | `HD_DUMP_REF` | `kHdDbgDumpRef` | `gfx.cpp:187` |
| 15 | `HD_NO_ACTORMAP` | `kHdDbgNoActorMap` | `gfx.cpp:188` |
| 16 | `HD_MASK_ALLE` | `kHdDbgMaskAlle` | `gfx.cpp:189` |
| 17 | `HD_TRACE_66` | `kHdDbgTrace66` | `gfx.cpp:190` |
| 18 | `HD_TRACE_INVBOARD` | `kHdDbgTraceInvBoard` | `gfx.cpp:191` |
| 20 | `HD_REFRESH_ALWAYS` | `kHdDbgRefreshAlways` | `gfx.cpp:192` |
| 22 | `HD_TRACE_ACTORS` | `kHdDbgTraceActors` | `gfx.cpp:193` |
| 23 | `HD_TRACE_OBJ` | `kHdDbgTraceObj` | `gfx.cpp:194` |
| 24 | `HD_DUMP_MASK` | `kHdDbgDumpMask` | `gfx.cpp:195` |
| 25 | `HD_ACTOR_ROOM_GATE` | `kHdDbgActorRoomGate` | `gfx.cpp:196` |
| 26 | `HD_TRACE_LIMBS` | `kHdDbgTraceLimbs` | `gfx.cpp:197` |
| 29 | `HD_TRACE_CURSOR_RGB` | `kHdDbgTraceCursorRgb` | `gfx.cpp:198` |
| 30 | `HD_AUTO_SHOTS` | `kHdDbgAutoShots` | `gfx.cpp:199` |
| 31 | `HD_DUMP_BG` | `kHdDbgDumpBg` | `gfx.cpp:200` |
| 32 | `HD_DUMP_CLEAN` | `kHdDbgDumpClean` | `gfx.cpp:201` |
| 33 | `HD_TRACE_ARM` | `kHdDbgTraceArm` | `gfx.cpp:202` |
| 34 | `HD_DUMP_SEQ` | `kHdDbgDumpSeq` | `gfx.cpp:203` |
| 35 | `HD_CAPTURE_INV` | `kHdDbgCaptureInv` | `gfx.cpp:204` |
| 36 | `HD_DUMP_CURSOR` | `kHdDbgDumpCursor` | `gfx.cpp:205` |
| 38 | `HD_TRACE_EFFEKT` | `kHdDbgTraceEffekt` | `gfx.cpp:206` |
| 39 | `HD_TINT_8BIT` | `kHdDbgTint8Bit` | `gfx.cpp:207` |
| 40 | `HD_SPY` | `kHdDbgSpy` | `gfx.cpp:208` |
| 41 | `HD_TRACE_DRAW` | `kHdDbgTraceDraw` | `gfx.cpp:209` |
| 42 | `HD_NO_ROWSPAN` | `kHdDbgNoRowspan` | `gfx.cpp:210` |
| 43 | `HD_NO_CLIPMASK` | `kHdDbgNoClipmask` | `gfx.cpp:211` |
| 44 | `HD_MASK_SPY` | `kHdDbgMaskSpy` | `gfx.cpp:212` |
| 45 | `HD_CLIP_8BIT` | `kHdDbgClip8Bit` | `gfx.cpp:213` |
| 46 | `HD_NO_A0RESTORE` | `kHdDbgNoA0Restore` | `gfx.cpp:214` |
| 47 | `HD_NO_MASKW` | `kHdDbgNoMaskw` | `gfx.cpp:215` |
| 48 | `HD_NO_RING` | `kHdDbgNoRing` | `gfx.cpp:216` |
| 49 | `HD_NO_SHADOWBLEND` | `kHdDbgNoShadowBlend` | `gfx.cpp:217` |
| 50 | `HD_ALPHA_SPY` | `kHdDbgAlphaSpy` | `gfx.cpp:218` |
| 51 | `HD_NO_REST8` | `kHdDbgNoRest8` | `gfx.cpp:219` |
| 52 | `HD_LAYER_MODEL` | `kHdDbgLayerModel` | `gfx.cpp:220` |
| 53 | `HD_NO_OBJECTS` | `kHdDbgNoObjects` | `gfx.cpp:221` |
| 54 | `HD_NO_ACTORS` | `kHdDbgNoActors` | `gfx.cpp:222` |
| 55 | `HD_TRACE_INVKEY` | `kHdDbgTraceInvKey` | `gfx.cpp:223` |
| 56 | `HD_TRACE_INVOPEN` | `kHdDbgTraceInvOpen` | `gfx.cpp:224` |
| 57 | `HD_TRACE_INVVERBS` | `kHdDbgTraceInvVerbs` | `gfx.cpp:225` |

## `HD_LAYER_MODEL`: Bit 52, Default aus

- `HD_LAYER_MODEL` ist Bit 52 (`gfx.cpp:166`, Tabelleneintrag `:220`) und der eine
  Migrationsschalter (`docs/MASKEN-MODELL.md:116`). Er wird über `hdLayerModelOn()` aus
  derselben Maske gelesen (`gfx.cpp:277-279`).
- **Default aus:** Die Maske beginnt bei 0 (`gfx.cpp:243`); ohne Bit 52 bleibt das alte
  Sichtverhalten unverändert (`gfx.cpp:274-276`). Zum Setzen genügt entweder
  `HD_DEBUG=0x10000000000000` (Bit 52) oder `HD_LAYER_MODEL=1` über den Tabellennamen.
- **An:** `hdDebugMaskBuild()` löscht die sieben Alpha-Sonderfall-Bits 16 `HD_MASK_ALLE`,
  47 `HD_NO_MASKW`, 51 `HD_NO_REST8`, 46 `HD_NO_A0RESTORE`, 48 `HD_NO_RING`,
  49 `HD_NO_SHADOWBLEND` und 45 `HD_CLIP_8BIT` (`gfx.cpp:256-259`); die Regel `hdLayerAlpha`
  steht in `gfx.cpp:231-240`, die Reihenfolge UI über HD in `hdLayerUiOverHd`
  (`gfx.cpp:303-305`). Ein Entfernen des Schalters ist Koljas Entscheidung; diese Datei
  dokumentiert nur den Bestand.

## Verbliebene `getenv`-Aufrufe in `gfx.cpp` (15 Namen)

21 `getenv`-Trefferzeilen in `gfx.cpp`: 16 echte Aufrufe (15 literale Namen plus der
Tabellenlauf `getenv(f.name)` in `gfx.cpp:247`) und 5 Kommentarzeilen (`:269`, `:3218`,
`:4212`, `:5040`, `:5070`). Die 15 Namen und ihre Lesestellen:

| Variable | Lesestelle in `gfx.cpp` | Wirkung |
|---|---|---|
| `HD_DEBUG` | `:244` | Numerische Bitmaske, siehe oben; `strtoul` zur Basis 0. |
| `HD_TRACE_FG` | `:327` | Wert `x,y,w,h` (`:2218-2229`); schreibt je Bild Vordergrundanteil und Abweichung im 8-Bit-Fenster nach `hd_fg_region.log` (`:3324-3332`). |
| `HD_STATE_OFFSET` | `:328` | Wert `0` schaltet in V8 die Zustandsverschiebung `objState-1` ab; sonst gilt der Offset (`:2264-2275`). |
| `HD_DUMP_AT` | `:329` | Aufnahmeschwelle in Spielzeit (`VAR_TIMER_TOTAL >= Wert`, sonst Bildnummer; `:2844-2856`); beendet den Lauf bei `Wert+70` (`scumm.cpp:3342-3348`). |
| `HD_VERIFY_OBJECTS` | `:330` | Nichtleer/nicht `0`: schaltet in Debug-Builds die Objektprüfung (Größe, HD-Farbzahl, Lage) ein und schreibt `VERIFY` (`:4213-4253`). |
| `HD_CAPTURE_FRAME` | `:331` | Nichtleer und nicht `0`: Bildtakt ab `_hdCaptureArmFrame`, Schritt `HD_CAPTURE_STEP` (`:6394-6405`, `:6450-6453`). |
| `HD_CAPTURE_TIME` | `:332` | Nichtleer und nicht `0`: Spielzeit-Takt mit `HD_CAPTURE_MS` und `HD_CAPTURE_SKIP_MS` (`:6394-6405`, `:6427-6449`). |
| `HD_DUMP_DIR` | `:333` | Zielordner der Bildfolge; ohne Wert `/opt/data/projects/comi-hd/work/dumps/hd_seq` (`:6422-6424`). |
| `HD_DUMP_DIV` | `:334` | Teiler der Kompositaufnahme, Vorgabe 2, Wert > 0 gilt (`:6470-6477`); `1` schreibt volle Größe 2560x1920. |
| `HD_CAPTURE_STEP` | `:335` | Bildabstand im Bildtakt, Vorgabe 3, mindestens 1 (`:335-336`, `:6399-6401`). |
| `HD_CAPTURE_MS` | `:337` | ms-Abstand im Zeittakt, Vorgabe 45, mindestens 1 (`:337-338`, `:6402-6404`). |
| `HD_CAPTURE_SKIP_MS` | `:339` | Erste ms nach dem Sprung überspringen, Vorgabe 0 (`:339-340`, `:6438-6441`). |
| `HD_DUMP_MAX` | `:341` | Obergrenze der Bildfolge, Vorgabe 200 (`:341-342`, `:6465-6466`). |
| `HD_SPAN_MARGIN` | `:343` | Rand in 8-Bit-Pixeln um die sichtbare Span-Breite, Vorgabe 1 (`:343-344`, `:2505`, `:5052`, `:5104-5105`). |
| `HD_CLIP8_TOL` | `:345` | Toleranzradius in 8-Bit-Pixeln für `HD_CLIP_8BIT`, Vorgabe 1 (`:345-346`, `:2506`, `:5053`, `:5142-5154`). |

## Aufnahme und Reproduzierbarkeit (direkte Variablen außerhalb `gfx.cpp`)

| Variable | Lesestelle | Wirkung |
|---|---|---|
| `HD_FIXED_DELTA=<ms>` | `scumm.cpp:3236-3240` | Fester Zeitschritt pro Bild (>0). Ohne ihn hängt der Spielzustand an der Rechenlast; mit `20` liefern zwei verschiedene Engine-Builds dasselbe Bild. |
| `HD_JUMP_ROOM=<raum>` | `scumm.cpp:3374`, `:3395`; `room.cpp:341-343`, `:371-385` | Wechselt über `startScene` in den Raum, wie es das Spiel tut, und schaltet die Aufnahme scharf. |
| `HD_SAVE_SLOT` / `HD_LOAD_SLOT` | `scumm.cpp:3372-3373`, `:3382-3388` | Spielstand schreiben / laden (bei Bild 15). |
| `HD_EXIT_AFTER=<bilder>` | `scumm.cpp:3350-3356` | Beendet den Lauf nach n Bildern; prüft dabei die Aufnahme. |
| `HD_DUMP_AT=<bilder>` | `gfx.cpp:329`, `:2844-2856`; `scumm.cpp:3342-3348` | Aufnahmezeitpunkt und Laufende; Details in der `gfx.cpp`-Tabelle. |
| `HD_DUMP_SEQ` | Bit 34 (`gfx.cpp:203`); `scumm.cpp:3325` | Bildfolge ab scharfer Aufnahme (`_hdCaptureArmed`; `room.cpp:371-385`, `scumm.cpp:3396`). Der Gesundheitscheck liest zusätzlich direkt `getenv("HD_DUMP_SEQ")`. |
| `HD_DUMP_DIR` | `gfx.cpp:333`, `:6422-6424` | Zielordner der Bildfolge, siehe `gfx.cpp`-Tabelle. |
| `HD_SKIP_SMUSH=1` | `smush/smush_player.cpp:1252-1254` | Überspringt Zwischensequenzen, damit ein Aufnahmelauf direkt zum Spielverlauf kommt. |

Bildfolge-Takt und Grenzen stehen in der `gfx.cpp`-Tabelle: `HD_CAPTURE_FRAME`,
`HD_CAPTURE_TIME`, `HD_CAPTURE_STEP`, `HD_CAPTURE_MS`, `HD_CAPTURE_SKIP_MS`, `HD_DUMP_MAX`,
`HD_DUMP_DIV`.

### Gesundheitscheck der Aufnahme

Eine Bildfolge, die nicht entsteht, sieht wie ein Messergebnis aus, ist aber keins. Zwei
Sperren dagegen:

* **Engine.** Sie zählt jede geschriebene HD-Aufnahme (`_hdSeqWritten`; nur wenn die Datei
  geschrieben wurde und Breite sowie Höhe größer 0 sind, `gfx.cpp:6487-6492`). Endet der
  Lauf über `HD_EXIT_AFTER` oder `HD_DUMP_AT` und steht der Zähler auf 0, schreibt sie
  `HD_DUMP_SEQ ist gesetzt, aber keine einzige Aufnahme geschrieben (Raum .., Aufnahme scharf=..)`
  und beendet sich über `fatalError()` mit Rückgabewert 1 (`scumm.cpp:3324-3335`). Der
  Abbruch steht damit im Protokoll und im Exit-Code, nicht in einer stillen Leermessung.
* **Aufnahmeordner.** `harness/aufnahme_wache.sh <ordner> [mindestzahl]` prüft nach dem
  Lauf jede Datei: Kopfzeile vollständig, Breite und Höhe größer 0, Bilddaten nicht
  abgeschnitten (`harness/aufnahme_wache.sh:37-55`). Zu wenige brauchbare Bilder ergeben
  Rückgabewert 2 mit klarer Meldung (`:57-62`). Das fängt auch Läufe ab, die die Engine per
  `timeout` beendet. Beispiel für einen Messlauf:
  `harness/aufnahme_wache.sh work/dumps/hd_seq 60`.

Merksatz für die Auswertung: `comp=2560x0` in `HD DEBUG` heißt Höhe 0 und damit keine
Bildpunkte (`gfx.cpp:6281`, `:6487-6492`). Die Stufenaufnahmen tragen ihre Größe in der
Kopfzeile (`P6\n1280 0\n255\n` ist eine leere Fläche); `aufnahme_wache.sh` zählt solche
Dateien nicht als Bild (`harness/aufnahme_wache.sh:44-47`).

## Diagnose

Die alten Einzelvariablen sind Bits der `HD_DEBUG`-Maske (Bitnummern siehe Tabelle):

| Schalter | Bit | Wirkung und Lesestelle |
|---|---:|---|
| `HD_TINT_8BIT` | 39 | Färbt jedes Pixel, das aus der 8-Bit-Ebene gezeichnet wird, magenta (`gfx.cpp:3264-3265`). Zählt zusätzlich die Quelle in `hd_fg.log` (`gfx.cpp:3370-3375`). |
| `HD_SPY` | 40 | Schreibt jede gezeichnete 8-Bit-Textur mit: `OBJ` (`object.cpp:673`, `:707-712`) und `AKOS` (`actor.cpp:2573`, `:2578-2582`). Fehlende HD-Texturen mit Pfad schreibt `hd_object_manager.cpp:284-287` bzw. `:380-384`; diese Datei liest `HD_SPY` noch direkt per `getenv` (`:274`). |
| `HD_TRACE_DRAW` | 41 | Zeichnet Objekt-, Kostüm- und Verb-Zugriffe mit (`gfx.cpp:2479`, `:4792`, `:4827`; `object.cpp:673-674`, `:756`, `:1896`; `verbs.cpp:1076`, `:1290`). |
| `HD_SKIP_SMUSH` | kein Bit | Direkte Variable in `smush/smush_player.cpp:1252-1254`, siehe Aufnahmetabelle. |

`HD_LEGACY_CAMX` ist im Code nicht mehr vorhanden (kein `getenv` und kein Bit; der Schalter
aus Gruppe 3 ist mit M4 entfallen) und wird deshalb hier nicht mehr geführt.

## Protokolldateien

Die Engine schreibt die Dateien unter `/opt/data/projects/comi-hd/work/dumps/` (im
Projekt auch als `work/dumps/` bezeichnet):

| Datei | Inhalt |
|---|---|
| `work/dumps/hd_room.txt` | Tatsächlich geladener Raum, mit `"w"` neu geschrieben (`room.cpp:405-408`). Vor jedem Lauf löschen, sonst meldet sie einen alten Wert. |
| `work/dumps/hd_fg.log` | Je 30 Bilder: Raum, HD-Raum, `fgVon8bit`, `von8bit` (= `visW*visH`), Prozentwert, `xstart`, Kamera links und Quellenzähler Akteur/Objekt/sonstiges (`gfx.cpp:3365-3377`). |
| `work/dumps/hd_fg_region.log` | Nur mit `HD_TRACE_FG=x,y,w,h`: je Bild `fg`, `diff`, `total`, Rechteck, `xstart`, `clean` (`gfx.cpp:2208-2229`, `:3324-3332`). |
| `work/dumps/hd_spy.log` | Jede gezeichnete 8-Bit-Textur: `OBJ nr= state= x= y= w= h=` (`object.cpp:707-712`) bzw. `AKOS nr= frame= x= y=` (`actor.cpp:2578-2582`). |
| `work/dumps/hd_missing.log` | Fehlende HD-Texturen: `NOMAP` (nicht im Verzeichnis, `hd_object_manager.cpp:284-287`) oder `MISSING` (Verzeichnis ja, Datei nein, mit Pfad, `:380-384`). |
| `work/dumps/hd_skip.log` | Grund, warum eine Komposition ausfiel: `draw ...` (`gfx.cpp:820-827`), `smush` (`:2560-2562`), `vis leer ...` (`:2832-2835`), `capture-skip inv=1 ...` (`:6367-6371`). |

## Prüfwerkzeuge

| Werkzeug | Zweck |
|---|---|
| `harness/aufnahme_wache.sh` | Aufnahmeordner auf brauchbare PPM-Bilder prüfen, Rückgabe 2 bei Leermessung. |
| `harness/room_by_room.py` | Raum für Raum messen, Ergebnis sofort in eine CSV (`gleicher_frame.csv`). |
| `harness/final_sweep.py` | Aufnahmelauf mit Spielstand und `startScene`, je Raum derselbe Frame gegen 8-Bit. |
| `harness/steps_room.py` | Je Aufbaustufe die Abweichung zum 8-Bit-Bild desselben Frames messen. |
| `harness/steps_diff.py` | Unterschied einer Aufbaustufe: Anteil, Bereich, mittlere Farbe. |
| `harness/shift_probe.py` | Bester Versatz zwischen HD und 8-Bit. |
| `harness/bildfolge.py` | Aufruf: `python3 harness/bildfolge.py <ordner> [--csv <pfad>] [--json <pfad>] [--max-versatz N]`. Wertet h/r-Bildfolgen aus `<ordner>` oder `<ordner>/seq` aus: Flimmer-Mass je Bild (Luma-Wechsel > `SCHWELLE=25`, wo 8-Bit unveraendert bleibt) und bester Versatz je horizontalem Streifen (`bildfolge.py:1-33`, `:296-305`). |
| `harness/seq_metrics.py` | Aufruf: `python3 harness/seq_metrics.py <run-ordner>`. Duenner Wrapper um `bildfolge.werte_aus`; liest h/r-Bilder aus `<run-ordner>` oder `<run-ordner>/seq` und schreibt `<run-ordner>/seq_metrics.csv` und `<run-ordner>/seq_metrics.json` (`seq_metrics.py:1-27`). |
| `harness/crop_pair.py` | Ausschnitt zweier Aufnahmen (8-Bit gegen HD) nebeneinander legen. |
| `harness/make_steps_image.py` | 8-Bit-Aufnahme und zwei Aufbaustufen nebeneinander legen. |
| `harness/dumps.py` | PPM lesen, Kopfzeile/Größe prüfen, vergleichen und skalieren. |

Die Bildfolge-Werkzeuge teilen sich eine Rechnung: `harness/seq_metrics.py` ist ein
Wrapper um `bildfolge.werte_aus` (`harness/seq_metrics.py:14-27`). `harness/bildfolge.py`
schreibt mit `--csv` die Spalten `idx,frame,flimmer_px,flimmer_share,versatz_dx,
versatz_dy,versatz_uneinheitlich,strip_dx,strip_dx_std,md5_h,md5_r`
(`harness/bildfolge.py:55-59`, `:221-233`) und mit `--json` zusaetzlich Frame-Liste und
Zusammenfassung (`:235-292`); `seq_metrics.py` legt dieselben Daten unter
`<run-ordner>/seq_metrics.csv` und `<run-ordner>/seq_metrics.json` ab
(`reports/konform/BEFUND_BILDFOLGE_ZUSAMMEN.md:1-56`). Grenze: Beide rechnen auf
vorhandenen h/r-Bildfolgen; ob die zu messenden Raeume mit mindestens 30 Bildern
vorliegen, ist eine separate Messung.

## Merksätze aus den Messungen

- **Raumspur vor jedem Lauf löschen.** `hd_room.txt` wird erst beim Laden eines Raums mit
  `"w"` geschrieben (`room.cpp:405-408`); sonst meldet sie einen Raum, der nie geladen
  wurde.
- **Nenner prüfen.** Ein Vordergrundanteil von „6 Prozent" war falsch, weil 8-Bit-Pixel durch
  HD-Pixel geteilt wurden. Richtig ist der Anteil `fgVon8bit / von8bit` mit
  `von8bit = visW * visH` (`gfx.cpp:3370-3374`): 302080 / 307200 = 98,3 Prozent.
- **Ein Bild ist keine Messung.** Flimmern und Scrollfehler brauchen Bildfolgen
  (`HD_DUMP_SEQ`, Bit 34, `gfx.cpp:6362-6461`; `hd_fg.log` alle 30 Bilder, `:3365-3377`).
- **Signalfarbe schlägt Statistik.** `HD_TINT_8BIT` (Bit 39, `gfx.cpp:3264-3265`) sagt exakt,
  wo 8-Bit steht; jede Korrelation hat in dieser Arbeit Fehlalarme geliefert.
