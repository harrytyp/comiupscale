# Befund 55g – Verb-Coin + offenes Inventar als Pixelpaar messen

Stand: 2026-12-07. Lane `comi-b`, Branch `fix/lane-b55g`, Basis `origin/main` `e554e43a`.
Fortsetzung von `reports/konform/BEFUND_55f.md`.

## Issue

GitHub #55: Der Verb-Coin erscheint hinter dem Inventar statt davor und ist dadurch nicht
bedienbar; reproduzierbar in Raum 9, laut Melder in allen Raeumen.

## Frage

Verdeckt das HD-Inventarbrett den bereits erzeugten Verb-Coin, und an welcher Stelle der
HD-Komposition (`gfx.cpp`) passiert das?

## Ergebnis kurz

**Ja, das Brett verdeckt den Coin.** Im identischen Frame F=750 (Raum 9, Kamera
`0 0 640 480`) werden **174.298 von 219.008 Pixeln** der Coin-Hauptflaeche
`(1520,276)-(1984,748)` (79,6 %) von Step 2.6c (`gfx.cpp:5031-5058`, Schreibstelle
`gfx.cpp:5048`) mit dem Brett ueberschrieben. Im 8-Bit-Layer liegt der Coin dagegen
**ueber** dem Brett (Differenz zum Brett-ohne-Coin-Bild: 10.752 Pixel, BBox
`(380,69)-(496,187)` = exakt die Coin-Flaeche). Der Fix (Coin-Actors `_layer < 0` erst
nach Step 2.6d zeichnen) stellt 174.290 Coin-Pixel innerhalb derselben BBox wieder her;
alle Aenderungen liegen innerhalb der Coin-BBox, das 8-Bit-Bild bleibt unveraendert.

## Messaufbau

- Build ueber `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11` (rc=0), Xvfb `:99`, Slot 99.
- Raum 9, HD-Capture `HD_CAPTURE_ROOM=9 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1`.
- Coin nach 55f: Cursor `(440,160)`, linke Taste auf der Szene bei geschlossenem Inventar,
  Skript 42 setzt `bitvar8`, Skript 65 erzeugt Actor 50 (`BEFUND_55f.md`).
- Inventar: `inv` ist in Raum 9 wirkungslos (`VAR_INVENTORY_SCRIPT == 0`); rechte Taste
  nimmt den Spielpfad, ist aber waehrend gehaltener linker Taste blockiert
  (`_userPut != 0`, `INVKEY exec skip reason=userPutOrMks`). Der Zustand „Coin lebt,
  Inventar offen“ wird daher ueber den Engine-Schalter hergestellt:
  `setvar 57 46` (Inventar-Skriptnummer) und `inv` bei weiter gehaltener linker Taste.
  Das ist derselbe Inventar-Skriptpfad wie beim rechten Klick (`script 46`).
- Fuer den Vorher/Nachher-Vergleich im **selben** Frame wurden zwei temporaere
  Diagnose-Dumps um Step 2.6c gelegt:
  `5_vor_brett` direkt vor dem Brett-Block, `6_nach_brett` direkt nach 2.6c/2.6d.
  Sie sind mit `HD_DUMP_STEPS=1 HD_DUMP_FULL=1 HD_DUMP_AT=750` nur bei Frame 750 aktiv
  und wurden nach der Messung wieder entfernt (der Commit enthaelt nur den Fix).

## Befund

### 1. Natuerlicher Input-Pfad: Coin und Brett sind nie gleichzeitig da

Lauf `coin_inv3` (linke Taste echt per XTest, dann loslassen, dann rechter XTest-Klick):

| Groesse | Wert |
|---|---|
| Actor 50 gezeichnet | F=708..735 |
| HD-Brett (`INVBOARD overlay deferred=1`) | F=737..756 |
| gemeinsame Frames | **0** |

Das Oeffnen des Inventars raeumt den Coin-Actor im naechsten Frame ab. Ein
`release` + Rechte-Taste zeigt deshalb nie beide gleichzeitig. Fuer die Verdeckungsfrage
wurde der Inventar-Skriptpfad bei gehaltener linker Taste benutzt (Abschnitt 2).

### 2. Coin und Brett im selben Zustand (Lauf `force_inv`)

`setvar 57 46` + `inv` bei gehaltener linker Taste:

| Groesse | Wert |
|---|---|
| Actor 50 gezeichnet | F=705..782 |
| HD-Brett | F=736..782 |
| gemeinsame Frames | **47** (F=736..782) |

Frame F=750 ist der Messframe:
- Actor 50: Kostuem 1, Haupt-Cel 63, HD-Position `(1520,276)`, Groesse `464x472`
  (= 8-Bit `(380,69)`), Sortierschluessel 2160 (`-1 * 2000`).
- HD-Brett: `surf=2560x1888`, `pos=(0,0)`, `step2.6c ... drawn=4137910` deckende Pixel.
- Kamera unveraendert `0 0 640 480`.

