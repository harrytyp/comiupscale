# Befund 55b – Verb-Coin hinter dem Inventar (rechtes Button-Halten im Harness)

Stand: 2026-12-06. Branch `fix/lane-c55b`, Basis `origin/main` = `085006a1`.
Fortsetzung von `reports/konform/BEFUND_55.md` (Lauf 55a, ohne Fix).

## Issue

GitHub #55, gemeldet 2026-12-06 (Build 221): Der Verb-Coin erscheint hinter dem Inventar statt
davor und ist dadurch nicht bedienbar; Raum 9, laut Melder alle Raeume.

## Ausgangslage aus Lauf 55a

Das Inventarbrett liess sich in mehreren Laeufen oeffnen, der Verb-Coin nie: `drawVerb CALL` = 0,
`drawVerbBitmap:` = 0, `step2.8*` = 0, `FRAMESTATE ... verb=0x0` in allen Frames. Die
FIFO-Kommandos `press`/`hold`/`release` setzten nur `VAR_LEFTBTN_HOLD`; fuer `VAR_RIGHTBTN_HOLD`
gab es kein Kommando, obwohl COMI den Verb-Coin ueber die rechte Maustaste oeffnet.

## Harness-Aenderung (nur bei gesetztem `JEV_CMD_FIFO`)

- `scumm.cpp:3724`–`3738`: neue Kommandos `rhold x y` und `rrelease`; sie setzen
  `_jevRightHoldState`/`_jevRightHoldX/Y` bzw. `_jevRightRelease`.
- `scumm.h:694`–`697`: zugehoerige Felder (`_jevRightHoldState`, `_jevRightHoldX/Y`,
  `_jevRightRelease`).
- `input.cpp:594`–`628`: Spiegelt die linke Halte-Logik. Erster Frame: `_rightBtnPressed |=
  msDown | msClicked`, `_mouseAndKeyboardStat = MBS_RIGHT_CLICK`, zusaetzlich
  `_jevPendingClick = 2` (damit v8 `checkExecVerbs()` den Druck nach `processInput()` wirklich
  sieht). Folgeframes: `_rightBtnPressed |= msDown`, `VAR_RIGHTBTN_HOLD = 1`.
  `rrelease` loescht Knopf, `VAR_RIGHTBTN_HOLD` und `VAR_RIGHTBTN_DOWN`.
- Der Haltewert ist `1`, wie im COMI-Enginepfad (`input.cpp:486`–`498`; `0x80` gilt nur fuer
  `heversion >= 72`). Ein erster Lauf mit `1 | 0x80` (run1) und die Laeufe mit `1` (run2/run3)
  lieferten dasselbe negative Ergebnis.
- `verbs.cpp:1086` und `:1290`: `drawVerb CALL`/`drawVerbBitmap CALL` werden mit
  `HD_TRACE_DRAW` ohne die alte Frame-Grenze (600 bzw. 30) geloggt – reine Diagnose, keine
  Spielaenderung.
- Build: `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh
  /opt/data/worktrees/comi-c/scummvm/fork/build-x11` (rc=0, `reports/konform/issue55b/build*.log`).

## Laeufe

`reports/konform/issue55b/run1.log` (rhold auf Item-Position), `run_55b_coin.sh` fuer run2/run3
(Coin ohne Brett, Brett + rhold, rhold + Inventar per Taste i). Slot 99, Raum 9, Inventar per
`rclick`, danach `rhold <x> <y>` und `rrelease`. Umgebung wie im Auftrag, zusaetzlich
`HD_DUMP_SEQ=1` mit `HD_DUMP_DIR` im Lane-Verzeichnis.

## Messung

Reproduzierbar mit
`/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue55b/messung_55b.py <run>`
(zaehlt mit `re.findall` in `<run>_hd_state.log` bzw. `<run>.log`):

