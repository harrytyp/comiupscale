# BEFUND 35 – Cursor-Glitch bis zum ersten Klick / nach Rueckkehr vom Schiff

**Ergebnis:** Auf dem Linux-Build (origin/main `ab24336a`, HD-Pack im
`/opt/data/local/comi-hd-repo`) ist der gemeldete Cursor-Glitch **nicht
reproduzierbar**. Der Cursor behaelt in den ersten Bildern und nach der
Rueckkehr nach Raum 9 seine Form. Der einzige messbare Zustandswechsel ist ein
Farbunterschied von 37 Pixeln mit maximal 6 Stufen je Kanal (Summe max. 24),
also unter dem Messkriterium "Summe der drei Kanaldifferenzen > 25". Kein
erzwungener Fix.

Gemessen mit demselben Kriterium wie in den anderen Befunden: ein Pixel zaehlt
als abweichend, wenn `|dR|+|dG|+|dB| > 25`.

## 1. Cursor-Pfad im Fork (Zeilen)

| Aufgabe | Datei:Zeile | Code |
|---|---|---|
| Cursor ins HD-Komposit zeichnen (normaler Pfeil) | `engines/scumm/gfx.cpp:4590-4591` | `if (_hdCursorObject == 0 && _hdComposite.getPixels()) hdDrawCursorInto(&_hdComposite, _hdScale, _mouse.x, _mouse.y);` |
| Cursor-Zeichner, Skalierung um `k` | `engines/scumm/gfx.cpp:1372-1423` | `hdDrawCursorInto(surf,k,mx,my)`; `ox=(mx-hsx)*k`, `oy=(my-hsy)*k` (1384-1385), Pixelblock `k*k` (1410-1419) |
| Cursor verstecken/blanken fuer HD-Objekt | `engines/scumm/gfx.cpp:4611-4612` | `CursorMan.replaceCursor(blank,1,1,0,0,0,true); // blank cursor instead of hiding` |
| Cursor nach HD-Neuaufbau neu zeichnen lassen | `engines/scumm/gfx.cpp:615-620` | `CursorMan.showMouse(false); CursorMan.showMouse(true);` (abschaltbar mit `HD_CURSOR_FIX_OFF`) |
| Engine setzt Cursor im Screenformat (32 Bit) | `engines/scumm/cursor.cpp:433-438` | `Graphics::PixelFormat format = _system->getScreenFormat(); CursorMan.replaceCursor(...,&format);` |
| Backend skaliert Cursor mit `scaleFactor` | `backends/graphics/surfacesdl/surfacesdl-graphics.cpp:2369-2382` | `cursorScale=_videoMode.scaleFactor; rW=w*cursorScale; rH=h*cursorScale;` |
| Wartesymbol beim Raumeintritt | `engines/scumm/gfx.cpp:2669-2680` | `CursorMan.replaceCursor(*waitSurf, waitSurf->w/2, waitSurf->h/2, 0, true); _system->updateScreen();` |
| Sichtbarkeit jeden Frame | `engines/scumm/scumm.cpp:4187` | `CursorMan.showMouse(_cursor.state > 0);` |

## 2. Die drei Kandidaten, der Reihe nach

**Kandidat 1 – Textur erst beim naechsten Ereignis: Mechanismus vorhanden, aber
nicht sichtbar.** Ohne Mausereignis bleibt der vom Backend gezeichnete
Cursor-Fingerabdruck 80 Blits lang `d44230a2`; sobald ein Mausereignis kommt, ist
es `77a0f246` (`run_room9_nomouse.log` / `run_room9_mouse.log`). Die beiden
80x56-Surfaces enthalten aber denselben Cursor-Inhalt (belegte Zeilen
`y=0..13`, im Komposit als 80x14-Streifen bei 2x sichtbar). Es
aendern sich nur **37 von 4480 Pixeln**, maximal **6
je Kanal**, Summe maximal **24**. Bei `>25` sind es **0** abweichende Pixel.
Der in `gfx.cpp:617-620` erzwungene Neuzeichner greift, der Rest ist ein
Paletten-Schatten unterhalb der Sichtbarkeitsschwelle.

**Kandidat 2 – transparente Flaeche statt Verstecken: trifft nur den
HD-Objekt-Cursor, nicht den normalen Pfeil.** `gfx.cpp:4612` setzt fuer ein
HD-Inventar-/Ladeobjekt einen 1x1-Blank. Der normale Cursor wird dagegen in
`gfx.cpp:4590-4591` ins Komposit gemalt. Messung: `h00000.ppm` und
`h00000_cur.ppm` sind pixelgleich (max. Kanaldifferenz **0**; nur dieses eine
Paar liegt als Beleg vor). Im Komposit gibt es je Aufnahme genau **eine**
zusammenhaengende Cursor-Flaeche (h00000: 4240 px bei x=140..299/y=62..89,
h00020: 4240 px bei x=572..731/y=430..457); eine zweite weisse Komponente, also
ein Cursor-Rest, existiert nicht. Ein 1x1-Blank bleibt auch nicht als sichtbarer Rest stehen.

**Kandidat 3 – 8-Bit-Surface mit `scale`: nicht belegt.** `CursorMan` erhaelt in
`cursor.cpp:433-438` das Screenformat (hier 32 Bit); in allen Laeufen steht
`CURSORDATA w=80 h=56 bpp=4`. Die HD-Zeichnung skaliert in `gfx.cpp:1384-1385`
mit `k=_hdScale=4`, der Backend-Cursor in `surfacesdl-graphics.cpp:2375` mit
`_videoMode.scaleFactor=4`. Kein 8-Bit-Format in den ersten Bildern.

## 3. Reproduktionsversuche und Zahlen

