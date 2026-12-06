# BEFUND 53i – Kommt das Inventarbrett im aktuellen main-Build wirklich auf den Schirm?

Stand: Branch `fix/lane-b53i` auf `origin/main` = `b408b520` (05./06.12.2026).
Kein Fix, keine Engine-Aenderung. Nur Messlauf, Bild und dieser Befund.

## Frage

Wenn Taste `i` in Raum 14 (Spielstand 99) den Inventarzustand umschaltet: Wird
das HD-Inventarbrett (Objekt 114 bzw. die deferred Surface) dann tatsaechlich
gezeichnet, oder werden nur die Zaehler (`inv=`, `inv-board`, `invActive`)
hochgezaehlt? Die #52-Grenze sitzt in `gfx.cpp:3351` (`inventoryActive`).

## Ergebnis in einem Satz

**Ja, das Brett kommt auf den Schirm.** Im key-gesteuerten offenen Fenster
`F=200..205` steht `INVBOARD obj114 ... invActive=1` und in jedem dieser Bilder
`INVBOARD overlay deferred=1`; der Nachher-Dump (`F=201`) unterscheidet sich im
selben Ausschnitt in **1.135.984 Pixeln (92,45 %)** vom Vorher-Dump (`F=199`),
und der 8-Bit-Referenzdump wechselt im selben Fenster von Raumbild auf Brett
(84,22 % geaenderte Pixel). Das ist kein reiner Zaehler-Effekt.

## Messaufbau

- Build:
  ```bash
  bash /opt/data/projects/comi-hd/autopilot/build-lane.sh \
    /opt/data/worktrees/comi-b/scummvm/fork/build-x11
  ```
  Kein Output (Binary aktuell, `scummvm` 23:42, alle Fork-Quellen aelter).
- Lauf: `reports/konform/issue53/run_53i.sh 99 14` (Kopie von `run_53f.sh`).
  Zusaetzlich `HD_TRACE_INVBOARD=1`; `HD_CAPTURE_STEP=2` statt 5. Gepresst wird
  wie in 53f mit `keyh i` + `key i`, d.h. zwei Key-Events je Paar; das erste
  Paar schliesst das beim Laden offene Brett, das zweite oeffnet es (`F=200`)
  und das naechste `key i` schliesst es wieder (`F=206`). Ausgewertet wird das
  Oeffnen `F=200..205`.
- Warten auf `INVKEY exec entry ... userPut=[1-9]`; `dump` vor/nach den Tasten.
  Bildfolge: `HD_DUMP_SEQ=1 HD_CAPTURE_INV=1 HD_CAPTURE_FRAME=1`, `h*.ppm`
  1280x960 (HD-Komposit, halbiert), `r*.ppm` 378x480 (8-Bit-Referenz).
- Xvfb `:99` lief; nur ein ScummVM-Prozess, danach beendet.

## Rohzeilen (aus `run_53i_slot99/hd_state.log`, Datei:Zeile)

```
1939:F=197 INVBOARD obj114 vis=2208 sw=378 sh=472 need=44604 invActive=0 invOpen=0 room=14 userPut=1 frame=197
1951:F=199 INVBOARD obj114 vis=2208 sw=378 sh=472 need=44604 invActive=0 invOpen=0 room=14 userPut=1 frame=199
1954:F=200 INVKEY key ascii=105 keycode=105 userPut=1 mks=0 room=14
1961:F=200 INVBOARD obj114 vis=152704 sw=378 sh=472 need=44604 invActive=1 invOpen=0 room=14 userPut=1 frame=200
1967:F=200 INVBOARD overlay deferred=1 surf=2560x1888 pos=(0,0) room=14 frame=200
1981:F=201 INVBOARD overlay deferred=1 surf=2560x1888 pos=(0,0) room=14 frame=201
2037:F=205 INVBOARD overlay deferred=1 surf=2560x1888 pos=(0,0) room=14 frame=205
2040:F=206 INVKEY key ascii=105 keycode=105 userPut=1 mks=0 room=14
2045:F=206 INVBOARD obj114 vis=1072 sw=378 sh=472 need=44604 invActive=0 invOpen=0 room=14 userPut=1 frame=206
```

Deferred-Zeichnung mit Pixelzahl (wird nur alle 30 Bilder gedruckt, deshalb im
kurzen key-Fenster nicht enthalten; der naechstliegende Druck liegt im
Lade-offenen Fenster):

```
1276:F=120 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
1544:F=150 step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910
```

`inv`-Zustand (aus `FRAMESTATE`, nur Wechsel):

```
t=3256  userPut=1 inv=0
t=17567 userPut=1 inv=1   # beim Laden offen
t=23415 userPut=1 inv=0   # nach erstem Tastenpaar geschlossen
t=29382 userPut=1 inv=1   # key-gesteuert offen (F=200)
t=30414 userPut=1 inv=0   # naechstes key i (F=206)
```

