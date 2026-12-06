# BEFUND 52 – Inventar erscheint beim Laden/Raumwechsel, obwohl es geschlossen ist

## Frage

Zeichnet der HD-Pfad das Inventarbrett (Objekt 114) beim Laden eines Spielstands oder
beim Raumwechsel, obwohl der Spieler das Inventar nicht geoeffnet hat? Und verhindert
ein minimaler Fix an der Merk-/Zeichenbedingung dieses ungewollte Zeichnen, ohne ein
wirklich geoeffnetes Inventar zu unterdruecken?

## Aufbau

- Lane `/opt/data/worktrees/comi-b`, Branch `fix/lane-b52b` von `origin/main` (`18898cb5`).
- Build: `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-b/scummvm/fork/build-x11`
  (Log `reports/konform/issue52/build_after_52b.log`, rc=0).
- **Vorher**: bereits gemessene Rohlogs des abgebrochenen Laufs 52a,
  `reports/konform/issue52/run_a_slot99/hd_state.log`. Slot 99, Raumfolge 14 -> 9 -> 14,
  nur `room`-Kommandos, keine `i`-Taste, kein `inv`-Kommando. (Die `dumps/` dieses Laufs
  sind leer; daher wird der vom Auftrag erlaubte Weg ueber die Zaehler/`drawn`-Zeile genutzt.)
- **Nachher**: derselbe Ablauf mit dem gefixten Build,
  `reports/konform/issue52/run_after_52b_slot99/hd_state.log` (Slot 99, Raumfolge 9 -> 14).
- **Gegenprobe**: `reports/konform/issue52/run_52b_open.sh` laedt Slot 99 und oeffnet das
  Inventar wirklich mit `keyh i` + `key i`
  (`reports/konform/issue52/run_open_52b_slot99/hd_state.log`).

## Fix

`scummvm/fork/engines/scumm/gfx.cpp`, Bedingung zum Merken des Bretts
(vorher `:3346`, jetzt `:3351`):

```c
if (inventoryActive && sw > 0 && sh > 0 && visiblePixels > sw * sh / 4) {
```

Damit ist die Bedingung konsistent zu den Inventarsymbolen (`:3380`, `:3397`, `:3410`),
die `!inventoryActive` bereits zum Culling nutzen. Nur diese eine Stelle wurde geaendert.

## Beleg Vorher: das Brett kommt wirklich auf den Schirm

Die deferred-Zeilen sind nicht folgenlos. Im **selben** Frame-Fenster wird das gemerkte
Brett in den Composite gezeichnet und setzt `_hdInventoryOpen = true`
(`gfx.cpp:4890ff`):

- `reports/konform/issue52/run_a_slot99/hd_state.log:964`
  `F=87 INVBOARD obj114 vis=134192 sw=640 sh=472 need=75520 invActive=0 invOpen=0 room=14 userPut=0 frame=87`
- `.../run_a_slot99/hd_state.log:967`
  `F=87 INVBOARD overlay deferred=1 surf=2560x1888 pos=(0,0) room=14 frame=87`
- `.../run_a_slot99/hd_state.log:1013`
  `F=90 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910`

Zahlen Vorher (gesamter Lauf): 13 Zeilen `INVBOARD obj114` mit `vis > need`, davon
13 Zeilen `invActive=0 invOpen=0 userPut=0`, 13 Zeilen `INVBOARD overlay deferred=1`,
1 Zeile `inv-board ... drawn=4137910` (4.137.910 deckende Brettpixel in den Composite).
Die 12/13 `FRAMESTATE ... inv=1`-Zeilen sind Folge des gesetzten `_hdInventoryOpen`,
nicht Ursache. Das Inventar war nie offen (`keyi=0`, `invopen_scripts=0`).

## Beleg Nachher: gleicher Ablauf, kein Brett mehr

- `reports/konform/issue52/run_after_52b_slot99/hd_state.log:961`
  `F=87 INVBOARD obj114 vis=134192 sw=640 sh=472 need=75520 invActive=0 invOpen=0 room=14 userPut=0 frame=87`

Zahlen Nachher (gesamter Lauf): 278 Zeilen `INVBOARD obj114`, **alle** `invActive=0`;
12 Zeilen ueberschreiten die Pixelschwelle (`vis > need`, max `vis=134880`), aber
**0** Zeilen `INVBOARD overlay deferred=1` und **0** Zeilen `inv-board ... drawn=`.
Die FRAMESTATE-Zeilen enden mit `inv=0`; `inv=1_lines=0` im gesamten Lauf.
Die reine Pixelzaehlung haette also weiterhin 12 Frames qualifiziert; erst das neue
`inventoryActive` verhindert das Merken/Zeichnen.

## Gegenprobe: geoeffnetes Inventar wird weiter gezeichnet

Nach `keyh i` + `key i` im Gegenproben-Lauf:

