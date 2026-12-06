# BEFUND Issue #53z: obj114 in Raum 9 (Slot 4) – Brett in keiner Ebene

Lane `comi-c`, Branch `fix/lane-c53z`, Basis `origin/main` = `e6c6e310`.
Nur Code-Lesen und Auswertung der vorhandenen Dumps, kein Codefix.

## Kurzfassung

obj114 ist in Raum 9 dieselbe 640x472-Inventar-Flaeche wie in Raum 14. Die
~35760 „sichtbaren" Pixel sind kein (Teil-)Brett: die 8-Bit-Frames aendern sich
beim I-Druck nicht. Ursache ist der Raum-/Skriptzustand: nach dem Verb-Skript 32
setzt Skript 46 in Raum 9 den Modus `var 312` nicht auf 3, und die Brettskripte
50/57/47 laufen nicht. Damit wird obj114 gar nicht in den 8-Bit-Puffer
gezeichnet; das HD-Gate `visiblePixels > sw*sh/4` verwirft es anschliessend
**korrekt**. Kein HD-Fehler.

## 1. Woher kommen `vis`, `sw`, `sh`, `need`?

Alles in `scummvm/fork/engines/scumm/gfx.cpp`:

- Trace-Zeile: `gfx.cpp:3419-3422` (`if (od.obj_nr == 114 && od.fl_object_index != 0)`).
  `need` ist dort kein Funktionsergebnis, sondern der Inline-Ausdruck
  `sw * sh / 4` (`gfx.cpp:3421`).
- `sw`/`sh` (`gfx.cpp:3342-3343`):
  `sw = MIN(od.width, visX - sx)`, `sh = MIN(od.height, visH - sy)`.
  Das ist der Schnitt der Objektflaeche mit dem sichtbaren Fenster, keine
  eigene Flaechenfunktion.
- `visX` (`gfx.cpp:2358`): `MIN(visW, MAX(0, vs->w - sdX))`, mit
  `visW = _screenWidth` (`gfx.cpp:2304`), `sdX = sdLeft = hdWindowLeft()`
  (`gfx.cpp:2316`, `gfx.cpp:1832`). `sdLeft` ist der Kamera-/Fensteranfang
  (`xstart` in `step2info`, `gfx.cpp:2672`).
- `visiblePixels` (`gfx.cpp:3344-3362`): Sparse-Zaehlung im 8-Bit-Komposit
  gegen `_hdCleanBackground`, Schrittweite 4 in x und y, danach
  `visiblePixels *= 4*4` (`gfx.cpp:3362`). Gezaehlt wird also, wie viel der
  8-Bit-Inhalt im Objektbereich vom sauberen Raumpuffer abweicht.
- `inventoryActive` (`gfx.cpp:3388-3389`): nur wenn `_bootParam == 0`,
  `_userPut != 0`, `obj == 114`, `fl_object_index != 0` **und**
  `visiblePixels > sw*sh/4`.
- Brett merken/zeichnen (`gfx.cpp:3423-3436`): nur bei
  `inventoryActive && sw > 0 && sh > 0 && visiblePixels > sw*sh/4`; sonst
  `step25_culled++` und `continue` (`gfx.cpp:3433-3436`). Fuer obj114 gibt es
  daher bewusst keine `CULL/RENDER obj=114`-Zeile.

Nachrechnen:

```
python3 - <<'PY'
print(640*472//4, 378*472//4)
PY
# -> 75520 44604
```

`need = sw*sh/4` stimmt also. Die „Flaeche" ist der sichtbare
Objektausschnitt (`sw*sh`), geliefert vom Objekt (`od.width`/`od.height`) und
vom Kamera-/Fensterdeckel `visX`/`visH`.

## 2. Warum `sw=640` in Raum 9, `sw=378` in Raum 14?

Es ist derselbe obj114 mit `od.width=640`; nur der Kameraanfang ist anders:

| Raum | `xstart` (`step2info`) | `visX = MIN(640, 640-xstart)` | `sw` |
|---|---|---|---|
| 9 | `0` (F=127) | 640 | 640 |
| 14 | `262` (F=278) | 378 | 378 |

