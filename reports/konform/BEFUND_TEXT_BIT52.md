# Befund Text-Bit52: #36 (Text hinter HD-Objekten) mit Bit 52 neu belegt?

Frage: Belegt das neue Layer-Modell (Bit 52, `HD_LAYER_MODEL`) neu, dass
Verb-/Dialogtext nicht von HD-Objekten verdeckt wird? Antwort mit Zahlen:
**In beiden Pflichtszenen ist der Text in beiden Stellungen sichtbar —
verdeckte Textpixel an = 0 und aus = 0.** Das voreingestellte „aus ≥ 1365 px"
trifft **nicht** ein (aus = 0 im Dialogband); die 1365 px sind exakt als
`hdfontoff`-Glyphenform reproduziert (Kontrolllauf, s. u.), nicht als
Bit-52-Abdeckung. Issue #36 bleibt offen; die Schliessfrage geht an Kolja
(`autopilot/decisions/pending/text-bit52-36.md`).

## Ausgangslage (vor dem Bau festgehalten)

- `git -C scummvm/fork log --oneline -1`: `d2b4c0be` (Merge
  `fix/raum69-objekte`); Baum identisch mit `4e1717e3` (`git diff HEAD
  origin/main` leer). Lane-Binary `scummvm/fork/build-x11/scummvm`
  (13.12. 17:21, nach `gfx.cpp` 17:19), kein Neubau nötig.
- `grep -c hdDbgBit engines/scumm/*.cpp` (Summe der Zeilen): **28**
  (actor 5, gfx 1, object 5, room 1, script 5, verbs 11).
- `grep -c getenv gfx.cpp`: **21 vor und nach** (einziger Leseweg über
  `hdDebugMaskBuild`/`hdEnvValues`, `gfx.cpp:242-266,324ff`); kein Code
  angefasst, keine neuen Schalter. Bit 52 nur über `HD_DEBUG`-Zahl
  (`4503599627370496` = 1<<52) geschaltet, `HD_LAYER_MODEL`-Name nicht gesetzt.
- Reihenfolge: `hdLayerUiOverHd()` `gfx.cpp:303-305` (UI 40 > HD_OBJEKTE 30,
  IDs `gfx.cpp:285-293`); an = Verb/Text nach dem Komposit
  (`gfx.cpp:891-898`), aus = davor (`gfx.cpp:836-842`); SCHRIFT (60) bleibt
  in Schritt 2.7 unberührt (`gfx.cpp:5617-5649`, Zähler `gfx.cpp:5645`).

## Messweg (vor dem B-Lauf festgelegt, `measure_textbit52.py`)

Diff = Summe |ΔRGB| > 25 (wie `sicht.sh`/E2), HD 1280×960. „Verdeckte
Textpixel" dump-basiert maximal: A/B-Diff (an gegen aus) im Textband bei
r-Diff (Kontrolle, gleiche Szene) = 0, plus Sichtbarkeit im Crop und
step2.7-Zähler. `diff_share` = r per LANCZOS auf h, Anteil Diff > 25.
Raum19-Band (HD): x 0–320, y 640–960 (E2-BBox x10–238/y673–899 darin).
Raum9: Brettmass wie Ebenen15 (`measure_board.py`, Diff > 40 gegen die
Bretttextur ausserhalb Symbol- + Cursorboxen).

## Zahlen

### Raum 19, Dialogband (E2-Szene, `act 8 493`, h00050 = Frame 151/t=755)

| | aus (`HD_DEBUG=0`) | an (nur Bit 52) |
|---|---|---|
| verdeckte Textpixel (A/B im Band) | **0** | **0** |
| diff_share gesamt | 0,194996 (239611) | 0,195074 (239707) |
| diff_share Dialogband | 0,203252 (20813) | 0,203252 (20813) |
| step2.7 (F=150) | chars=30 glyphs=30 drawn=30 | chars=30 glyphs=30 drawn=30 |

