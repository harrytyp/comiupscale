# BEFUND 51 – Nebel ueber dem Sumpf (Raum 13): Asset-Farbkontamination, nicht Alpha-Maske

**Urteil in einem Satz:** Die Alpha-Maske des Nebels ist intakt (256 Stufen, weiche
Kanten, 6,3 % halbtransparente Pixel), aber die RGB-Werte im transparenten und
niedrig-deckenden Bereich sind **reines Weiss** (Mittel 254,2/254,0/254,0; 99,99 %
weiss) waehrend deckende Pixel gruen sind (Mittel 109/148/146). Der HD-Nebel wurde
also ueber Weiss statt ueber seine eigene Farbe gelegt; die Engine mischt danach
korrekt und schreibt diese weiss/gruenen Spruenge ins Bild. Fix: Farbfeld aus den
mittleren/hohen Alpha-Werten neu ableiten, Alpha unveraendert – Kandidatenpack
liegt unter `reports/konform/issue51/kandidatenpack/`.

## 1. Objektzuordnung (wichtig: "Obj 368" ist nicht der Nebel)

- `config/object_map.json` fuehrt Objekt **368** als `plndrmap-voodoo-x-door`,
  Raum 13, **ohne** `state_files`/`layer_files`.
- Der Lauf `reports/konform/issue51/run13/hd_state.log:20` zeigt es als Hotspot:
  `ROOM OBJ: oi=13 obj=368 ... pos=(184,248) sz=(104x56) name=`.
- Der sichtbare Nebel ist ein Actor/Costume: `hd_state.log:68`
  `costume HIT: actor=17 costume=0063 cel=2 pos=(32,532) surf=2528x1384`.
  Weitere Belege :256, :372, :488, :604. Dateien:
  `hd/costumes/LFLF_0013_AKOS_0063_aframe_*.png` (84 Frames).
- Gegenprobe Raum 13, gleiche Transparenzfamilie: `0064` (Ego), `0065`, `0066`.
  Nur `0063` hat weisse Transparenz; die anderen sind schwarz/neutral (siehe §3).
- Raum 29 (`PMNZ303/swamp`, Murray/Schiffswrack) ist ein anderer Raum; dort wurde
  nicht gemessen. Die Issue-Angabe "Room 13, obj 368" vermischt Hotspot und Nebel.

## 2. Sichtpaar und Messflaeche

Grundlage: bestehender Raum-13-Lauf derselben Lane,
`reports/konform/issue51/run13/` (Boot `--boot-param=13`, `HD_CAPTURE_ROOM=13`,
`HD_DUMP_SEQ=1`), Dumps in `reports/konform/issue51/dumps_13/` (h=1280x960,
r=640x480). HD-Komposit gegen HD-Hintergrund `hd/backgrounds/0013_plndrmap.png`:
Differenzflaeche 3,1–3,4 % des Bildes, Schwerpunkt = Nebel (plus Boot/Ego).

Modellpaar (HD-Ausschnitt 640x400 an x=0/y=520, Platzierung `pos=(32,532)` aus
`hd_state.log:68`, Blendformel wie Engine) – `messung_rendered.json`:

| Kennzahl (640x400) | VORHER | NACHHER |
|---|---:|---:|
| harte Nachbarkanten >25 | 1,3226 % | 1,2909 % |
| harte Nachbarkanten >60 | 0,1554 % | 0,1384 % |
| weisse Pixel (min RGB >200) | 0,0031 % | 0,0000 % |
| gruene Pixel | 1,2195 % | 1,1793 % |
| halbtransparente Pixel | 39,8438 % | 39,8438 % |

Das Modell ist **kein pixelgenauer Engine-Lauf** (Cel/Timing weicht ab; Abgleich
gegen `h00000`: mittlere |RGB|-Differenz 28,35, 44,8 % >25 in der Nebelflaeche,
`messung_abgleich.json`). Es belegt die Richtung am echten Asset/Platzierung.

## 3. Asset-Messung (alle 84 Frames, Schluessel-Frame 2)

`python3 reports/konform/issue51/measure51.py` -> `messung_asset.csv/json`.