Belege:
```
grep -a 'F=127 step2info' reports/konform/issue53/x/dumps_slot04/hd_state.log
grep -a 'F=278 step2info' reports/konform/issue53/x/dumps_slot99/hd_state.log
sed -n '41p' reports/konform/issue53/x/dumps_slot04/cam.txt   # 00040 xstart=0
sed -n '93p' reports/konform/issue53/x/dumps_slot99/cam.txt   # 00092 xstart=262
```

Dass `od.width` in Raum 14 wirklich 640 ist, zeigt der einmalige Objekt-Dump
`F=122 INVOBJ: oi=3 obj=114 fl=3 state=0 parent=0 pos=(0,0) sz=(640x472)`
(`gfx.cpp:3400`). In Raum 14 begrenzt also der Kamera-Deckel `640-262=378` den
`sw`; in Raum 9 ist `xstart=0`, deshalb `sw=640`. Die Trace-Zeile selbst druckt
`sx`/`blastX` nicht; die Rechnung `378 = 640-262` bei `od.width=640` ist die
eindeutige Erklaerung.

## 3. Welche Flaeche hat obj114 in Raum 9?

- Es ist derselbe Inventar-FLOBJ: Die `INVBOARD obj114`-Zeile wird nur im Zweig
  `od.fl_object_index != 0` erzeugt (`gfx.cpp:3336`, `gfx.cpp:3418`), also ist
  obj114 in Raum 9 kein Raumobjekt (fl==0), sondern der Inventar-FLOBJ.
- Die Flaeche ist 640x472: `sw=640`, `sh=472` (Trace), und das ist exakt die in
  Raum 14 geloggte Brettgroesse `sz=(640x472)`. Die HD-Objektsurface wird also
  geladen: `grep -ac 'MISS obj=114' .../dumps_slot04/hd_state.log` -> 0.
- Die ~35760 Pixel sind **kein gezeichnetes Brett**: `vis` liegt in Raum 9
  konstant bei 33024..37024 vor und nach dem I-Druck, und die echten 8-Bit-PPMs
  aendern sich nicht (Tabelle unten). Es ist also ein konstanter
  Vorlagen-/Raumrest im 640x472-Rechteck, kein erscheinendes Brett.

Fehlende Trace, die das Log nicht hergibt: In Raum 9 gibt es **keine**
`INVOBJ: ... obj=114 ... sz=...`-Zeile (0 Treffer; der Dump wird nur einmal
beim ersten `inventoryActive` erzeugt, `gfx.cpp:3392-3401`). Die exakten
`od.width`/`od.height` von obj114 in Raum 9 sind deshalb nicht direkt geloggt;
belegt sind sie ueber die Kappung `sw/sh` und die Raum-14-Zeile `sz=(640x472)`.

## 4. Messung: 8 Bit und HD sind in Raum 9 beide zu

Zaehlung (alle 235 Frames):
```
python3 reports/konform/issue53/z/measure_53z.py board \
  reports/konform/issue53/x/dumps_slot04/hd_state.log
```
Ergebnis:
```
room  sw   sh   need   n     vis_min  vis_max  active userPut
   9  640  472  75520   221    33024    37024      0 120
  87  640  472  75520    14    14784    14784      0 1
```
Also 221 Frames `room=9` mit `vis=33024..37024`, `invActive=0` (plus 14
Ladeframes Raum 87); in **keinem** Frame `invActive=1`, `need=75520` wird nie
erreicht. `INVBOARD overlay deferred` kommt in Raum 9 0-mal vor.

Pixelvergleich der echten Dumps (Schwelle/Format wie `issue53/pixels_diff.py`):
```
python3 reports/konform/issue53/z/measure_53z.py diff \
  reports/konform/issue53/x/dumps_slot04/r00040.ppm \
  reports/konform/issue53/x/dumps_slot04/r00042.ppm   # F=121 -> F=127, 8 Bit
python3 reports/konform/issue53/z/measure_53z.py diff \
  reports/konform/issue53/x/dumps_slot04/h00040.ppm \
  reports/konform/issue53/x/dumps_slot04/h00042.ppm   # dieselben Frames, HD
```
| Raum | Ebene | Paar | mean_abs | >40 |
|---|---|---|---|---|
| 9 | 8 Bit | r00040 (F=121) / r00042 (F=127) | 0.07 | 0.07 % |
| 9 | HD | h00040 / h00042 | 0.11 | 0.12 % |
| 14 | 8 Bit | r00092 (F=277) / r00093 (F=280) | 68.70 | 79.52 % |
| 14 | HD | h00092 / h00093 | 72.37 | 79.76 % |