A/B gesamt 1861 px ausserhalb des Bandes (BBox x406–1061/y366–501,
r-Kontrolle dort 398 px Animationsphase); im Band r-Diff 0. Der Dialogtext
(„Ja./Hey./Ahoi!/Kumpel./Freundchen.", SAY ab F=43) ist in beiden
`hd.png` vollständig sichtbar (Crops in `an/` bzw. `aus/`).

Kontrolle (Sonde empfindlich, E2 reproduziert): `hdfontoff=true` (INI
beider Sektionen, danach restauriert; `fontMgr=1/0` im Log) im selben
aus-Lauf: h00050 gegen aus = **1365 px**, BBox x10–238/y673–899,
y≥85 % = 745 px — exakt E2 (`BEFUND_EBENEN2.md`). Das sind HD- gegen
8-Bit-Glyphen (der 8-Bit-Text wird im `r`-Dump dann auch gezeichnet:
r-Diff aus/fontoff 3110 px im Band); in beiden Glyphenarten ist der Text
sichtbar, verdeckt wird er weder durch HD-Objekte noch durch Bit 52 aus.

### Raum 9, offenes Inventar (Ebenen15-Weg: Save 16, `room 9`, `key i`)

Erster offener Frame h00004, beide Läufe gleich: Korrelation 0,954,
abweichung_pixel 727863, `diff_share` **0,148084 beidseitig**; Brett-Diff
>40 ausserhalb Symbole+Cursor **0 px beidseitig** (gesamt 98630, nur
Cursorbox 2913 — exakt EBENEN15). A/B in allen offenen Frames
h00004–h00017: h-Diff 0, r-Diff 0; Kontrolle geschlossene Frames:
h-Diff je 100555 bei r=0 (Bit 52 wirkt dort, nur nicht auf dem Brett).
In dieser Szene liegt kein Verb-/Satztext vor (`FRAMESTATE verb=0x0`).

Zusatzszene Hover (eigene Probe, gleiches Protokoll + `gmove 140 208`
auf Slot 1): SAY „Heliumballons" (x320/y400, `userPut=120`), h00020
`t=520`: `diff_share` **0,151501 beidseitig**, A/B im Textband
x480–800/y760–880 = **0 px** in allen 21 Frames, step2.7 F=90/120
chars=13 glyphs=13 drawn=13 beidseitig; der Name ist im aus-`hd.png`
vollständig über dem Brett sichtbar.

### Regression / Dumps

`harness/regress.py` (Haupt-Repo, Baseline `harness/baseline.json`):
**Exit 0**, „keine Regression" (33 Baseline, 38 jetzt, 5 neu 19/30/65/66/67).
Dumps: Raum19 an/aus je 63 h + 63 r (fontoff-Kontrolle 64/64), Raum9
offen je 18/18, Hover je 21/21; Exit der Sichtläufe je 0.

## Abgleich mit dem vorher festgelegten Erfolg

- Bit 52 an: verdeckte Textpixel = 0 — **erreicht** (Raum19-Band,
  Raum9 offen/Hover).
- Bit 52 aus: ≥1365 px Diff im Dialogband — **nicht erreicht: 0 px**
  (Abweichung als Zahl). E2 ist als `hdfontoff`-Kontrolle exakt
  reproduziert (1365), belegt aber Glyphenform, nicht Abdeckung durch
  die alte Reihenfolge.
- `diff_share` an nicht schlechter als aus — **Band gleich, gesamt um
  96 px schlechter** (0,195074 gegen 0,194996, Raum19; Raum9 gleich).
  Kein Dump fehlt, regress Exit 0.
- Keine neuen `getenv`-Schalter — `getenv` in `gfx.cpp` 21 = 21,
  `hdDbgBit`-Summe 28 unverändert, kein Code geändert.

## Schluss / Grenze

Bit 52 ändert an diesen Texten nichts, weil Dialog-/Itemtext als
Charset-Glyphen über Schritt 2.7 (SCHRIFT 60) nach allen HD-Schritten
gestempelt wird — in beiden Stellungen. Der Beleg für „nicht mehr
verdeckt" ist damit negativ (A/B = 0 bei sichtbarem Text und
`drawn` > 0), kein positiver Bit-52-Unterschied. Grenze: der
Verb-/Satzzeilen-Pfad über UI 40 wird in den Szenen nicht ausgeübt
(`verb=0x0`; Hovertext läuft über SAY/2.7). Ob #36 damit geschlossen
wird, ist Koljas Sichtentscheidung (Frage in `autopilot/decisions/pending/`).

## Artefakte / Nicht angefasst

- `reports/sicht/text-bit52/an|aus` (Raum19 h00050), `r9-an|r9-aus`
  (Raum9 h00004), `r9hover-an|r9hover-aus` (Hover h00020): je
  `hd.png`/`8bit.png`/`diff.png`/`messung.txt`/`meta.json`/`index.html`
  (über `sicht_html.py` gebaut, keine Hand-HTML); Skripte
  `build_pair.py`, `measure_textbit52.py`, `measure_board.py`,
  `run_textbit52_r9.sh`, `run_textbit52_r9_hover.sh`, `ausgangslage.txt`,
  `messung-raum19-h00050.txt`. Roh-Dumps: Raum19 unter
  `/opt/data/local/comi-hd-repo/reports/sicht/textbit52-19-*/seq/`,
  Raum9 unter `run-aus|run-an|runhover-*` (uncommittet belassen).
  INI-Backup `/opt/data/cache/scratch/opencode/text-bit52/`, INI restauriert
  (`hdfontoff` 0 Treffer).
- Kein Code, kein Font/Asset, `hd/objects`, `models/`,
  `config/object_map.json` unberührt; nichts gelöscht; fremd-dirty
  `reports/konform/issue56/run_56_measure.sh` nicht angefasst. Branch
  `fix/text-bit52` ab `origin/main` `d2b4c0be`, kein Merge.
