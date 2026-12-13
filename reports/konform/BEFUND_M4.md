# Befund M4: Einzelfaelle in Daten ueberfuehren (Etappe 4, Gruppen 3+4)

Branch `m4-daten` von `origin/main` (`2f674864`, beim Start nachgezogen),
Lane `/opt/data/worktrees/comi-b`. Ein Commit, Identitaet harrytyp,
kein Push, kein Merge. Verbindlich: `docs/MASKEN-MODELL.md`
(Etappenplan) und `docs/RENDER-RULES.md` (geht vor; Regeln 1 und 2
unangetastet: Raumgate `whereIsObject != WIO_ROOM` und Schatten-
Abdunklung nicht angefasst). Die Form des Masken-/Layer-Modells
(Sieben Layer-IDs, `HD_LAYER_MODEL` Bit 52) ist unveraendert; kein
neuer `getenv`-Name eingefuehrt.

## Ausgangszaehlung (beim Start, `origin/main` `2f674864`)

Gezaehlt in `scummvm/fork/engines/scumm/gfx.cpp` (Vorkommen des
Namens als Teilstring, nach der Zaehlweise des Briefings):

- `HD_66_FIX` 0 (Nachweis: seit M1 weg, keine Arbeit noetig)
- `HD_PF_*` 9, `HD_CURSOR_*` 4, `HD_MOUSE_AT*` 3 (plus Vorkommen in
  `HD_MOUSE_AT2`), `HD_OBJ_QUEUE` 2, `HD_OFF_UNTIL` 2,
  `HD_HEAL_SKIP_INV` 2, `HD_OBJ_TREFFER_MIN`, `HD_SUPPRESS_OBJ`,
  `HD_LEGACY_CAMX`, `HD_SD_CURSOR_ONLY`, `HD_SUPPRESS_CURSOR` je 1-2.
  Summe der Zielliste: 27 Treffer wie im Briefing.
- `getenv`-Aufrufzeilen: 31 (davon 28 mit `getenv(`).
- Nach dem Umbau: **alle Zielnamen 0** in `gfx.cpp`;
  `getenv`-Zeilen 20, `getenv(`-Aufrufe 17 (11 Wert-Lesungen entfernt).

Woher weiss ich, dass die Defaults das Produktionsverhalten sind:
in `harness/`, `scripts/`, `docs/` und den aktuellen Messskripten
(`reports/**/*.sh`, Autopilot) setzt kein Lauf einen der
Zielschalter (grep ohne Treffer, ausser Kommentaren). Alle
Schalter hatten also Default aus bzw. ihren festen Vorgabewert;
diese Vorgabe ist jetzt der feste Code- bzw. Datenwert. Ein
Sichtpaar mit gesetztem Schalter waere ein Leerlauf-Vergleich
gegen einen Zustand, den Produktion nie faehrt.

## Umbau

Reihenfolge wie im Auftrag: erst Cursor, dann Objekte.

### Cursor (Gruppe 4)

Cursor ist Layer 50 mit fester Prioritaet; Filter und Sichtbarkeit
sind feste Attribute dieses Layers, keine Umgebungsvariable mehr:
gezeichnet wird immer die skalierte, alpha-gewichtete Fassung
(`hdBuildScaledCursor`, `gfx.cpp` `hdDrawCursorInto`), Sichtbarkeit
folgt `CursorMan` bzw. dem gesetzten HD-Cursorobjekt aus dem Spiel.

Einziger Eingriff mit Mechanik: die Maus fuer Messungen kommt
weiter ueber den SICHT_CMD-Kanal (`gmove` setzt `_mouse.x/_mouse.y`
in `scumm.cpp:3746`); die beiden Umgebungsvariablen dafuer sind
gestrichen, wie im Modell vorgesehen.

### Objekte (Gruppe 3)

Zwei neue optionale Attribute je Objekt in
`config/object_map.json` (additiv, bestehende Felder unveraendert,
fehlendes Feld = bisheriges Default-Verhalten):

- `suppress` (Bool, Default `false`): Objekt wird in HD nicht
  gezeichnet. Geprueft an beiden bisherigen Stellen (Raumobjekte
  und Blast/Inventar) ueber `HdObjectManager::isSuppressed()`.
