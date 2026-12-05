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
