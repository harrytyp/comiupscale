# BEFUND 53 – Inventar laesst sich nicht oeffnen (Regression?)

Stand: Branch `fix/lane-b53` auf `origin/main` = `94bd2aaa` (05.12.2026).
Gemessen mit dem Lane-Binary `scummvm/fork/build-x11/scummvm` vom 05.12. 13:25,
das laut Auftrag den Stand `8e30626` enthaelt (seit 12:50 kein Engine-Quelltext
mehr geaendert). Kein Rebuild noetig, da kein Code geaendert wurde.

## Ergebnis in einem Satz

Der HD-Kompositpfad fuer das Inventar funktioniert auf `main`: ein Spielstand mit
sichtbarem Inventar liefert 142 Bilder `_hdInventoryOpen=1` und fuenfmal
`step2.6c inv-board` mit `drawn=4137910`. In Raum 9/12 dagegen erscheint das
Inventar in der Messung schon im **8-Bit-Bild nicht** (0 Bilder `inv=1`, kein
`RENDER/CULL obj=114`, keine `inv-board`-Zeile); der HD-Pfad wird also gar nicht
erreicht. Die im Auftrag vermutete Zeichenbedingung liegt damit vor dem
HD-Komposit, nicht in ihm. Eine einzeilige, gemessene Korrektur ist auf diesem
Stand nicht belegbar; deshalb keine Code-Aenderung.

## 1. Reproduktion A – Raum 9, Spielstand, Taste/ Klick

- Binary: `scummvm/fork/build-x11/scummvm`
- INI: `/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini`
- Start **ohne** `--boot-param`, Spielstand 4 (Raum 9) per
  `HD_LOAD_SLOT=4`; FIFO `JEV_CMD_FIFO=.../jev_cmd.fifo`.
- Aufnahme: `HD_CAPTURE_ROOM=9 HD_CAPTURE_INV=1 HD_DUMP_SEQ=1
  HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=5 HD_DUMP_DIR=.../dumps HD_TRACE_SKIP=1`.
- Tastenfolge im FIFO: `dump`, `keyh i`, `dump`, `key i` (25.12. identisch zu
  einem echten Tastendruck), danach `rclick 320 240`, `rclick 320 460`,
  `click 320 460`; dazwischen je `dump`.
- Skript: `reports/konform/issue53/run_click.sh`
- Dumps: **55** `h*.ppm` und **55** `r*.ppm` in
  `reports/konform/issue53/run_click/dumps/`.

Belegzahlen (FRAMESTATE-Zeilen, `hd_state.log`):

| Groesse | Wert |
|---|---:|
| FRAMESTATE-Zeilen gesamt | 293 |
| davon `inv=1` | **0** |
| `RENDER obj=114` / `CULL obj=114` | **0 / 0** |
| `step2.6c inv-board` | **0** |
| `verb=WxH` (Verbflaeche) | durchgehend `0x0` |
| erster/letzter userPut | 1 / 120 |

Explizite Dumps lagen bei F=64 (vorher), F=130 (nach `rclick 320 240`),
F=198 (nach `rclick 320 460`) und F=264 (nach `click 320 460`).
Vergleich 8-Bit (`r*.ppm`) und HD (`h*.ppm`) gegen den Vorher-Dump F=64,
unteres Bildviertel (y >= 60 %):

| Dump | geaenderte 8-Bit-Pixel unten | geaenderte HD-Pixel unten |
|---|---:|---:|
| F=130 nach rclick 1 | 1.499 / 122.880 = **1,22 %** | 6.926 / 860.160 = **0,81 %** |
| F=198 nach rclick 2 | 2.636 / 122.880 = **2,15 %** | 24.484 / 860.160 = **2,85 %** |
| F=264 nach click | 6.471 / 122.880 = **5,27 %** | 58.276 / 860.160 = **6,78 %** |

Ein offenes Inventarbrett wuerde den unteren Bereich fast vollstaendig aendern
(vgl. Kontrolle unten: 4,14 Mio. deckende Brettpunkte). Die Klicks erreichen
das Spiel (Ego laeuft von `(173,318)` nach `(343,349)` und `(320,431)`), aber
das Inventar wird im 8-Bit-Bild nicht geoeffnet.

Zusatzlauf `run_before` (gleicher Aufbau, `keyh i` + `key i` + `inv`):
118 Bildpaare, ebenfalls **0** mal `inv=1`. Der Harness-Befehl `inv` meldet
`invScript=0`. `VAR_INVENTORY_SCRIPT` ist bei v8 die Variable 57
(`vars.cpp:496-555`); sie steht in diesem Spielstand auf 0, der Engine-Weg
`runInventoryScript(1)` laeuft damit leer.

Derselbe Befund steht bereits in `reports/konform/BEFUND_37sicht.md`
(Abschnitt „Ergebnis“, Zeile 12, Lauf vom 04.12.2026): „Right-Click, Taste i
und `HD_JUMP_ROOM=9` oeffnen das Brett ebenfalls nicht.“ Das war **vor** dem
#50-Merge (`8e30626`, 05.12. 12:45) und vor diesem Lane-Branch. Die hier
gemessene Nicht-Oeffnung ist damit nicht durch #50 entstanden.

## 2. Reproduktion B – Raum 12 per `--boot-param=12`

- Skript: `reports/konform/issue53/run_boot12.sh`
- Start: `--path=game --boot-param=12 comi`, danach `dump`, `keyh i`, `dump`,
  `inv`, `dump`.
- Dumps: **44** `h*.ppm`.
- Ergebnis: **0** mal `inv=1`, **0** mal `RENDER/CULL obj=114`, **0** mal
  `inv-board`; `invScript=0`.

