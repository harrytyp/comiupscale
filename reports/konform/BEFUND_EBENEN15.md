# Befund Ebenen-15: Aufhebung des Inventar-Glitches #15 durch Bit 52?

Frage: Behebt die neue Ebenen-Reihenfolge hinter `HD_LAYER_MODEL`
(Masken-Bit 52) den Inventar-Glitch #15 (Inventar offen ueber der
Spielwelt)? Antwort in einem Satz mit Zahlen unten: **Ursache
Ebenen-Reihenfolge: nein** fuer die offene Inventar-Szene in Raum 9 –
im A-Lauf (alte Reihenfolge) ist die Ueberdeckung bereits 0 px, und
der B-Lauf (nur Bit 52) ist in allen offenen Frames pixelidentisch.

Lane `comi-b`, Branch-Stand `45d76253` (Baum identisch mit
`origin/main` `667cac14`, `git diff HEAD origin/main` leer), Beweis
aus zwei Laeufen mit demselben Lane-Binary
(`scummvm/fork/build-x11/scummvm`), einziger Unterschied `HD_DEBUG`.
Kein Code angefasst, kein Merge, kein Push. Issue #15 (und #37,
gleiche Szene) bleibt OFFEN; Sichtpaar-HTML liegt bei den Paaren.

## Wo die Reihenfolge entschieden wird

`hdLayerUiOverHd()` in `scummvm/fork/engines/scumm/gfx.cpp:291-293`
(`return hdLayerModelOn() && kHdLayerUi > kHdLayerHdObjekte`, IDs
30/40 in `gfx.cpp:277-278`). Angewendet in `drawDirtyScreenParts`
(`gfx.cpp:823`): aus = Verb/Text vor Hauptbild+HD (`gfx.cpp:824-830`),
an = Verb/Text nach dem HD-Komposit (`gfx.cpp:879-886`); im Komposit
faellt Schritt 2.6b seine `hdAlphaMask`-Ausnahme
(`gfx.cpp:5417`, nur wenn `!hdUiOverHd26b`). Das Inventarbrett selbst
zeichnet Schritt 2.6c (`gfx.cpp:5442`) unbedingt nach 2.6b/Raumobjekten
– diese Stelle fragt die Reihenfolge nicht ab. Bit 52:
`gfx.cpp:167`, Tabelle `gfx.cpp:219`, Maskenbau `gfx.cpp:236-254`,
`hdLayerModelOn()` `gfx.cpp:265-266`. Default aus, unveraendert.

## Messweg und eine Abweichung vom Briefing

Briefing-Weg `sicht.sh 15 9` mit `SICHT_CMD=inv` wurde zuerst gefahren
(Lane-Binary, `HD_DEBUG=0`): Das Brett oeffnet dort nicht. Beleg:
`INVENTORY 1 invScript=0` (`run/hd_state.log`, F=35), `FRAMESTATE`
danach durchgaengig `inv=0`, Bretttextur-Vergleich aller 32 Frames
geschlossen (Abweichung >40 auf ~4,01 Mio. deckenden px). Grund wie
in #37 vermerkt: Im per `--boot-param` betretenen Raum setzt
`runInventoryScript` mit Skript 0 nichts in Gang
(`scumm.cpp:3580-3590`).

Deshalb der bewahrte #37-Weg (Skript
`reports/sicht/ebenen15/run_ebenen15.sh`, gleiche Env-Liste in beiden
Laeufen, nur `HD_DEBUG` variiert): Save Slot 16 laden (Raum 26),
FIFO `room 9`, FIFO `key i` (danach `FRAMESTATE inv=1`, Raum 9),
Voll-Dumps (`HD_DUMP_DIV=1`). Die Trace-/Capture-Namen in der Env
sind in beiden Laeufen gleich gesetzt und aendern kein Zeichen;
renderwirksam differiert nur Bit 52 (`0` gegen `4503599627370496`).

