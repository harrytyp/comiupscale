# Befund 55d – Verb-Coin mit echten X11-Mausereignissen (Raum 9)

Stand: 2026-12-07. Lane `comi-b`, Branch `fix/lane-b55d`, Basis `origin/main` `ac1abe7d`.
Fortsetzung von `reports/konform/BEFUND_55.md` und `BEFUND_55b.md`.

## Issue

GitHub #55: Der Verb-Coin erscheint hinter dem Inventar statt davor und ist dadurch nicht
bedienbar; reproduzierbar in Raum 9, laut Melder in allen Raeumen.

## Ziel dieses Laufs

Den Coin mit **echten X11/XTest-Mausereignissen** (nicht FIFO-Injektion) gleichzeitig mit
einem offenen Inventarbrett sichtbar machen. Erst dann ist die Z-Ordnung messbar. Nur bei
belegtem Vorher einen Fix umsetzen.

## Messaufbau

- Build `scummvm/fork/build-x11/scummvm` (unveraendert, kein Rebuild fuer die Messung),
  Xvfb `:99`, Fenster `The Curse of Monkey Island`, 2560x1920.
- **Wichtige Korrektur gegenueber frueheren XTest-Versuchen:** Das Spiel fenster lag nicht
  bei (0,0), sondern bei `+960+720` auf dem 2560x1920-Root. `XTestFakeMotionEvent` arbeitet
  in Root-Koordinaten; ohne Verschieben landen Klicks ausserhalb des Fensters. Das neue
  Skript verschiebt das Fenster per `XMoveWindow` nach `(0,0)`. Danach gilt eindeutig:
  `root = spielkoordinate * 4` (HD_SCALE). Kontrolle im Log: XTest `(1520,1552)` ->
  `FRAMESTATE mx=140 my=208`.
- Gerüst:
  - `reports/konform/issue55d/xtest_mouse.py` – ctypes/libX11/libXtst, Befehle
    `move`, `down`, `up`, `click`, `key`, `sleep`, `win`, `resetwin`, `pos`.
  - `reports/konform/issue55d/run_55d.sh` – Slot 99, Raum 9, Brett per echtem rechten
    XTest-Klick, dann linke Taste echt halten auf mehreren Kandidaten, HD-Frames dumpen.
  - `reports/konform/issue55d/run_55d_hotspots.sh` – nur Diagnose: `findobj`/`entry`.
  - `reports/konform/issue55d/messung_55d.py` – zaehlt die Frame-Marker aus dem Zustandslog.
- Umgebung wie im Auftrag: `HD_STATE_LOG=1 HD_TRACE_INVBOARD=1 HD_TRACE_INVVERBS=1
  HD_TRACE_INVKEY=1 HD_TRACE_DRAW=1 HD_LOAD_SLOT=99 HD_CAPTURE_ROOM=9 HD_CAPTURE_INV=1
  HD_DUMP_SEQ=1 HD_EXIT_AFTER=...`.

## Geprüfte Hotspots (Raum 9)

`run_55d_hotspots.sh`, Rohdaten `hotspots.log` / `hotspots_hd_state.log`:

| Koordinate (Spiel) | `findObject` | Verb-Entries (nicht 0) |
|---|---|---|
| 440,160 | 275 (`cannon-treasure-door`) | verb 6 -> 131, 7 -> 171, 8 -> 310 |
| 480,200 | 284 (`cannon-door-keyhole`) | verb 6 -> 279, 7 -> 296, 8 -> 348 |
| 320,240 | 285 | verb 6 -> 90, 7 -> 125 |
| 100,250 | 278 | (keine 1..8; Entry-Abfrage im Lauf) |
| 300,200 | 0 | – |
| 300,280 | 0 | – |
| 390,360 | 0 | – |

Weitere Objekte mit Coin-Verb-Entries in Raum 9: 276 (6,7), 277 (6,7,8), 282 (6,7,8),
286 (6,7,8), 287 (6,7,8), 288 (6,7,8), 289 (6,7). Die klassischen Verben 1..5 sind in
Raum 9 durchgehend 0; die Coin-Verben liegen offenbar bei 6..8. Damit ist Raum 9
grundsaetzlich ein gueltiger Coin-Kandidat, nicht ein leerer Szeneraum.

Vollstaendige Liste: `hotspots_summary.txt`.

## Kanonischer Lauf `vorher`

`bash reports/konform/issue55d/run_55d.sh vorher` (Logs `vorher.log`, `vorher_hd_state.log`,
Frames `experiments/vorher_dumps/`, Auswertung `vorher_messung.txt`/`.json`).

Ablauf:
1. Slot 99 -> Raum 14, FIFO `room 9`, warten auf `INVBOARD obj114 ... room=9`.
2. Fenster nach (0,0), Brett per echtem rechten XTest-Klick oeffnen; `inv=1` verifiziert.
3. Linke Taste jeweils 5 s echt halten auf: `(440,160)`, `(300,280)`, `(140,208)`,
   `(504,430)`. Das Brett bleibt dabei offen (`inv=1`).