In Raum 9 aendert sich **keine** Ebene, auch nicht 8 Bit. In Raum 14 aendert
sich beide Ebenen stark (I-Taste F=278: `vis 2096 -> 152704`,
`INVBOARD overlay deferred=1`).

## 5. Warum laeuft der 8-Bit-Zweig in Raum 9 nicht? (Skriptkette)

Der I-Druck erreicht ueber den Verb-Skript 32 (`VAR_VERB_SCRIPT = 32`,
`scummvm/fork/engines/scumm/vars.cpp:67`; Input-Trace
`scummvm/fork/engines/scumm/verbs.cpp:676-678`) folgende Skripte:

```
python3 reports/konform/issue53/z/measure_53z.py script \
  reports/konform/issue53/x/dumps_slot04/hd_state.log 126 126
python3 reports/konform/issue53/z/measure_53z.py script \
  reports/konform/issue53/x/dumps_slot99/hd_state.log 278 278
```

| Raum 9, F=126 | Raum 14, F=278 |
|---|---|
| 32, 38, 45 | 32, 38, 45 |
| 45: `WRITE var=312 old=1 new=1` | 45: `WRITE var=312 old=1 new=1` |
| 46 (ohne `var 312`-Write) | 46: `WRITE var=312 old=1 new=3` |
| 52, 27 | 50, 57, 47, 47, 57 |
| `INVBOARD vis=35760 sw=640 need=75520 invActive=0` | `INVBOARD vis=152704 sw=378 need=44604 invActive=1` |

Ueber den gesamten Raum-9-Lauf:
```
grep -ac 'WRITE var=312 old=[0-9]* new=3' \
  reports/konform/issue53/x/dumps_slot04/hd_state.log        # -> 0
grep -aoE 'runScript n=(50|57|47) ' \
  reports/konform/issue53/x/dumps_slot04/hd_state.log | wc -l # -> 0
```
In Raum 14 dagegen setzt Skript 46 `var 312` auf 3 und startet 50/57/47
(F=170, F=278, F=358 jeweils mit anschliessendem `vis=152704` und
`overlay deferred=1`). Die Brettgrafik wird also von der 8-Bit-Skriptkette
(46 -> 50/57/47) in den Puffer gezeichnet; in Raum 9 bleibt diese Kette nach
Skript 46 stehen. Der HD-Pfad zeichnet nichts, weil im 8-Bit-Puffer nichts ist.

## Urteil

**Nicht obj114 und nicht das HD-Gate, sondern der Raum-/Skriptzustand: In Raum 9
wird das Inventarbrett schon in 8 Bit nicht gezeichnet; das HD-Gate verwirft
obj114 danach korrekt.**

Folgerung (a): Der 8-Bit-Pfad ist genauso zu, kein HD-Fehler. Mechanismus:
Der Verb-Skript 32 (`vars.cpp:67`, `verbs.cpp:676-678`) startet in Raum 9 zwar
Skript 46, dieses setzt aber `var 312` nicht auf 3 und startet 50/57/47 nicht
(Log F=126 vs. F=278); deshalb bleibt `visiblePixels` bei ~35760 und
`inventoryActive` bei 0 (`gfx.cpp:3388-3389`), und Brett-Merken/Zeichnen wird in
`gfx.cpp:3423-3436` uebersprungen. Erst wenn die Brettskripte obj114 in den
8-Bit-Puffer malen, steigt `vis` ueber `need` und HD zeichnet (Raum 14:
F=278 `vis=152704 > 44604`).

## Offener Punkt (klar getrennt)

Nicht beantwortet ist, **warum** Skript 46 in Raum 9 den `var 312`-Write nicht
ausfuehrt (Raum-/Spielstandbedingung im Game-Skript, z. B. eine Raum- oder
UI-Verriegelung; `userPut=120` statt `1`). Das Spielskript ist nicht dekodiert;
es fehlt dafuer eine Trace der von Skript 46 gelesenen Bedingung bzw. ein
Skript-Dump. Das ist eine Spiel-/Raumfrage, keine HD-Renderfrage.