### 3. Pixelvergleich vor Fix: Brett schreibt den Coin zu

Vergleich der Zwischenstaende `5_vor_brett` und `6_nach_brett` von F=750
(2560x1920, volle Aufloesung):

| Messung | Pixel | Bezug |
|---|---|---|
| Step 5 -> Step 6 gesamt geaendert | **810.111** | BBox `(116,276)-(2161,1676)` |
| davon in Coin-Hauptflaeche `(1520,276)-(1984,748)` | **174.298 / 219.008 = 79,6 %** | Coin-BBox |
| davon in Coin-Huelle (inkl. zweitem Limb) `(1520,276)-(2070,938)` | 191.394 / 364.100 = 52,6 % | Coin-Huelle |
| Coin in Step 5 vorhanden (Step 3 -> Step 5, Coin-BBox) | **178.598 / 219.008 = 81,5 %** | Coin vor Brett |
| Coin in Step 6 noch vorhanden (Step 3 -> Step 6, Coin-BBox) | **4.300 / 219.008 = 2,0 %** | Coin nach Brett weg |

Der Coin ist in Step 5 (nach Step 2.6/2.6b) vorhanden und wird von Step 2.6c/2.6d
deckend ueberschrieben. Die verbleibenden rund 20 % der BBox sind die transparenten
Anteile des Coin-Sprites, nicht sichtbarer Coin.

### 4. Gegenprobe im 8-Bit-Layer

8-Bit-Referenz (`HD_DUMP_REF=1`, Frame 750, 640x480) im Zustand Coin+Brett gegen
denselben Zustand ohne Coin (`boardonly`):

| Messung | Wert |
|---|---|
| geaenderte Pixel gesamt | **10.752** |
| BBox | **`(380,69)-(496,187)`** |
| davon in Coin-BBox `(380,69)-(496,187)` | 10.752 / 13.688 = 78,6 % |

Die 8-Bit-Differenz liegt exakt in der Coin-Flaeche `8bit=(380,69)` `464/4 x 472/4`
= `116x118`. Das bestaetigt die 8-Bit-Reihenfolge
`drawBlastObjects()` (Brett) -> `processUpperActors()` (Coin, `actor.cpp:2556`) und
damit Coin **ueber** Brett. Der HD-Pfad kehrte diese Reihenfolge um.

### 5. Fix und dieselbe Messung erneut

Minimale Aenderung in `gfx.cpp` (nur Coin-Actors `_layer < 0`, kein Schalter fuer andere
Objekte):

- Step 2.6 zeichnet nur noch `_layer >= 0` (`drawCostumeEntries(false)`, `gfx.cpp:4835`;
  Filter `gfx.cpp:4180`).
- Nach Step 2.6c/2.6d wird derselbe Durchlauf fuer `_layer < 0` wiederholt
  (`drawCostumeEntries(true)`, `gfx.cpp:5085`).
- Die Upper-Actors werden vor Step 2.6b als „HD gezeichnet“ markiert
  (`gfx.cpp:4171-4175`), damit die 8-Bit-Nachzeichnung sie wie bisher ausspart.

Erneute Messung bei F=750 (Lauf `fix750` mit denselben Diagnose-Dumps):

| Messung | Pixel | Bezug |
|---|---|---|
| Fix-Endbild gegen altes Brett-ohne-Coin-Endbild | **174.290** | BBox **`(1520,276)-(1984,748)`**, exakt Coin-BBox |
| Aenderungen ausserhalb der Coin-BBox | **0** | 174.290 gesamt = 174.290 in Coin-BBox |
| 8-Bit-Bild Fix gegen vorher (Coin+Brett) | **32** | nur Animation/Cursor, kein Layoutunterschied |

Regulaere 1280x960-Sequenzdumps (ohne Diagnose-Instrumentierung, Lauf `finalcheck`),
F=750 Fix gegen F=750 `boardonly`: **45.868** geaenderte Pixel, BBox
`(760,138)-(992,820)`; in der 55f-Coin-BBox `(760,138)-(992,374)` sind es
**45.058 / 54.752 = 82,3 %**. Der Coin liegt damit nach dem Fix sichtbar ueber dem Brett.

## Beleg-Tabelle

