# Befund M3: Zeichenreihenfolge aus Layer-IDs (Etappe 3, Gruppe 2b)

Branch `m3-layer` von `origin/main` (`df7c30ba`, beim Start nachgezogen),
Lane `/opt/data/worktrees/comi-b`. Ein Commit, Identitaet harrytyp,
kein Push, kein Merge. Verbindlich: `docs/MASKEN-MODELL.md`
(Etappenplan) und `docs/RENDER-RULES.md` (geht vor; Regeln 1 und 2
unangetastet: Raumgate und Schatten-Abdunklung nicht angefasst).

## Umbau (nur `gfx.cpp`, `gfx.h`, `gfx_gui.cpp`)

- Sieben Layer-IDs als `enum HdLayerId` (`gfx.cpp:280`): 0 `CLEAN_BG`,
  10 `SZENE_8BIT`, 20 `AKTEURE`, 30 `HD_OBJEKTE`, 40 `UI`, 50 `CURSOR`,
  60 `SCHRIFT` (`gfx.cpp:287`). Keine Schicht ueber `SCHRIFT`.
- Eine einzige Ableitung der Reihenfolge:
  `hdLayerUiOverHd()` (`gfx.cpp:298`, Deklaration `gfx.h:38`):
  `hdLayerModelOn() && kHdLayerUi > kHdLayerHdObjekte`. Kein
  Zeichenweg fragt einen der beiden alten Schalter mehr; alle Stellen
  fragen nur diese Ableitung.
- `drawDirtyScreenParts` (`gfx.cpp:854`): an = Hauptbild, HD-Komposit,
  dann Verb/Text; aus = alte Reihenfolge exakt (Verb, Text, Hauptbild,
  HD). Die Komposit-Sperre bei offenem Hauptmenue/Quit-Prompt faellt
  mit derselben Ableitung (UI 40 ueber HD 30), wie frueher hinter dem
  GUI-Schalter.
- Cel-Flags (`gfx.cpp:2393`, Feld `uiOverHd` statt `ebenenFix`):
  Schritt 2.6b (`gfx.cpp:5455`) faellt damit die `hdAlphaMask`-
  Ausnahme und stempelt den 8-Bit-Diff auch ueber HD-Objekte
  (Actor-BBox-Schutz bleibt); Schritt 2.6e (`gfx.cpp:5661`) spielt
  das offene GUI-Rechteck ueber dem Komposit wieder auf. Schritt 2.7
  (Schrift) ist unveraendert und bleibt oben.
- `gfx_gui.cpp:2515` (`showMainMenu`): das Menue-Flag wird vor dem
  ersten Menue-Zeichnen gesetzt, wenn `hdLayerUiOverHd()` gilt -
  derselbe Leseweg wie in `gfx.cpp`, kein eigener `getenv` mehr
  (Datei enthaelt vorher genau diesen einen Aufruf; die
  `FORBIDDEN_SYMBOL_EXCEPTION_getenv` ist mit entfernt).
- `HD_EBENEN_FIX` und `HD_GUI_OVER_HD` sind gegenstandslos: Enum-Bits
  1 und 2 und beide Tabelleneintraege entfernt (Bits werden nicht neu
  vergeben und nicht umnummeriert, `gfx.cpp:110`-Umfeld). Gezaehlt:
  vorher 5 + 4 = 9 Stellen mit diesen Namen in `gfx.cpp`, nachher
  **0** in `gfx.cpp`, `gfx_gui.cpp`, `gfx.h` (ueber alle `*.cpp`/`*.h`
  in `scummvm/` ebenfalls 0). Kein neuer `getenv`-Name; migriert auf
  den bestehenden `HD_LAYER_MODEL` (Bit 52). Zeilen mit dem Wort
  `getenv` in `gfx.cpp`: 31 (unveraendert, die beiden Namen standen in
  der Bit-Tabelle, nicht in `getenv("...")`-Literalen); Literal-Namen
  weiter 26, Tabelleneintraege 53 -> 51.
- `HD_LAYER_MODEL`-Default bleibt **aus** (Auftrag Schritt 4, bis
  Kolja die Sichtpaare gesehen hat). Ohne das Bit ist das Verhalten
  das alte; die Alpha-Regel aus Etappe 2 bleibt unveraendert dahinter.

## Messung (Zahlen)