| Kennzahl | Frame 2 VORHER | Frame 2 NACHHER |
|---|---:|---:|
| Groesse | 2528x1384 | 2528x1384 |
| Alpha 0 / 255 / dazwischen | 91,86 % / 1,84 % / 6,30 % | gleich |
| verschiedene Alpha-Stufen | 256 | 256 |
| harte Alpha-Spruenge 0<->255 | 0,00086 % | 0,00086 % |
| transparente RGB (Mittel) | 254,2 / 254,0 / 254,0 | 0 / 0 / 0 |
| transparente Pixel "weiss" | 99,99 % | 0,00 % |

Alpha-Baender von Frame 2 (`measure51.py`, Abschnitt `ana`/per-bin):
Alpha 1–15: RGB 253/253/252 (99,4 % weiss) – Alpha 255: RGB 109/148/146
(31,1 % gruen). Die Farbe wandert also mit steigendem Alpha von Weiss nach Gruen.

Aggregat ueber alle 84 Frames: transparent-weiss **96,39 % VORHER** -> **0,00 %
NACHHER**; Alpha-Mittel/Alpha-Histogramm und harte Alpha-Spruenge unveraendert
(5,01e-6); sichtbares Gruen steigt erwartungsgemaess von 7,66 % auf 13,67 %, weil
die bisher weissen low-Alpha-Pixel jetzt die Nebelfarbe tragen.

Gegenprobe gleiche Room, unauffaellige Transparenz:
`0064` Frame 16 transparent RGB 23,1/7,8/0,5 (0 % weiss), `0065` Frame 53
0,1/0,1/0,1 (0 % weiss), `0066` 0,1/0,1/0,2 (0 % weiss).

## 4. Engine-Gegenprobe

Der Mischpfad rechnet Standard-Straight-Alpha:
`scummvm/fork/engines/scumm/gfx.cpp:4459-4470`
`dst = (src*alpha + dst*(255-alpha))/255`, Alpha 0 stellt den Hintergrund wieder
her (`gfx.cpp:4477`). Genau diese Formel macht aus weissen low-Alpha-Pixeln einen
weissen Schleier und aus gruenen high-Alpha-Pixeln gruene Kanten. Da die
Vergleichskostueme desselben Raums saubere (schwarze) Transparenz haben und
richtig aussehen, ist der Blend-Pfad nicht die Ursache.

## 5. Fix / Kandidat

- `reports/konform/issue51/measure51.py` erzeugt fuer alle 84 Frames
  `reports/konform/issue51/kandidatenpack/costumes/LFLF_0013_AKOS_0063_aframe_*.png`.
- Aenderung nur an `0063`: RGB wird durch ein weiches, alpha-gewichtetes Farbfeld
  ersetzt (Gewicht 0 unter Alpha 96, bis 1 bei Alpha 255; nur mittlere/hohe
  Deckung traegt Farbe bei). Alpha-Kanal bleibt bitgleich. Das Produktionspack
  `hd/` wurde nicht angefasst.
- Bilder: `VORHER_NACHHER_zoom2x.png` (NEAREST 2x, beschriftet), Einzelbilder
  `VORHER_zoom2x.png`, `NACHHER_zoom2x.png`, `VORHER_hd_crop.png`,
  `NACHHER_hd_crop.png`.

## 6. Grenzen / offen

- Kandidatenpack ist **nicht** in einem Engine-Lauf getestet (kein Fallback-Pfad
  fuer Kandidaten im Lauf verdrahtet); NACHHER ist mit der Engine-Blendformel
  simuliert.
- Nur Raum 13, ein Frame-Paar und Asset-Statistik ueber alle 84 Frames; Raum 29
  (Sumpf/Murray/Schiffswrack) nicht gemessen.
- Objekt-368-Hotspot (`plndrmap-voodoo-x-door`) hat weiterhin kein HD-Bild; das
  ist ein separater Befund, nicht der Nebel.

## 7. Nachrechnen

```
cd /opt/data/worktrees/comi-c
python3 reports/konform/issue51/measure51.py        # erzeugt CSV/JSON + Kandidat + Bilder
# Asset-Histogramm Einzelframe:
python3 - <<'PY'
from PIL import Image; import numpy as np
im=Image.open('hd/costumes/LFLF_0013_AKOS_0063_aframe_2.png')
a=np.asarray(im.getchannel('A')); rgb=np.asarray(im.convert('RGB'))
print('a0', (a==0).mean(), 'a255', (a==255).mean(), 'mid', ((a>0)&(a<255)).mean())
print('transp mean', rgb[a==0].mean(axis=0), 'white', (rgb[a==0].min(axis=1)>200).mean())
PY
```