| Groesse | `vorher` | Befehl |
|---|---|---|
| Frames mit `FRAMESTATE` | 993 | `messung_55d.py` |
| davon `inv=1` | 270 | `messung_55d.py` |
| `drawVerb CALL` | 0 | `grep -ac 'drawVerb CALL'` |
| `drawVerbBitmap CALL` | 0 | `grep -ac 'drawVerbBitmap CALL'` |
| `step2.6 costumes` | 34 | `grep -ac 'step2.6 costumes:'` |
| `step2.6b ui-overlay` | 34 | `grep -ac 'step2.6b ui-overlay:'` |
| `step2.6c inv-board` | 9 | `grep -ac 'step2.6c inv-board:'` |
| `step2.6d inv-items-over-board` | 9 | `grep -ac 'step2.6d inv-items-over-board:'` |
| `step2.8 verb-overlay` | 0 | `grep -ac 'step2.8 verb-overlay:'` |
| `step2.8b verb-items` | 0 | `grep -ac 'step2.8b verb-items:'` |
| `INVBOARD overlay deferred=1` | 271 | `grep -ac 'INVBOARD overlay deferred=1'` |
| Frames `verb != 0x0` | 0 | `grep -a FRAMESTATE \| grep -av 'verb=0x0'` |
| echte `MOUSE LCLICK` | 4 | egal welcher Frame |
| echte `MOUSE RCLICK` | 1 | egal welcher Frame |
| Frames mit `JEV INPUT ... leftBtn=1` | 4 | Haltephasen |
| Frames mit `inv=1` UND Verb/Draw | **0** | `messung_55d.py` |

Die echten Ereignisse kommen also an: `MOUSE LCLICK`/`MOUSE RCLICK` werden geloggt, die
Maustaste bleibt ueber mehrere Frames gedrueckt (`leftBtn=1`), und das Inventarbrett ist
ueber 270 Frames offen (`inv=1`, `INVBOARD overlay deferred=1`). Der Coin wird aber in
keinem Frame gezeichnet.

## Weitere Coin-Versuche (alle negativ)

- **Rechtes Halten** (echtes XTest) auf (440,160): Brett oeffnet (`inv=1`), aber kein Coin.
- **Linkes Halten mit Ziehen** (`experiments/probe14_hd_state.log`): von (440,160) nach (560,300), nach (375,100),
  von (320,240) nach (320,120): kein Coin.
- **Linkes Halten auf Inventaritems** bei offenem Brett (`experiments/probe12_hd_state.log`: (140,208), (230,208),
  (320,208), (410,208)): `inv=1` bleibt, aber `INVKEY input ... path=mouseScene` und kein
  `drawVerb`.
- **Linkes Halten auf Ego** (504,430), einmal ohne und einmal mit offenem Brett: kein Coin.
- **Frische 8-Bit-Konfiguration** (`experiments/scummvm_8bit.ini`, `experiments/probe8bit_hd_state.log`) lief technisch weiter im HD-Pfad
  (`objMgr=1/1`, `hdgeom scale=4`); kein belastbarer 8-Bit-Vergleich.

In allen Versuchen bleibt `drawVerb CALL = 0`, `drawVerbBitmap CALL = 0`, `step2.8* = 0`,
`FRAMESTATE verb=0x0`. Der Input-Pfad ruft zwar Script 32 auf
(`INVKEY input area=2 ... mode=1 script=32`), aber es entsteht kein Coin.

## Urteil

**Negativbefund.** Das Messgerüst ist jetzt korrekt: echte XTest-Ereignisse erreichen das
Spiel fenster, die Maustaste bleibt gedrueckt, und das Inventarbrett ist gleichzeitig offen.
Der Verb-Coin laesst sich in diesem Save-/Raum-Pfad dennoch nicht erzeugen. Damit ist die
in `BEFUND_55.md` vermutete HD-Z-Reihenfolge (Step 2.6c nach Step 2.6) **weiterhin nicht
belegt**. Es gibt keinen Vorher-Beleg „Coin und Brett gleichzeitig“, also **keinen Fix**;
die Layer-`< 0`-Kostueme bleiben unveraendert.

Der fruehere Unterschied FIFO gegen XTest war nicht die alleinige Ursache: mit echten
Ereignissen kommt derselbe negative Zustand heraus. Die Ursache liegt vorgelagert (der Coin
wird gar nicht erst aufgebaut), nicht in der HD-Komposition.

## Offene Fragen (nicht als Ursache bewiesen)

- Script 32 wird mit `area=2` (Szene) und `mode=1` (links) aufgerufen, aber der Coin
  erscheint nicht. Ob der Coin-Watcher im Slot-99-/`room`-Pfad nicht laeuft oder ob eine
  weitere Bedingung (z. B. Hover-/Cursorzustand) fehlt, ist offen.
- Raum 9 hat Coin-Entries nur fuer Verben 6..8, nicht 1..5. Das ist fuer den Coin
  ausreichend gedacht, aber im Lauf nicht bestaetigt.
- Andere Spielstaende (frisches Spiel statt Slot 99), andere Raeume und die urspruengliche
  Distribution (Build 221) wurden nicht gemessen.

## Randbedingungen

Keine Assets getauscht, nichts geloescht, Produktionspack `release/` nicht angefasst,
keine Aenderung an `_hdScale` oder am Cursor-System, kein Fix ohne belegte Ursache.
Alte globale Dumps wurden nur nach `reports/konform/issue55d/archive_vorher/` verschoben;
die eigenen HD-Frames liegen in `experiments/vorher_dumps/` (nicht committet).

## Artefakte

- `xtest_mouse.py`, `run_55d.sh`, `run_55d_hotspots.sh`, `messung_55d.py`
- `vorher.log`, `vorher_hd_state.log`, `vorher_messung.txt`, `vorher_messung.json`
- `hotspots.log`, `hotspots_hd_state.log`, `hotspots_summary.txt`
- `vorher_board_open_f779.png` (Brett offen, Cursor auf Hotspot; aus `h00033.ppm`,
  Frame 779), `vorher_board_open_f779_small.png`
- Rohframes `experiments/vorher_dumps/` (PPM, nicht committet)
- Weitere Rohlogs der negativen Nebenversuche: `experiments/probe7*`, `probe12*`, `probe14*`