| Frage | Antwort | Beleg (Datei:Zeile / Befehl) |
|---|---|---|
| Wird der Coin in Raum 9 erzeugt? | Ja, Actor 50, Kostuem 1, ab F=705/708 | `beleg_auszug.txt`; `BEFUND_55f.md` |
| Sind Coin und offenes Brett im natuerlichen Input gleichzeitig da? | Nein: Coin F=708..735, Brett ab F=737 | `beleg_auszug.txt` |
| Wie wird der Zustand „Coin + Brett“ gemessen? | `setvar 57 46` + `inv` bei gehaltener linker Taste; 47 gemeinsame Frames F=736..782 | `beleg_auszug.txt`; `run_55g_force_inv.sh` |
| Verdeckt Step 2.6c den Coin? | Ja: 174.298 / 219.008 Pixel (79,6 %) der Coin-BBox ueberschrieben | `measure_55g.json`; `step_5_vor_brett_F750.ppm` / `step_6_nach_brett_F750.ppm` (lokal) |
| Wo im Code wird das Brett geschrieben? | Step 2.6c, deckender Schreibvorgang `dstRow[mx] = pix` | `gfx.cpp:5031-5058`, Schreibstelle `gfx.cpp:5048` |
| Was zeichnet den Coin vorher? | Step 2.6 (HD-Kostuem, inkl. `_layer < 0`), danach Step 2.6b (8-Bit-UI) | `gfx.cpp:4176-4836`, `gfx.cpp:4905-5030` |
| 8-Bit: Coin ueber oder unter dem Brett? | Ueber dem Brett: Diff 10.752 px, BBox = Coin-Flaeche | `hd_ref_coinboard_F750.ppm` vs. `hd_ref_boardonly_F750.ppm`; `measure_55g.json` |
| Was ist die konkrete Ursache? | HD-Reihenfolge 2.6 -> 2.6b -> 2.6c/2.6d kennt den 8-Bit-Vorrang aus `processUpperActors` nicht | `actor.cpp:2556`; `gfx.cpp:5031-5082` |
| Behebt der Fix die Verdeckung? | Ja: 174.290 Coin-Pixel innerhalb der Coin-BBox wieder da, 0 ausserhalb | `measure_55g_fix.json`; `beleg_auszug.txt` |
| Aendert der Fix das 8-Bit-Bild? | Nein: 32 Pixel Differenz (Animation), sonst identisch | `hd_ref_fix_coinboard_F750.ppm` vs. `hd_ref_coinboard_F750.ppm` |

## Urteil

**Verdeckt: ja.** Ursache ist die HD-Komposition: Step 2.6c schreibt das
HD-Inventarbrett (`gfx.cpp:5048`) nach Step 2.6/2.6b deckend ueber den dort bereits
gezeichneten Coin-Actor mit `_layer < 0`. Die 8-Bit-Engine zeichnet denselben Actor in
`processUpperActors()` (`actor.cpp:2556`) erst nach der Inventartruhe und damit darueber;
der HD-Pfad spiegelt diese Reihenfolge nicht.

Die minimale Aenderung zeichnet Coin-Actors (`_layer < 0`) erst nach Step 2.6c/2.6d
(`gfx.cpp:5085`). Dieselbe Messung nach dem Fix zeigt 174.290 wiederhergestellte
Coin-Pixel exakt in der Coin-BBox und keine Aenderung ausserhalb; das 8-Bit-Bild bleibt
unveraendert.

## Grenzen

- Raum 9, Slot 99, Frame 750; andere Raeume/Saves nicht gemessen.
- Der Zustand „Coin + Brett“ wird ueber den Inventar-Skriptpfad hergestellt, weil der
  rechte Klick bei gehaltener linker Taste von der Engine blockiert wird. Das ist
  derselbe Skriptpfad wie beim echten Oeffnen (`script 46`), aber keine reine
  Maus-Eingabe.
- Die Diagnose-Dumps `5_vor_brett`/`6_nach_brett` waren temporaer und sind nicht im
  Commit; die finalen Sequenzdumps (`finalcheck`, `boardonly`) belegen den Fix ohne
  Instrumentierung.
- Die Counter-Zeile `step2.6 costumes` und das HD-Debug-Overlay werden weiterhin nach
  dem Normal-Pass (vor dem Coin-Pass) ausgegeben; das aendert nur Diagnoseausgaben,
  nicht das Bild.

## Artefakte

- `reports/konform/issue55g/run_55g_force_inv.sh` – Messlauf Coin + Inventar-Skript.
- `reports/konform/issue55g/run_55g_xtest.sh`, `run_55g_xtest_hold.sh` – Input-Pfade.
- `reports/konform/issue55g/measure_55g.py`, `measure_55g.json` – Pixelzahlen vor Fix.
- `reports/konform/issue55g/beleg_auszug.txt` – relevante Logzeilen.
- `VORHER_coin_vor_brett_F750.png` – Coin in Step 5 (vor Brett).
- `NACHHER_coin_nach_brett_F750.png` – derselbe Frame nach Step 2.6c (Coin weg).
- `FIX_coin_nach_brett_F750.png` – derselbe Frame nach Fix (Coin ueber Brett).
- `GEGENPROBE_8bit_coin_ueber_brett_F750.png`, `GEGENPROBE_8bit_brett_ohne_coin_F750.png`.
- Rohdaten (grosse PPM-Folgen, Rohlogs, FIFOs) lokal unter
  `reports/konform/issue55g/` und `/opt/data/projects/comi-hd/work/dumps/`
  (nicht alle committet).