- `.../run_open_52b_slot99/hd_state.log:1299`
  `F=106 INVKEY key ascii=105 keycode=105 userPut=0 mks=0 room=14`
- `.../run_open_52b_slot99/hd_state.log:1538`
  `F=130 INVBOARD obj114 vis=98848 sw=640 sh=472 need=75520 invActive=1 invOpen=0 room=14 userPut=1 frame=130`
- `.../run_open_52b_slot99/hd_state.log:1539`
  `F=130 INVBOARD overlay deferred=1 surf=2560x1888 pos=(0,0) room=14 frame=130`
- `.../run_open_52b_slot99/hd_state.log:...`
  `F=150 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910`

Zahlen Gegenprobe: 65 Zeilen `INVBOARD obj114` mit `invActive=1`, 65 Zeilen
`INVBOARD overlay deferred=1`, 2 Zeilen `inv-board ... drawn=4137910`.

## Grenze der Aussage

- Der Nachher-Lauf nutzt denselben Slot 99 wie der Vorher-Lauf, aber die in 52a
  dokumentierte `dumps/`-Auswertung ist nicht reproduzierbar (leeres `dumps/`); der
  Nachweis stuetzt sich auf die Trace-Zaehler und `drawn`-Zeile im selben Frame-Fenster.
- Gezeigt ist der konkrete Slot-99/Raum-14-Fall. Andere Saves/Raeume mit anderer
  Pixellage sind nicht erneut gemessen; die Bedingung ist aber allgemein an
  `inventoryActive` gekoppelt.
- Keine Sichtpruefung; keine Aussage ueber die exakte optische Wahrnehmung, nur ueber
  das tatsaechliche Schreiben von 4.137.910 Brettpixeln in den Composite.
- Die Gegenprobe belegt das Zeichnen bei `invActive=1`; der exakte Schliess-Zustand nach
  erneutem `i` wurde im Budget nicht separat gemessen.

---

# Nachtrag Lane `comi-b` (fix/lane-b52): Messung ueber 18 Raumwechsel

## Aufbau

- Lane `/opt/data/worktrees/comi-b`, Branch `fix/lane-b52`, HEAD `677c2882`.
  Der #52-Fix `7ddc1b94` ist Vorfahr von HEAD (per `git merge-base --is-ancestor` geprueft);
  das vorhandene Binary `scummvm/fork/build-x11/scummvm` (6.12., 03:37) wurde ohne Rebuild benutzt.
- Start per `--boot-param=9` (Raum 9), danach ausschliesslich `room N` ueber die FIFO.
  Es wurde nie `inv`, `key i` oder ein Klick gesendet: `JEV HARNESS: INVENTORY` = 0,
  `INVKEY key ascii=105` = 0 im gesamten Lauf.
- 18 Raumwechsel + Boot/Laden: `9 -> 25 -> 16 -> 12 -> 44 -> 87 -> 9 ...` (drei Runden).
- Aufnahme: `HD_DUMP_SEQ=1 HD_CAPTURE_STEP=10`, `HD_CAPTURE_ROOM=0` (nur zum Scharfschalten
  der Aufnahme; der Wert 0 umgeht die Zielraum-Beschraenkung, siehe `room.cpp:375-377`).
  `HD_DUMP_DIR` zeigt bewusst auf das Lane-Verzeichnis
  `reports/konform/issue52/run_multi52/dumps/`; der geteilte
  `/opt/data/projects/comi-hd/work/dumps/hd_seq/` blieb unberuehrt (Parallelaeufe).
- Skript: `reports/konform/issue52/run_multi52.sh`;
  Auswertung: `reports/konform/issue52/count_board.py` -> `board_count.txt`;
  Rohdaten: `reports/konform/issue52/run_multi52/` (`hd_state.log`, `run.log`, `rooms.log`, Dumps);
  Kurzzaehler: `reports/konform/issue52/run_multi52/counters.txt`.

## Messung (Zahlen aus Schritt 3)

Brettflaeche = Objekt 114, `(0,0) 640x472` in Spielkoordinaten, im HD-Dump also
`(0,0) 1280x944`. Vergleichsvorlage ist das bekannt geoeffnete Brett aus
`reports/konform/issue53/run_53m_slot99/dumps/h00088.ppm` bzw. `r00088.ppm`
(`invActive=1`, `overlay deferred`). Schwelle: mittlere Kanalabweichung < 25
(Vorlage selbst = 0; bekannt geschlossene Gegenprobe `run_53m_slot60/h00025` = 92,5 HD /
96,0 SD). Geprueft wurden HD- und 8-Bit-Ebene jedes Dumps.

