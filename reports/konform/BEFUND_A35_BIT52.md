# Befund A35-Bit52: Cursor-Glitch #35 vor erstem Klick — Ebenen-Reihenfolge?

Frage: Haengt der Cursor-Glitch #35 (sichtbar beim Start / nach
Rueckkehr in Raum 9, weg nach dem ersten Klick) an der
Ebenen-Reihenfolge hinter Bit 52? Antwort in einem Satz mit Zahlen
unten: **Ursache Ebenen-Reihenfolge: nein** — im Cursorbereich ist
der A/B-Unterschied (Bit 52 aus/an) in allen 15 r-identischen
Frames 0 px (< 20 px Schwelle), obwohl Bit 52 in derselben Szene
global 20703 px veraendert.

Lane `comi-b`, Branch-Stand `f671ebd6`, Beweis aus zwei Laeufen mit
demselben Lane-Binary (`scummvm/fork/build-x11/scummvm`,
2026-12-13 17:21; Engine seit M5 `d2aef534` unveraendert,
`git diff d2aef534 HEAD -- scummvm/fork/engines/` leer), einziger
renderwirksamer Unterschied `HD_DEBUG`. Kein Code angefasst, kein
Merge, kein Push, kein GitHub-Kommentar. Issue #35 bleibt OFFEN;
Sichtpaar-HTML liegt bei den Paaren.

## Wo die Reihenfolge fuer den Cursor entschieden wird

`hdLayerUiOverHd()` in `scummvm/fork/engines/scumm/gfx.cpp:303-304`
(`hdLayerModelOn() && kHdLayerUi(40) > kHdLayerHdObjekte(30)`, IDs
`gfx.cpp:289-292`). Angewendet in `drawDirtyScreenParts`
(`gfx.cpp:835`): aus = Verb/Text vor Hauptbild+HD (`gfx.cpp:836-842`),
an = Verb/Text nach dem HD-Komposit (`gfx.cpp:891-898`). Bit 52:
Definition `gfx.cpp:166`, Tabelle `gfx.cpp:220`, Maskenbau
`gfx.cpp:242-261`, `hdLayerModelOn()` `gfx.cpp:277-279`. Default
aus, unveraendert.

Der Cursor wird davon nicht erreicht: Er wird in Schritt 2.9 des
Komposits unbedingt zuletzt gezeichnet — SD-Flaeche
`gfx.cpp:5746-5747`, HD-Objekt-Cursor `gfx.cpp:5775-5822`
(`_hdCursorObject == 105`, `hdPackState(_hdCursorImage)`) — und
fragt `hdUiOverHd` nicht ab. Nach dem Komposit wird nur der
Systemcursor neu gezeichnet (`gfx.cpp:874-877`). Bit 52 ordnet
Verb/Text (40) gegen HD-Objekte (30) neu; der Cursor (Layer-ID 50,
`gfx.cpp:291`) steht in beiden Stellungen schon oben.

## Messweg und eine Abweichung vom Briefing

Briefing-Weg `sicht.sh 35 9` mit `gmove` steht in diesem Worktree
nicht (`autopilot/sicht.sh` existiert hier nicht; nur als
uncommittete Datei im Haupt-Repo). Gefahren wurde der bewahrte
Weg der Vorgaenger (#37/ebenen15/text-bit52, Skript
`reports/sicht/a35-bit52/run_a35.sh`, gleiche Env-Liste in beiden
Laeufen, nur `HD_DEBUG` variiert): Save Slot 16 laden (Raum 26),
FIFO `room 9`, FIFO `gmove 320 100`, Voll-Dumps. Das ist zugleich
das zweite #35-Symptom (Glitch nach Raumwechsel zurueck in
Raum 9). **Kein Klick, kein `key`, kein `inv`** — gesendete
Befehle je Lauf nur `room 9`, `gmove 320 100`, `dump`
(`sent_commands.log`). `gmove` setzt `_mouse.x/y`
(`scumm.cpp:3746-3752`) ohne Klick; 320,100 (640x480-Raum) liegt
weg vom Verb-/Inventarbereich. Nach gmove: `FRAMESTATE mx=320
my=100 inv=0 verb=0x0` in beiden Laeufen (kein Satz-/Hotspottext),
`CURSOR_HD obj=105 mpos=(320,100) hdPos=(1144,300) sz=(320x224)`.

Messdefinition, vor den Laeufen festgelegt (`measure_a35.py`):
Cursorbereich aus dem Paar selbst (CURSOR_HD-Zeile nach gmove).
Deckende Hand im HD-Asset 105 (320x224, installiert):
BBox x108..171, y64..139 (2768 px Alpha>=128, am installierten
Asset nachgezaehlt wie `BEFUND_35d.md`); Messbox = BBox + 32 px
Rand (x1220..1347, y332..471). Primaermetrik: Pixel in der Box
mit Summe |dRGB| > 75 zwischen `h_aus` und `h_an`, nur gleiche
Frame-Indizes mit `r_aus == r_an` exakt. Schwelle vorher:
> 200 px = ja, < 20 px = nein. `diff_share` wie `sicht.sh`
(r LANCZOS auf h, Anteil > 25).