Messdefinition, vor dem B-Lauf festgelegt (`measure_board.py`):
erster offener Frame; Ueberdeckung = Pixel im deckenden Bereich der
HD-Bretttextur (`0003_inventory-bg-object_0000.png`, 2560x1888 bei
(0,0), Alpha>=128: 4.136.000 px) mit RGB-Summenabweichung >40 gegen
die Textur, ausserhalb der fuenf Symbolboxen (HD x=(100,190,280,370,
460)*4, y=720, 320x224) und ausserhalb der Cursorbox (280,124,
320x224; `CURSOR_HD` im Log beider Laeufe). Paar-Zahlen wie
`sicht.sh`/`audit.py`: Korrelation und Anteil Pixel mit Summen-Diff
>25 (`diff_share`).

## Zahlen (vorher festgelegt: A > 0 px, B = 0 px erwartet)

| Lauf | `HD_DEBUG` | Basis | Korrelation | abweichung_pixel | diff_share | >40 auf Brett: gesamt | ausserhalb Symbole | ausserhalb Symbole+Cursor |
|---|---|---|---|---|---|---|---|---|
| A (`aus/`) | 0 | h00004/r00004 | 0,954 | 727863 | 0,148084 | 98630 | 2913 | **0** |
| B (`an/`) | 4503599627370496 | h00004/r00004 | 0,954 | 727863 | 0,148084 | 98630 | 2913 | **0** |

Die 2913 px ausserhalb der Symbole liegen vollstaendig in der
Cursorbox (deckt sich mit der #37-Messung 2913 Cursor-px von 98630);
die mittlere Abweichung auf dem Brett ausserhalb Symbole+Cursor
betraegt exakt 0,0 (max. 0, kein einziges Pixel >0).

Direkter A/B-Vergleich gleicher Frame-Indizes: In allen offenen
Frames (h00004 bis h00016, 8-Bit-Eingabe `r` jeweils identisch) ist
auch `h` pixelidentisch – **0 px Differenz**. Kontrolle, dass Bit 52
in derselben Szene ueberhaupt wirkt: In den geschlossenen Frames
h00000-h00002 differiert `h` mit Bit 52 um je 282731 px bei `r` = 0
(BBox x 208..1483, y 924..1627, also Weltbereich, nicht Brett). Die
fuenf Symbolboxen sind im geschlossenen Frame in 4 von 5 Boxen
A/B-identisch (Box x=100: 1631 px) – kein Hinweis, dass Bit 52
gebildete Symbole im geschlossenen Zustand weg- oder zuschaltet.

`harness/regress.py` (Haupt-Repo, Baseline
`/opt/data/projects/comi-hd/harness/baseline.json`): nach dem
A-Lauf Exit 0 und nach dem B-Lauf Exit 0, jeweils „33 Baseline,
38 jetzt, 5 neu (19, 30, 65, 66, 67), keine Regression“.

## Schluss

**Ursache Ebenen-Reihenfolge: nein.** Die Erwartung „A > 0, B = 0“
trifft nicht ein: A ist bereits 0, B aendert am offenen Brett nichts
(0 px in 13 offenen Frames). Das passt zum Codebefund `gfx.cpp:5442`:
Das Brett liegt in Schritt 2.6c unbedingt ueber Raumobjekten und
8-Bit-Diff, unabhaengig von Bit 52. Grenze: Gemessen ist die im
Briefing benannte offene Szene (Raum 9, Save 16, wie #37); das
zweite #15-Symptom „Inventarsymbole bluten ins geschlossene Spiel“
wurde nicht als Brett-Ueberdeckung gemessen (nur A/B-Boxen oben) und
bleibt, wie #15/#37 selbst, Koljas Sichtentscheidung. Ohne sein Ja
kein Schliessen (Score in diesem Lauf: keine Zahl; Beleglage fuer
bis zu zwei Issues).

## Artefakte

- `reports/sicht/ebenen15/aus/` und `an/`: `hd.png`, `8bit.png`,
  `8bit_nativ.png`, `diff.png`, `messung.txt`, `ausrichtung.txt`,
  `meta.json`, `index.html` (UEber `sicht_html.py` gebaut).
- `reports/sicht/ebenen15/run_ebenen15.sh`, `measure_board.py`;
  Roh-Dumps unter `run-aus/`, `run-an/` (uncommittet belassen).
- Nicht angefasst: `hd/`, `config/object_map.json`, Assets,
  `docs/RENDER-RULES.md` Regeln 1/2, Default von Bit 52, kein neuer
  `getenv`-Schalter. Fremd-dirty
  `reports/konform/issue56/run_56_measure.sh` nicht angefasst.