## 3. Kontrolle C – Spielstand 99, Raum 14, Inventar bereits offen

- Skript: `reports/konform/issue53/run_slot99.sh`
- Start ohne `--boot-param`, `HD_LOAD_SLOT=99`, Raum 14.
- Dumps: **28** Bildpaare; davon **142** FRAMESTATE-Zeilen mit `inv=1`.
- `step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910`
  erscheint **5x** (F=90,120,150,180,210).
- `_hdInventoryOpen` springt ohne Zutun von 0 auf 1 (t=12318), nachdem der
  Raumwechsel nach 14 das Brett im 8-Bit-Bild sichtbar gemacht hat.
- Damit ist der HD-Kompositpfad (Brett + `_hdVerbSurface`-Reset) auf `main`
  intakt; das gesuchte Problem liegt davor.

## 4. Codestellen und Ursachenpruefung

- `_hdInventoryOpen` wird in jedem Bild zurueckgesetzt:
  `gfx.cpp:2087`.
- `inventoryActive` (nur fuer Inventarsymbole relevant) verlangt
  `!_bootParam && _userPut != 0 && obj==114 && visiblePixels > sw*sh/4`:
  `gfx.cpp:3315-3317`. In `--boot-param`-Laeufen ist `_bootParam != 0`, also
  diese Erkennung dauerhaft aus.
- Das Brett selbst wird unabhaengig davon nur dann als HD-Ebene gemerkt, wenn
  mehr als ein Viertel seiner Flaeche im 8-Bit-Bild sichtbar ist:
  `gfx.cpp:3341-3350` (`hdInvBoardDeferred`).
- Gesetzt wird `_hdInventoryOpen` beim spaeten Brett (`gfx.cpp:4892`) bzw. beim
  gross gezeichneten Objekt 114 (`gfx.cpp:3426`). Die Verbflaeche wird in
  `gfx.cpp:4940-4946` komponiert, gesetzt in `verbs.cpp:1274`, zurueckgesetzt
  in `gfx.cpp:5002-5004`.
- `git log -S` auf den Bedingungen:
  - `inventoryActive`/`bootJumpNoUi`: `39326ce3` (19.10.), Praezisierung
    `a7d38596` (20.10.).
  - `hdInventoryActiveThisFrame`: `a56ded60` (#15, 03.12.).
  - `hdInvBoardDeferred`: `d9d3f694` (#37, 03.12.).
  - #50 `2b546b8a`/Merge `8e30626` aendert nur `gfx.cpp:2864`
    (`_hdForceRoomRefresh`) und `saveload.cpp` (`_fullRedraw`,
    `_hdForceRoomRefresh`); kein Inventarpfad.
- Damit hat keiner der Merges #37/#50/#15 die Vorbedingung „8-Bit-Bild zeigt
  das Brett“ veraendert. #15/#37 lesen diese Bedingung nur aus und zeichnen
  danach. Wird das Brett im 8-Bit-Bild nicht sichtbar, kann keine der drei
  Aenderungen es in HD sichtbar machen.

## 5. Bezug zu #52

Der AUTO-Fall aus #52 ist in Kontrolle C reproduziert: Laden/ Raumwechsel nach
Raum 14 macht das Brett im 8-Bit-Bild sichtbar, `gfx.cpp:3341-3350` merkt es
als HD-Ebene, `gfx.cpp:4892` setzt `_hdInventoryOpen=1` (142 Bilder). Das ist
kein neuer Pfad aus #50, sondern die seit #37 gewollte Brett-Komposition bei
sichtbarem Brett. Gemessen: `inv=1` ab t=12318 ohne Eingabe.

## 6. Urteil

- Reproduktion #53: **ja** – in Raum 9 und 12 bleibt `_hdInventoryOpen=0`,
  kein Brett im 8-Bit- und HD-Bild (0 von 293 FRAMESTATE-Zeilen `inv=1`,
  0 `RENDER/CULL obj=114`, 0 `inv-board`).
- Regression durch #50/#37/#15 im HD-Komposit: **nein, nicht belegt, fuer #50
  widerlegt**. Der HD-Pfad zeichnet ein sichtbares Brett korrekt (Kontrolle C,
  `drawn=4137910`). Der Abbruch liegt vor der HD-Erkennung: Das 8-Bit-Bild
  zeigt in der Messung kein Brett, und in `--boot-param`-Laeufen schaltet
  `gfx.cpp:3315` (`bootJumpNoUi`) die Inventar-Erkennung zusaetzlich ab. Dass
  Taste i/Right-Click in Raum 9 das Brett nicht oeffnen, ist bereits fuer den
  Stand **vor** #50 in `BEFUND_37sicht.md` (04.12.) belegt; #50 hat diesen
  Pfad nicht angefasst (`gfx.cpp:2864` Refresh, `saveload.cpp` Flags).
- Code-Aenderung: **keine**. Eine einzeilige Aenderung an
  `gfx.cpp:3315-3317` oder `3341-3350` wuerde nur die HD-Erkennung lockern,
  nicht das fehlende 8-Bit-Brett erzeugen; sie waere damit nicht gemessen.

## 7. Dateien

```
Befund      reports/konform/BEFUND_53.md
Skripte     reports/konform/issue53/run_click.sh
            reports/konform/issue53/run_boot12.sh
            reports/konform/issue53/run_slot99.sh
            reports/konform/issue53/run_probe.sh
            reports/konform/issue53/xkey.py
Rohdaten    reports/konform/issue53/run_click/ (55 Paare, vor/nach)
            reports/konform/issue53/run_boot12/ (44 Paare)
            reports/konform/issue53/run_slot99/ (Kontrolle offen, 28 Paare)
            reports/konform/issue53/run_before/ (118 Paare)
```