Quellstellen: `INVKEY key ascii` `input.cpp:604`; `INVKEY input area=4 ...
path=key` `verbs.cpp:678`; `INVBOARD obj114 ... invActive` `gfx.cpp:3348`;
Gate `gfx.cpp:3351`; `INVBOARD overlay deferred` `gfx.cpp:4885`;
`step2.6c ... drawn` `gfx.cpp:4907`; `FRAMESTATE ... inv=` `gfx.cpp:2042`.

## Vorher/Nachher-Zahlen

Gewaehlte Dumps (gleicher Kamera-/Raumzustand, `frames.txt`):
`h00055.ppm` = `F=199` (vorher, `inv=0`) und `h00056.ppm` = `F=201`
(nachher, `inv=1`, direkt nach `F=200 INVKEY key ascii=105`).
Gemeinsame Bounding-Box aus der Vorher/Nachher-Differenz:
`(0,0)-(1269,943)` = 1.270 x 944 = 1.198.880 Pixel.

| Groesse | Vorher `h00055` (`F=199`) | Nachher `h00056` (`F=201`) |
|---|---:|---:|
| `INVBOARD obj114 ... invActive` | `0` | `1` |
| `INVBOARD overlay deferred=1` | fehlt | vorhanden |
| geaenderte Pixel vs. Gegenframe | 0 (Referenz) | **1.135.984** |
| Anteil am 1280x960-Komposit | 0 % | **92,45 %** |
| Brettflaeche im selben BBox | 0 px (Raumbild) | **1.135.984 px** |
| 8-Bit-Referenz `r*.ppm` | `F=199` Raumbild (Mittel 106/126/134) | `F=201` Brett (Mittel 122/73/45) |
| 8-Bit geaenderte Pixel | 0 (Referenz) | **152.815 / 181.440 = 84,22 %** |

Nachrechnen im Laufverzeichnis:

```bash
cd reports/konform/issue53/run_53i_slot99
python3 - <<'PY'
import numpy as np
from PIL import Image
def load(p): return np.asarray(Image.open(p).convert("RGB")).astype(int)
a=load("dumps/h00055.ppm"); b=load("dumps/h00056.ppm")
d=np.any(a!=b,axis=2); ys,xs=np.where(d)
print("changed", int(d.sum()), "of", d.size, "bbox", xs.min(),ys.min(),xs.max(),ys.max())
ra=load("dumps/r00055.ppm"); rb=load("dumps/r00056.ppm")
dr=np.any(ra!=rb,axis=2)
print("ref changed", int(dr.sum()), "of", dr.size)
PY
```

Nachher-Bild: `reports/konform/issue53/BILD_53i_nachher.png` (aus
`dumps/h00056.ppm`, unveraendert 1280x960). Vorher-Bild optional:
`reports/konform/issue53/BILD_53i_vorher.png` (aus `dumps/h00055.ppm`).

## Grenze der Aussage

- Gemessen ist **nur Slot 99 / Raum 14**. Raum 9 (Slot 4, leeres Inventar) ist
  laut 53h ein anderer Zweig und hier nicht erneut geprueft.
- Das key-gesteuerte offene Fenster ist kurz (`F=200..205`, 6 Bilder), weil
  `keyh i` und `key i` je einen Toggle ausloesen; das naechste `key i` schliesst
  bei `F=206` wieder. Die Bildfolge (`HD_CAPTURE_STEP=2`) trifft davon
  `F=201/203/205`; `h00056` und `h00057` unterscheiden sich nur in 6 Pixeln.
- `invOpen=0` in den `INVBOARD obj114`-Zeilen ist kein Widerspruch:
  `_hdInventoryOpen` wird pro Bild in `gfx.cpp:2087` zurueckgesetzt und erst im
  Overlay-Schritt `gfx.cpp:4905` gesetzt, also nach der obj114-Zeile. Beweis
  fuer die Sichtbarkeit sind die `overlay deferred=1`-Zeilen und der
  Pixelvergleich, nicht das `invOpen`-Feld.
- `drawn=4137910` stammt aus `F=150` (Lade-offenes Fenster), nicht aus
  `F=200..205`; dort greift nur der 30-Bilder-Takt. Die gemessene
  Vorher/Nachher-Differenz deckt das key-gesteuerte Fenster direkt ab.
- Kein Engine-Fix, keine Code-Aenderung, kein zusaetzliches Logging. Der
  Widerspruch „Zaehler vs. Bild“ ist fuer diesen Fall ausgeraeumt; eine
  Aussage ueber die Ursache von #53 insgesamt ist damit nicht verbunden.

## Dateien

```
Befund      reports/konform/BEFUND_53i.md
Skript      reports/konform/issue53/run_53i.sh
Lauf        reports/konform/issue53/run_53i_slot99/{hd_state.log,run.log,dumps/}
Stdout      reports/konform/issue53/run_53i_slot99.stdout
Bilder      reports/konform/issue53/BILD_53i_nachher.png
            reports/konform/issue53/BILD_53i_vorher.png
```