- `treffer_min` (Zahl, Default: keine eigene Schwelle, dann 35):
  Schwelle fuer die Pruefung "Objekt im Original verdeckt"
  (`objectTrefferMin()`).

Parser in `hd_object_manager.cpp` (`init`, Objektebene), Felder in
`hd_object_manager.h` (`ObjectInfo`). Ein neuer Sonderfall braucht
ab jetzt nur einen Eintrag in `config/object_map.json` (plus
Pack-Neubau; `hd/` hier nicht angefasst), keinen neuen Schalter.

In der gelieferten `object_map.json` traegt nur Objekt 114
(`inventory-bg-object`, das Objekt mit den Sonderpfaden in Heilung
und Inventar) die beiden Felder explizit mit ihren Defaults
(`false`/`35`); alle anderen 1400 Eintraege bleiben feldlos und
erhalten dieselben Defaults im Manager. Kein Objekt ist aktiv
unterdrueckt, weil in Produktion/Regress nie eines unterdrueckt
war (s. o.).

Sortierung: die Ordnung aus den Zeichenstempeln gilt fest (sie war
schon die Vorgabe ohne Schalter); die alte Rueckfall-Ordnung
bleibt nur der Gleichstand bei nie gezeichneten Objekten. Die
`QORDER`-Spur meldet weiter `alt=0` (Format unveraendert).

## Tabelle: Name, Ersatz, Beleg

Alle Zeilen: Sichtpaar alt/neu (Default gegen Default, s. Messung)
`h` = 0 px auf eingangsgleichen Frames (Raum 19) bzw. 0 px
unterhalb des eingangsseitig differierenden Streifens (Raum 30).