| Groesse | run1 (`1\|0x80`) | run2 (`1`) | run3 (`1`) | Befehl |
|---|---|---|---|---|
| RPRESS | 1 | 3 | 3 | `grep -c RPRESS <run>.log` |
| RRELEASE | 2 | 6 | 6 | `grep -c RRELEASE <run>.log` |
| `INVBOARD overlay deferred=1` | 57 | 67 | 67 | `grep -ac 'INVBOARD overlay deferred=1' <run>_hd_state.log` |
| `drawVerb CALL` | 0 | 0 | 0 | `grep -ac 'drawVerb CALL' <run>_hd_state.log` |
| `drawVerbBitmap CALL` | 0 | 0 | 0 | `grep -ac 'drawVerbBitmap CALL' ...` |
| `step2.8 verb-overlay` | 0 | 0 | 0 | `grep -ac 'step2.8 verb-overlay' ...` |
| `step2.8b verb-items` | 0 | 0 | 0 | `grep -ac 'step2.8b verb-items' ...` |
| `FRAMESTATE` mit `verb!=0x0` | 0 | 0 | 0 | `grep -a FRAMESTATE ... \| grep -av 'verb=0x0'` |

Der Harness wirkt also (Druck und Loslassen kommen an, das Brett ist offen), aber es wird in keinem
Frame ein Verb gezeichnet. `findObject` im run1-Lauf: `findObject(140,208) = 0`,
`findObject(320,240) = 285` (`grep 'findObject' run1.log`). Genau am Item-Rechteck
(100..180 x 180..236, aus `INVVERB blast obj=120 x=100 y=180 w=80 h=56`) ist der rechte Druck fuer
die Engine ein Klick auf nichts; im Frame davor ist `inv=1`, im RPRESS-Frame `inv=0`
(`grep -a FRAMESTATE run1_hd_state.log`). Das offene Brett schliesst, statt den Coin zu zeigen.

## Sichtseite

`reports/sicht/55/` mit `8bit.png`, `hd.png`, `diff.png`, `meta.json`, `index.html`
(erzeugt mit `venv/bin/python /opt/data/projects/comi-hd/autopilot/sicht_html.py reports/sicht/55`).
Paar aus run1 Frame 760 (Raum 9, Brett offen, **kein Coin**): HD 1280x960 gegen 8-Bit 640x480 auf
1280x960 skaliert, mittlere absolute Differenz 4,64, 84,89 % Pixel ungleich, Brettband y=180..236
Mittel 6,42 (`messung_55b.txt`). Das ist die normale HD/8-Bit-Differenz, keine Coin-Messung.

## Codepfad

- 8-Bit: `processUpperActors()` (`actor.cpp:2556`, Kommentar `actor.cpp:2554`) zeichnet Aktoren mit
  `_layer < 0` nach `drawBlastObjects()`; das waere der Weg, der den Coin ueber die Truhe legt.
- HD: Step 2.6b kopiert die 8-Bit-UI (`gfx.cpp` um 4888), Step 2.6c legt das HD-Brett danach
  deckend darueber (`gfx.cpp:5008`/`:5014`); Step 2.8/2.8b folgen (`gfx.cpp:5105`/`:5125`).
  Diese Reihenfolge bleibt als Kandidat fuer den urspruenglichen Fehler bestehen, ist aber mit
  diesem Lauf **nicht** belegt, weil der Coin nie gezeichnet wird.

## Urteil

**Negatives Ergebnis.** Das rechte Button-Halten ist jetzt im Harness vorhanden und messbar, aber
COMI oeffnet den Verb-Coin in diesem Lauf weiterhin nicht (`drawVerb*` und `step2.8*` je 0). Ob der
Coin im HD-Komposit ueber oder unter dem Brett liegt, ist damit **nicht gemessen**; die in
BEFUND_55.md vermutete Ursache (fehlendes rechtes Halten allein) reicht fuer die Reproduktion nicht
aus. Ein Fix auf dieser Grundlage waere weiterhin geraten, deshalb kein Code-Fix.

## Grenzen

- Coin in keinem Frame sichtbar, keine Vorher/Nachher-Pixelmessung; die Sichtpaar-Zahlen sind nur
  eine Stichprobe (ein Frame, ein Lauf).
- Nur Raum 9, Slot 99, FIFO-Injektion; echte SDL/XTest-Mausereignisse, andere Hotspots/Raeume und
  andere Spielstaende sind nicht gemessen.
- `run2`/`run3` sind Phasenlaeufe; die Zaehlungen beziehen sich auf den jeweiligen ganzen Lauf.
- Rohdaten: `reports/konform/issue55b/` (Skripte, Logs, `run*_dumps/`); grosse PPM-Folgen sind
  nicht committet.