Alle Laeufe auf eigenem Display `:96`, Cursor ueber `HD_MOUSE_AT=1280,960`
deterministisch auf virtuell `(320,240)`; `FRAMESTATE` in `run/hd_state.log`
belegt `mx=320 my=240`.

| Lauf | Aufruf (Kurzform) | Cursor-Befund |
|---|---|---|
| Raum 9 Start | `--boot-param=9`, 50 Aufnahmen | erster Dump `h00000` schon sauber; Cursor bei ppm `(640,480)`; 150 Blits `77a0f246`, 3 Blits `d44230a2` (Start/Klick) |
| Raum 9 ohne Mausereignis | gleiches, ohne `HD_MOUSE_AT` | 80/80 Blits `d44230a2`; Surfaceinhalt identisch zur Ereignis-Variante bis auf 37 Pixel / max. 6 Stufen |
| Raum 9 mit Mausereignis | `HD_MOUSE_AT` | 1 Blit `d44230a2`, danach 80 Blits `77a0f246` |
| Start Raum 87 | `--boot-param=87`, 9 Aufnahmen | Cursor 16x16, vier animierte Hashes, kein grosses HD-Objekt als Cursor |
| Rueckkehr Schiff -> 9 | `--boot-param=9`, FIFO `room 35`, dann `room 9` | je Raumwechsel genau **1** Blit 320x224-Wartesymbol (`t=5250`, `t=13176`), danach 80x56; Wartezeit 391 ms bzw. 105 ms |
| Klick | FIFO `click 320 240` | Hash 2 Blits `d44230a2` statt `77a0f246`, danach zurueck; Inhalt wie oben max. Summe 24 |

**Zahl der Frames bis zum ersten sauberen Bild:** `0` – schon die erste
Komposit-Aufnahme `h00000` ist sauber; es gibt keine Aufnahme mit Cursor-Rest.
**Pixelzahl der Cursor-Reste im Komposit:** `0` bei `>25` (h vs. h_cur
pixelgleich; je Aufnahme genau eine Cursor-Flaeche).
**Aendert ein Klick den Zustand?** Ja, den Hash fuer 2 Blits; nein, die sichtbare
Form (max. Kanaldifferenz 6, Summe 24, unter der Schwelle).

Der Vergleich der beiden Cursor-Surfaces:
`report/konform/issue35/cursor_before_event.png` und `cursor_after_event.png`;
die Auszaehlung steht in Abschnitt 2.

## 4. Sichtpruefung Raum 9

`sicht.sh` auf `:99` ergab **Korrelation 0.114** (8bit 640x480 / hd 1600x1200);
fremde Fenster von Lane A/B. Eigener Screenshot-Lauf auf `:96` ergab **0.123**,
weil der HD-Lauf wegen der langsameren Komposition zu einem anderen
Spielzeitpunkt stand. Deshalb wurde das Paar aus **einem** HD_DUMP_SEQ-Lauf
genommen: `h00020.ppm` (HD mit Cursor) gegen `r00020.ppm` (8-Bit-Referenz
desselben Frames), hochskaliert auf 1280x960. **Korrelation 0.872** (>0,8).
Herkunft steht in `reports/sicht/35/meta.json`.

Die 8-Bit-Referenz aus dem Engine-Puffer enthaelt den Hardware-Cursor nicht;
der Cursor ist im HD-Komposit an der bekannten Stelle `(320,240)` sichtbar.
Deshalb steht in der Frage ausdruecklich, welche Windows-Beobachtung als
Naechstes zu belegen ist.

## 5. Diagnose-Ergaenzung (deterministische Cursor-Aufnahme)

`HD_CURSOR_BLIT_DUMP=<dir>` legt in
`backends/graphics/surfacesdl/surfacesdl-graphics.cpp` (nach dem CURSORBLIT-Log)
das tatsaechlich gezeichnete Cursor-Surface je neuem Hash als BMP ab. Damit
laesst sich der Cursorinhalt belegen, nicht nur seine Position. Ohne die
Variable aendert sich nichts.

## 6. Dateien

- `reports/konform/issue35/run_room9_click.log`
- `reports/konform/issue35/run_room9_nomouse.log`
- `reports/konform/issue35/run_room9_mouse.log`
- `reports/konform/issue35/run_room9_fixoff.log`
- `reports/konform/issue35/run_return_ship.log`
- `reports/konform/issue35/cursor_before_event.png`
- `reports/konform/issue35/cursor_after_event.png`
- `reports/konform/issue35/cursor_nomouse.png`
- `reports/konform/issue35/composite_cursor_h00000.png`
- `reports/konform/issue35/composite_cursor_h00000_cur.png`
- `reports/konform/issue35/composite_cursor_h00020.png`
- `reports/konform/issue35/reference_8bit_r00020.png`
- `reports/sicht/35/` (`hd.png`, `8bit.png`, `diff.png`, `messung.txt`, `meta.json`, `index.html`)

## 7. Nachrechnen

```
# Cursor-Hashes und Wartesymbol
grep -o 'w=[0-9]* h=[0-9]* hash=[0-9a-f]*' reports/konform/issue35/run_room9_click.log | sort | uniq -c
grep -E 'CURSORBLIT.*w=320 h=224' reports/konform/issue35/run_return_ship.log

# 37 Pixel / max. 6 je Kanal / Summe 24:
/opt/data/local/comi-hd-repo/venv/bin/python - <<'PY'
from PIL import Image; import numpy as np
a=np.asarray(Image.open('reports/konform/issue35/cursor_before_event.png')).astype(int)
b=np.asarray(Image.open('reports/konform/issue35/cursor_after_event.png')).astype(int)
d=np.abs(a-b); print((d.sum(2)>0).sum(), [int(d[...,i].max()) for i in range(4)], int(d.sum(2).max()))
PY
```