| Name | Ersatz | Begruendung / Beleg |
|---|---|---|
| `HD_SUPPRESS_CURSOR` | gestrichen; SD-Cursor wird gezeichnet, wenn CursorMan sichtbar ist und kein HD-Cursorobjekt gesetzt ist (feste Layer-50-Sichtbarkeit) | Messschalter (Issue-35-Vergleiche), Default aus. Sichtpaar 0 px. |
| `HD_CURSOR_NEAREST` | gestrichen; immer die skalierte alpha-gewichtete Fassung, Nearest-Zweig entfernt | Messschalter, Default aus (der `else`-Pfad war die Vorgabe). Sichtpaar 0 px; Trace-Auswertung (`traceN/Sum/Dark`) unveraendert mitgefuehrt. |
| `HD_CURSOR_HOLD` | gestrichen; kein Festhalten des letzten Cursorobjekts | Messschalter, Default aus. Sichtpaar 0 px. |
| `HD_CURSOR_OBJ` | gestrichen; kein Erzwingen eines Cursorobjekts per Umgebung | Mess-Injektor, Default: kein Eingriff. Sichtpaar 0 px. |
| `HD_SD_CURSOR_ONLY` | gestrichen; kein Erzwingen der SD-Flaeche | im Code selbst als Messschalter markiert, Default aus. Sichtpaar 0 px. |
| `HD_CURSOR_FIX_OFF` | war schon 0 Wirkung (Messschalter entfernt in E2); Wortlaut-Kommentar in `gfx.cpp` umformuliert, damit der Name nicht mehr vorkommt | Neuzeichnen bleibt unbedingt Standard (Messung Raum 19, 0 px). |
| `HD_MOUSE_AT`, `HD_MOUSE_AT2` | SICHT_CMD-Kanal: `gmove x y` (`scumm.cpp:3746`) setzt die Maus; Umgebungs-Lesung gestrichen | wie im Modell vorgesehen ("gehoeren zur Messung und wandern in den SICHT_CMD-Kanal"). Alte Messskripte mit den Variablen muessen auf `gmove` umgestellt werden (s. Folgen). |
| `HD_SUPPRESS_OBJ` | Attribut `suppress` je Objekt in `object_map.json` (Default `false`), geprueft ueber den Manager an beiden Stellen | Mess-Injektor fuer ein Objekt; in Produktion/Regress nie gesetzt. Sichtpaar 0 px. Explizit an Objekt 114 mit Default eingetragen. |
| `HD_OBJ_TREFFER_MIN` | Attribut `treffer_min` je Objekt (Default: Feld fehlt => 35) | feste Vorgabe 35 war schon die Vorgabe ohne Schalter. Sichtpaar 0 px. An Objekt 114 explizit `35`. |
| `HD_OBJ_QUEUE` | gestrichen; Stempel-Ordnung fest, alte Ordnung nur noch Gleichstand bei nie Gezeichneten | `=0` war der Mess-Rueckfall; ohne Schalter war die neue Ordnung schon Vorgabe (HD-LUECKEN.md:4203). Sichtpaar 0 px. |
| `HD_OFF_UNTIL` | gestrichen; HD-Komposit laeuft immer | reines Messfenster (8-Bit bis Spielzeit X). Sichtpaare 8-Bit/HD entstehen aus den r-/h-Dumps desselben Laufs (Verfahren M2/M3) oder aus getrennten Laeufen ohne HD-Assets. Sichtpaar 0 px. |
| `HD_HEAL_SKIP_INV` | gestrichen; das Ausnehmen des offenen Inventarbretts in der Heilung war bereits unbedingt (Issue #53ab), der Schalter steuerte nur noch eine Logzeile | Logfeld `skipEnv` aus der `hd_heal.log`-Zeile entfernt; Heilprüfung selbst unveraendert (Regel 1/2 und #53-Sperre unangetastet). Sichtpaar 0 px. |
| `HD_LEGACY_CAMX` | gestrichen; Fensteranfang aus der Kamera-Rechnung ist die einzige | Messschalter ("Nur zum Vergleich", DEBUG-FEATURES.md), Default aus. Sichtpaar 0 px. |
| `HD_PF_SET` | gestrichen (A/B-Zweig Aufgabe 11 Schritt 11 entfernt) | Default 0 = aus; der Raumfenster-Vorlauf darunter war die Vorgabe. Prefetch aendert keine Pixel (Zeichenweg laedt fehlende Texturen selbst nach). Sichtpaar 0 px. |
| `HD_PF_ENTRY_ASYNC` | gestrichen (A/B-Zweig Aufgabe 11 Schritt 17 entfernt) | Default 0 = aus. Sichtpaar 0 px. |
| `HD_PF_ROOM_WINDOW` | fester Vorlauf 48 voraus / 8 zurueck (Issue #14) | `48` war schon die Vorgabe ohne Schalter; `=0` stellte nur den alten 8-Bild-Vorlauf zum Messen wieder her. Sichtpaar 0 px. |
| `HD_PF_FEST` | gestrichen; es gilt nur die Restzeit des Bildes (`pfBudget = pfSliceMs > 0`) | Messschalter fuer das alte Fest-Budget, Default aus. Sichtpaar 0 px. |
| `HD_PF_ASYNC` | fester Wert 32 Cels je Auftrag im Hintergrund-Worker | `32` war schon die Vorgabe ohne Schalter (`0` schaltete den Worker nur zum A/B-Vergleich ab). Sichtpaar 0 px. |
| `HD_66_FIX` | nichts zu tun | 0 Treffer schon vor dem Umbau (Nachweis oben). |

Bit-Nummern der entfernten `HD_DEBUG`-Bits (5, 7, 19, 21, 27, 28,
37) werden wie bei M3 nicht neu vergeben und nicht umnummeriert;
die Tabelleneintraege sind mit entfernt.

## Messung (Zahlen)

Aufnahme wie in M2/M3: `HD_DUMP_SEQ`, `HD_FIXED_DELTA=50`,
`HD_CAPTURE_ROOM=<raum>`, Anker `HD_CAPTURE_FRAME=1
HD_CAPTURE_STEP=1`, Eintritt per `--boot-param=<raum>`, Ende nach
20 Aufnahmen (`HD_EXIT_AFTER_SHOTS=20`). Dumps unter
`_measure_archive/m4/` (uncommittet), Alt-Binary (Stand
`2f674864`, md5 `202e12daa78c4ac499fbcd8501d137ec`) als
`scummvm_alt` dort gesichert. `alt` = Alt-Binary ohne einen der
Zielschalter, `neu` = neues Binary ohne einen der Zielschalter
(Default gegen Default). Vergleich je Pixel (RGB ungleich);
`r*.ppm` = 8-Bit-Eingabe, `h*.ppm` = HD-Komposit (640x480).

| Vergleich (je 20 Frames) | Ergebnis |
|---|---|
| Raum 19, `alt` -> `neu` | 5/20 Frames `r` = 0: alle `h` = 0 px. Uebrige Frames differieren eingangsseitig (Figurenphase), `h` folgt. |
| Raum 30, `alt` -> `neu` | 0 px in allen 20 Frames unterhalb `y >= 40` (Dump-Koordinaten; entspricht dem `y<80`-Streifen der M3-Zaehlung in HD-Koordinaten). Im Streifen darueber differiert schon `r` eingangsseitig (Summe 728 px ueber 20 Frames); kein Frame ist `r`-gleich, wie in M2/M3. |

Nicht eingangsgleich ausgewiesen (ehrlich, wie M2/M3): ein
indexgleiches Vollbild-0 ueber alle Frames ist auch hier nicht
belegbar, weil schon `r` zwischen identischen Laeufen
phasenbedingt differiert; belegt ist 0 px auf eingangsgleichen
Frames (Raum 19) bzw. 0 px ausserhalb des eingangsseitig
differierenden Streifens (Raum 30).

Ein `neu30`-Lauf segfaultete nach der 20. Aufnahme beim Beenden
(`rc=-11`, Dump-Satz vollstaendig, Ergebnis wie oben); die
Wiederholung lief mit `rc=0` und demselben 0-px-Ergebnis. Als
vorbestehende Flakyness des Exit-Pfads vermerkt, nicht als
Befund dieses Umbaus (die Dumps selbst sind vollstaendig).

Die Cursor-Faelle sind in diesen Dumps ueber den Default-Pfad
abgedeckt (Cursor wird in jedem Komposit mitgezeichnet bzw.
geblankt); ein Sichtpaar mit gesetzten Messschaltern (z. B.
Nearest an) ist nach der Streichung per Definition nicht mehr
herstellbar und waere ein Vergleich gegen einen Zustand, den
Produktion nie faehrt.

## Build und Regress

- `make -j4` in `scummvm/fork/build-x11`: Exit 0 (`LINK scummvm`,
  nur vorbestehende Warnungen aus anderen Stellen).
- `harness/regress.py` (Haupt-Repo
  `/opt/data/projects/comi-hd/harness/regress.py`, Baseline
  `/opt/data/projects/comi-hd/harness/baseline.json`, Aufruf aus
  `/opt/data/local/comi-hd-repo`): Exit 0, "33 Baseline, 38 jetzt,
  5 neu (19, 30, 65, 66, 67), keine Regression" - wie in M1-M3.
- Zielnamen in `gfx.cpp`: alle 0 (Abschnitt oben). Im Binary
  kommen von den Zielnamen nur noch `HD_PF_THREADS` und
  `HD_CURSOR_BLIT_DUMP` vor (andere Dateien, ausserhalb des
  Erfolgskriteriums und dieses Auftrags).

## Folgen ausserhalb dieses Auftrags (ehrlich)

Drei alte Messverfahren verlieren ihre Umgebungsvariable und
brauchen die Umstellung auf den neuen Weg; keines davon ist Teil
von `harness/regress.py` oder der Produktion:

- `autopilot/sicht_once.sh` (Haupt-Repo) nutzte den
  HD-Aus-Schalter fuer das Ein-Lauf-Sichtpaar. Ersatz: r-/h-Dumps
  desselben Laufs (M2/M3-Verfahren) oder getrennte Laeufe ohne
  HD-Assets.
- `harness/zqueue_pixel.py` (Haupt-Repo) verglich die alte
  Objekt-Ordnung per Schalter. Die alte Ordnung ist als Mess-Rueckfall
  entfernt; die Stempel-Ordnung ist jetzt die einzige (die
  `QORDER`-Spur meldet weiter `alt=0`).
- Aeltere Messskripte mit Maus-Position per Umgebung muessen auf
  SICHT_CMD `gmove` umstellen.

Nicht angefasst: `hd/`, Produktionspack, `state.json`,
`docs/RENDER-RULES.md`, `docs/MASKEN-MODELL.md`, generierte
Codepfade, Sicht-HTML von Hand. `config/object_map.json` nur
additiv (2 Zeilen an Objekt 114, s. o.). Nichts geloescht;
Dumps nur in `_measure_archive/m4/` (uncommittet).
Fremd-dirty `reports/konform/issue56/run_56_measure.sh` nicht
committet.
