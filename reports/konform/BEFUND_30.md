# Befund Issue #30 – Inventar oeffnet sich waehrend der Aufnahme

Stand: abgeschlossen (Raum 44, Laeufe (c) und (b) mit dem korrigierten Feld
`_hdInventoryOpen`; (a) aus den vorhandenen Rohdaten belegt).

## Korrektur der alten Messung

Das fruehere Feld `inv` in `FRAMESTATE` war die Breite der Verbflaeche
(`_hdVerbSurface.w > 0`), nicht der Inventarzustand. Seit Commit `c170f53c`
schreibt die Zeile den echten Schalter `_hdInventoryOpen`
(`scummvm/fork/engines/scumm/gfx.cpp:1796-1800`):

```cpp
fprintf(hdStateFile, "FRAMESTATE t=%u mx=%d my=%d userPut=%d inv=%d verb=%dx%d\n",
        g_system->getMillis(),
        _mouse.x, _mouse.y, (int)_userPut, _hdInventoryOpen ? 1 : 0,
        _hdVerbSurface.w, _hdVerbSurface.h);
```

`_hdInventoryOpen` (`scummvm/fork/engines/scumm/scumm.h:703`) wird gesetzt,
wenn Inventarobjekt 114 gross gezeichnet wird
(`scummvm/fork/engines/scumm/gfx.cpp:3138`) bzw. wenn das Inventarbrett
komponiert wird (`scummvm/fork/engines/scumm/gfx.cpp:4478`).

## Messung (c): Kamera-Fahrt HD_SCROLL_TEST

Lauf: Raum 44, `HD_SCROLL_TEST=1`, `HD_EXIT_AFTER=120`, ohne
`HD_DUMP_SEQ`/`HD_DUMP_STEPS`.
Ordner: `reports/konform/issue30/logs/scroll44_run/`
(`scroll44.log`, `hd_state.log`).

- `FRAMESTATE`-Zeilen gesamt: **120**
- davon `inv=1`: **0**
- erster Frame mit `inv=1`: **keiner**
- Raum: ab `F=0` durchgehend Raum 44, kein weiterer Raumwechsel
- `userPut=0` ab dem zweiten Frame (Folge von `HD_SCROLL_TEST`,
  `gfx.cpp:1971-1972`)
- Ende: `HD_EXIT_AFTER=120 erreicht` (`scroll44.log:267`)

## Messung (b): Sprung mit --boot-param, Gegenprobe

Lauf: Raum 44, `--boot-param=44`, ohne `HD_SCROLL_TEST`,
`HD_EXIT_AFTER=120`.
Ordner: `reports/konform/issue30/logs/room44_ohne_scroll/`
(`run.log`, `hd_state.log`).

- `FRAMESTATE`-Zeilen gesamt: **120**
- davon `inv=1`: **0**
- erster Frame mit `inv=1`: **keiner**
- Raum: ab `F=0` durchgehend Raum 44, kein weiterer Raumwechsel
- `userPut=1` waehrend des ganzen Laufs
- kein `step2.6c inv-board`, kein `INVOBJ`
- Ende: `HD_EXIT_AFTER=120 erreicht` (`run.log:267`)

Damit sind (b) und (c) mit dem echten Feld widerlegt: Weder der direkte
`--boot-param`-Sprung noch die Kamera-Fahrt oeffnet das Inventar in 120
Bildern.

## Beleg (a): Raumwechsel

Die vorhandenen Rohdaten aus `reports/konform/issue30/run_a/hd_state.log`
wurden nicht geloescht. Dort steht der echte Inventarzustand als
Engine-Ausgabe:

- Raumwechsel: `F=0 room 87`, `F=14 room 5`, `F=79 room 44`,
  `F=87 room 14` (`hd_state.log:538`).
- **17x** `step2.6c inv-board`, erstmals `F=90` (`hd_state.log:633`), also
  drei Bilder nach dem Wechsel nach Raum 14. Diese Zeile wird nur zusammen
  mit `_hdInventoryOpen = true` geschrieben (`gfx.cpp:4478`).
- **28x** `INVOBJ`, erstmals `F=113` (`hd_state.log:731`); auch dieser Pfad
  setzt `_hdInventoryOpen` (`gfx.cpp:3137-3141`).
- Die alten 576 `FRAMESTATE`-Zeilen mit `inv=0` in diesem Lauf sind die
  Verbflaeche und daher ungueltig; die `inv-board`/`INVOBJ`-Zeilen sind der
  Beleg.

Ergebnis: **(a) Der Raumwechsel oeffnet das Inventar.** Nicht der
`--boot-param`-Sprung (b), nicht die Kamera-Fahrt `HD_SCROLL_TEST` (c).

## Codepfad von HD_SCROLL_TEST

`HD_SCROLL_TEST` kommt im Fork nur an fuenf Stellen vor; keine davon beruehrt
Maus-, Klick- oder Tastenpfad:

- `scummvm/fork/engines/scumm/scumm.cpp:4073-4124`: Der Block liest nur
  `HD_JUMP_ROOM`, `HD_SCROLL_HOLD`, `HD_SCROLL_STEP`, `HD_PAN_MS`,
  `HD_PAN_SHOT` und setzt `setCameraAt(...)`, `camera._cur/_dest` sowie
  `_cameraIsFrozen`. Kein `_mouseAndKeyboardStat`, kein `MBS_RIGHT_CLICK`,
  kein `processInput`, kein `checkExecVerbs`, kein `runInventoryScript`.
- `scummvm/fork/engines/scumm/gfx.cpp:1971-1972`: einzige
  Oberflaechenwirkung ist `_userPut = 0` (Bedienleiste aus), also gerade
  kein Oeffnen des Inventars.
- `scummvm/fork/engines/scumm/script_v6.cpp:1469-1511`: mit
  `HD_CAM_FREEZE` werden die Kamera-Opcodes `o6_panCameraTo` und
  `o6_actorFollowCamera` stillgelegt. Auch das ist reine Kamera, kein
  Interface-Eingang.

Das Inventar wird an anderer Stelle geoeffnet: ueber den Spielweg
`runInventoryScript(...)`, z. B. im JEV-Harness-Befehl `inv`
(`scummvm/fork/engines/scumm/scumm.cpp:3580-3591`) oder durch ein
Raumskript beim Szenenwechsel. `HD_SCROLL_TEST` ruft keinen dieser Pfade auf.

## Einordnung: Engine oder Aufnahme-Werkzeug?

Es ist ein **Aufnahme-Werkzeug-Problem, kein Engine-Fix**. Das Inventar
oeffnet sich durch den Spiel-/Raumskript-Ablauf beim Raumwechsel (a); das ist
gewolltes Spielverhalten. Die Kamera-Fahrt (c) und der direkte
`--boot-param`-Sprung (b) tun es nicht. Der Aufnahmelauf muss also entweder
den Raumwechsel vermeiden, der das Inventar oeffnet, oder die vorhandene
Sperre nutzen: `HD_DUMP_SEQ` schreibt bei offenem Inventar kein Bild
(`gfx.cpp:4925`), nur das bewusst gesetzte `HD_CAPTURE_INV` hebt diese Sperre
auf (`gfx.cpp:4886`, `4925`).

Deshalb wurde kein Engine-Code geaendert; die einzige Aenderung bleibt die
Logzeile `gfx.cpp:1798` (Commit `c170f53c`).