| Uebergang | Dumps | davon Brett sichtbar |
|---|---:|---:|
| Boot/Laden Raum 9 | 11 | 0 |
| 9 -> 25 | 5 | 0 |
| 25 -> 16 | 9 | 0 |
| 16 -> 12 | 9 | 0 |
| 12 -> 44 | 8 | 0 |
| 44 -> 87 | 9 | 0 |
| 87 -> 9 | 9 | 0 |
| 9 -> 25 | 8 | 0 |
| 25 -> 16 | 11 | 0 |
| 16 -> 12 | 11 | 0 |
| 12 -> 44 | 12 | 0 |
| 44 -> 87 | 8 | 0 |
| 87 -> 9 | 8 | 0 |
| 9 -> 25 | 5 | 0 |
| 25 -> 16 | 9 | 0 |
| 16 -> 12 | 11 | 0 |
| 12 -> 44 | 8 | 0 |
| 44 -> 87 | 8 | 0 |
| 87 -> 9 | 6 | 0 |
| Nachlauf nach letztem Wechsel | 8 | 0 |
| **Summe** | **173** | **0** |

Abstand aller 173 Dumps zur offenen Vorlage: HD `min=76,19 max=156,06`,
8-Bit `min=83,37 max=152,42`; kein Dump liegt in der Naehe der Vorlage.
Zaehler im selben Lauf: `INVBOARD overlay deferred` = 0, `inv-board ... drawn` = 0,
`FRAMESTATE ... inv=1` = 0, `INVBOARD obj114 ... invActive=1` = 0.
**Ergebnis: in 18 Raumwechseln/Uebergangen (173 Dumps) nicht reproduziert.**

Wichtig fuer die Einordnung: 137 `INVBOARD obj114`-Zeilen ueberschreiten die alte
Pixelschwelle `vis > sw*sh/4` (Raum 25: 224624-225056, Raum 44: 92272-92752),
aber alle mit `invActive=0`. Die reine Pixelbedingung haette in diesen 137 Frames
das Brett gemerkt und gezeichnet; erst das zusaetzliche `inventoryActive` verhindert es.

## Codestelle (Schritt 4)

Das Brett wird im HD-Objektpfad gemerkt und spaeter als eigene Ebene gezeichnet:

- `scummvm/fork/engines/scumm/gfx.cpp:3387`
  `const bool bootJumpNoUi = (_bootParam != 0);`
- `scummvm/fork/engines/scumm/gfx.cpp:3388-3391`
  `inventoryActive = true;` wird nur gesetzt, wenn `!bootJumpNoUi && _userPut != 0 &&
  od.obj_nr == 114 && od.fl_object_index != 0 && visiblePixels > sw * sh / 4`.
- **Entscheidende Sichtbarkeitsbedingung** `scummvm/fork/engines/scumm/gfx.cpp:3423`
  ```c
  if (inventoryActive && sw > 0 && sh > 0 && visiblePixels > sw * sh / 4) {
      ...
      hdInvBoardDeferred = true;
      hdInventoryActiveThisFrame = true;
  ```
- Gezeichnet wird das gemerkte Brett in `scummvm/fork/engines/scumm/gfx.cpp:4960ff`
  (`if (hdInvBoardDeferred && hdInvBoardSurf)`) und setzt dort
  `_hdInventoryOpen = true;` (`gfx.cpp:4981`).

Warum ein Ladepfad frueher daran vorbeikam: `saveload.cpp:869` setzt
`_hdForceRoomRefresh = true`, `gfx.cpp:2936-2938` baut darauf die HD-Objekte neu auf.
Die alten Bedingungen (vor `7ddc1b94`, `gfx.cpp` alte Zeile 3346) prueften nur
`sw > 0 && sh > 0 && visiblePixels > sw * sh / 4`; beim Laden/Raumwechsel kann das
8-Bit-Inventarobjekt diese Schwelle ohne Spieleroeffnung ueberschreiten. Dann wurde
`hdInvBoardDeferred` gesetzt, der Overlay-Schritt zeichnete das Brett und setzte
`_hdInventoryOpen = true` (Rueckkopplung). Der #52-Commit `7ddc1b94` ergaenzt genau
`inventoryActive` an dieser Stelle. In diesem Messlauf kommt zusaetzlich
`bootJumpNoUi` (`_bootParam != 0`) hinzu, das `inventoryActive` ebenfalls sperrt;
der boot-param-Pfad kann den urspruenglichen Savegame-Pfad daher nicht nachstellen.
Gemessen ist der Raumwechsel-/Ladepfad ueber `startScene` (18 Wechsel) und der
Boot-Ladevorgang; dort tritt das Brett nicht auf.

## Urteil

In 18 Raumwechseln (173 Dumps, davon 137 Frames ueber der alten Pixelschwelle) ist das
Inventarbrett ohne Spielerbefehl **nicht** sichtbar geworden; die Sichtbarkeit entscheidet
`gfx.cpp:3423` ueber `inventoryActive`, das der #52-Commit `7ddc1b94` vor die alte
Pixelbedingung gesetzt hat.