## Zahlen (Schwelle vorher: >200 ja / <20 nein)

| Lauf | `HD_DEBUG` | Basis | Korrelation | abweichung_pixel | diff_share | Mittel h |
|---|---|---|---|---|---|---|
| A (`aus/`) | 0 | h00004/r00004 | 0,935 | 801172 | 0,162999 | 40,82 |
| B (`an/`) | 4503599627370496 | h00004/r00004 | 0,937 | 734042 | 0,149341 | 40,62 |

- **Cursorbereich A/B: 0 px** (Summe |dRGB| > 75) in allen 15
  Frames mit exakt identischem `r` nach gmove (h00004–h00013,
  h00015–h00017, h00020, h00021); auch in der ganzen
  320x224-Assetbox 0 px. Je Stellung 19 r-Frames nach gmove,
  15 davon beidseitig identisch (>= 10 gefordert), Bilder nicht
  schwarz (Mittel ~40,8 > 20).
- Cursor-Anwesenheit im Dump: Die deckenden Pixel des Assets
  `0003_system-cursor-icon_0001` (Alpha>=255, 2768 px) sind in
  `h00004` beider Laeufe pixelgenau enthalten (2768/2768,
  Differenz 0) — derselbe Cursor, dieselbe Stelle.
- Kontrolle, dass Bit 52 in dieser Szene wirkt: globaler
  A/B-Unterschied > 75 in `h00004` = 20703 px bei `r`-Differenz 0
  (davon `diff_share` 0,162999 gegen 0,149341). Das Bit wirkt,
  nur nicht am Cursor.
- Empfindlichkeitskontrolle: Der eine Uebergangsframe h00003
  (Dump-Versatz um ein Frame im gmove-Moment, `r` differiert um
  29 px, deshalb nach der festgelegten Regel ausgeschlossen)
  zeigt 2780 px > 75 in der Box — die Metrik sieht einen
  versetzten Cursor; im stationaeren Zustand ist sie 0.

`harness/regress.py` (Haupt-Repo `/opt/data/local/comi-hd-repo`,
Baseline `/opt/data/projects/comi-hd/harness/baseline.json`):
nach beiden Laeufen Exit 0, jeweils „33 Baseline, 38 jetzt,
5 neu (19, 30, 65, 66, 67), keine Regression“ (Audit erfasst den
Haupt-Repo-Sichtstand, durch die Lane-Laeufe unveraendert).

## Schluss

**Ursache Ebenen-Reihenfolge: nein.** Vorher festgelegt:
A-B-Differenz im Cursorbereich < 20 px = nein; gemessen 0 px in
15/15 r-identischen Frames. Das passt zum Codebefund
`gfx.cpp:5746-5747`/`5775-5822`: Der Cursor wird in Schritt 2.9
unbedingt zuletzt im Komposit gezeichnet, unabhaengig von Bit 52;
die fruehere 4-Symbol-Leiste war die SD-Surface statt Objekt 105
(Korrektur ausserhalb dieser Reihe, siehe `BEFUND_35.md`/
`BEFUND_35d.md`, Assets hier als Ursache ausgeschlossen:
Objekt 105, 0 Magenta-Pixel nach Fix `d4084491`).
Grenze: Gemessen ist der Linux-Harness-Zustand (Raum 9 nach
Raumwechsel, gmove ohne Klick). Das Windows-/SDL-Surface-
Verhalten aus #35 (Kommentare George22x) ist hier nicht
mitgemessen; ob #35 damit als nicht durch die Ebenen-Reihenfolge
verursacht geschlossen wird, ist Koljas Sichtentscheidung
(Frage in den HTML-Paaren). Ohne sein Ja kein Schliessen, kein
GitHub-Kommentar. Score in diesem Lauf: `issues` 23 -> 23
(Beleglage, kein Code).

## Artefakte

- `reports/sicht/a35-bit52/aus/` und `an/`: `hd.png`, `8bit.png`,
  `8bit_nativ.png`, `diff.png`, `messung.txt`, `ausrichtung.txt`,
  `meta.json`, `index.html` (ueber `sicht_html.py` gebaut).
- `reports/sicht/a35-bit52/run_a35.sh`, `measure_a35.py`,
  `messung_a35.txt`; Roh-Dumps unter `run-aus/`, `run-an/`
  (uncommittet belassen).
- Nicht angefasst: `hd/`, `config/object_map.json`, Assets,
  `release/`, Engine (`gfx.cpp` weiterhin 17 `getenv(`, kein
  neuer Schalter, Default von Bit 52 aus), `state.json` nicht
  geschrieben.

## Nachrechnen

```
bash reports/sicht/a35-bit52/run_a35.sh 0 aus
bash reports/sicht/a35-bit52/run_a35.sh 4503599627370496 an
python3 reports/sicht/a35-bit52/measure_a35.py \
  reports/sicht/a35-bit52/run-aus reports/sicht/a35-bit52/run-an \
  /opt/data/local/comi-hd-repo/hd/objects/0003_system-cursor-icon_0000.png
```