Aufnahme wie in M2/M2b: `HD_DUMP_SEQ`, `HD_FIXED_DELTA=50`,
`HD_CAPTURE_ROOM=<raum>`, Anker `HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1`,
Eintritt per `--boot-param=<raum>`, Ende nach 20 Aufnahmen
(`HD_EXIT_AFTER_SHOTS=20`). Dumps unter `_measure_archive/m3/`
(uncommittet), Alt-Binary (Stand `df7c30ba`, md5
`6f176575f0fe280d6dfe97510db43623` vor dem Umbau) als `scummvm_alt`
dort gesichert. Laeufe je Raum (20 Frames): `alt` = Alt-Binary mit
`HD_EBENEN_FIX=1 HD_GUI_OVER_HD=1` (alter Weg), `neu` = neues Binary
mit `HD_LAYER_MODEL=1`, `aus` = neues Binary ohne Schalter,
`sw` = neues Binary mit den beiden alten Schaltern. Vergleich je
HD-Pixel (RGB ungleich, 1280x960); `diff_share` = abweichende Pixel
/ Gesamtpixel. Wie in M2 zaehlt je Frame, ob die 8-Bit-Eingabe
(`r*.ppm`) identisch ist; die uebrigen Frames differieren schon
eingangsseitig phasenbedingt (Kontrollbefund der Etappen 2/2b).

| Vergleich (je 20 Frames) | Ergebnis |
|---|---|
| Raum 19, `alt` -> `neu` (Sichtpaar alter Weg / Layer-Modell) | 5/20 Frames `r` = 0: alle `h` = 0 px, **diff_share 0,0000**. Uebrige Frames differieren eingangsseitig (Figurenphase, BBox um die Figur), `h` folgt. |
| Raum 30, `alt` -> `neu` | **0 px in allen 20 Frames** unterhalb `y >= 80` (HD-Koordinaten), diff_share dort 0,0000. Im Streifen `y < 80` Summe 5.884 px; derselbe Streifen differiert eingangsseitig in `r` (116-194 px je Frame), wie in M2. Kein Frame ist `r`-gleich. |
| Raum 19, `aus` -> `neu` (Wirkung der neuen Reihenfolge) | Auf den 5 `r`-gleichen Frames je **122 px** in `h` (Summe 610), BBox (1054,412)-(1061,439). Der Layer-Lauf ist also kein Leerlauf. |
| Raum 30, `aus` -> `neu` | Unterhalb `y >= 80`: je **5.392 px** in allen 20 Frames (Summe 107.840), konstant; das ist die Wirkung von UI ueber HD in diesem Raum. `alt` (`alt`->`aus`) zeigt dieselbe Groesse (5.392/Frame), der alte Weg macht also genau das, was das Layer-Modell jetzt ableitet. |
| `aus` -> `sw` (neues Binary, alte Schalter allein) | Raum 19: auf den 12 `r`-gleichen Frames `h` = 0. Raum 30: unterhalb `y >= 80` 0 px in allen 20 Frames. Die beiden alten Schalter wirken im neuen Binary nicht mehr (gegenstandslos). |
| Textfall (Satztext-Pixel, unteres Band `y >= 85 %`, R>180, G>150, B<130, R-B>60) | Raum 19: `alt` = `neu` = `aus` = `sw` = **1.985 in allen 20 Frames**. Raum 30: **949 = 949 = 949 = 949**. Schrift liegt in beiden Faellen ueber allem, unveraendert. |

Nicht eingangsgleich ausgewiesen (ehrlich, wie M2): ein indexgleiches
Vollbild-0 ueber alle Frames ist in Raum 19/30 mit dieser Aufnahme
nicht belegbar, weil schon `r` zwischen identischen Laeufen
phasenbedingt differiert; belegt ist 0 px auf eingangsgleichen Frames
(Raum 19) bzw. 0 px ausserhalb des eingangsseitig differierenden
Streifens (Raum 30). Der Menue-Fall (Schritt 2.6e / Komposit-Sperre)
ist in den Leerlauf-Frames von Raum 19/30 nicht geoeffnet; seine
Bedingung ist dieselbe eine Ableitung (`actorFlags.uiOverHd`,
`gfx_gui.cpp:2515`), codegleich zum gemessenen 2.6b-Pfad.

## Build und Regress

- `make -j1` in `scummvm/fork/build-x11`: Exit 0 (`LINK scummvm`, nur
  vorbestehende Warnungen aus anderen Stellen).
- `harness/regress.py` (Haupt-Repo, Baseline
  `/opt/data/projects/comi-hd/harness/baseline.json`): Exit 0,
  "33 Baseline, 38 jetzt, 5 neu (19, 30, 65, 66, 67),
  keine Regression" - wie in M1/M2/M2b. Default bleibt aus, die
  bestehenden Sichtpaare sind vom Umbau unberuehrt.

Nicht angefasst: `hd/`, `config/object_map.json`, Produktionspack,
`state.json`, `docs/RENDER-RULES.md`, `docs/MASKEN-MODELL.md`,
generierte Codepfade, Sicht-HTML von Hand. Nichts geloescht;
Dumps nur in `_measure_archive/m3/` (uncommittet). Fremd-dirty
`reports/konform/issue56/run_56_measure.sh` nicht committet.
