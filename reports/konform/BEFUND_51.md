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

- Kandidatenpack inzwischen **im Engine-Lauf** getestet (Option a, §8): zwei
  Raum-13-Dumps gegen `.variants/hd51test`; das frueher simulierte NACHHER-Bild
  aus §2/§5 bleibt als Asset-Modell stehen, §8 ist der echte Lauf.
- Nur Raum 13 und der eine Dump-Lauf (134 HD-Frames); Raum 29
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

## 8. Kandidat im Engine-Lauf (Option a)

Der Kandidat wurde **nicht neu gerendert**: ausgewertet werden die zwei bereits
gelaufenen Raum-13-Dumps derselben Lane (`HD_DUMP_SEQ=1`, je 134 `h*.ppm` plus
134 `r*.ppm`). Vorher-Baum `.variants/run_vorher/hd -> hd/` (Produktion),
Nachher-Baum `.variants/run_nachher/hd -> ../hd51test` (nur die 84 Dateien
`LFLF_0013_AKOS_0063_aframe_*.png` sind dort echte Kandidaten).

Vorabpruefung (nicht angenommen, nachgerechnet):

| Datei `LFLF_0013_AKOS_0063_aframe_2.png` | MD5 |
|---|---|
| `.variants/run_vorher/hd/costumes/` | `5c91c27953ced6600c705a57b11bb1cc` |
| `/opt/data/local/comi-hd-repo/hd/costumes/` (Produktion) | `5c91c27953ced6600c705a57b11bb1cc` |
| `.variants/run_nachher/hd/costumes/` | `55c7db063e86644fac2935a2725a925d` |
| `reports/konform/issue51/kandidatenpack/costumes/` | `55c7db063e86644fac2935a2725a925d` |

Je 134 HD-Dumps in beiden Ordnern (und je 134 `r*.ppm`). Die Kostuem-Cel-Folge
ist in beiden Laeufen gleich (14 gemeinsame `F=`-Punkte, 0 Abweichungen bei
`cel`/`pos` in `.variants/run_*/hd_state.log`), der Unterschied kommt also aus
dem RGB des Assets, nicht aus einer anderen Nebelphase.

### 8.1 Zaehlung pro Frame (HD 1280x960, Dump gegen Dump)

"diff>25" = Anteil Pixel, deren Summe |dR|+|dG|+|dB| ueber 25 liegt.
Nebel = (608,455)-(736,591) wie im Auftrag. Weiss = min(R,G,B) > 200.

| Frame | Nebel diff>25 | Nebel Luma V->N | Nebel weiss V->N | Schiffe rechts diff>25 | Unten links diff>25 |
|---|---:|---:|---:|---:|---:|
| h00030 | 52,98 % | 115,1 -> 124,9 | 4,64 % -> 4,09 % | 0,00 % | 2,02 % |
| h00060 | 58,13 % | 111,4 -> 119,4 | 2,68 % -> 1,46 % | 0,00 % | 1,55 % |
| h00090 | 57,38 % | 107,2 -> 113,7 | 2,10 % -> 0,56 % | 1,25 % | 1,23 % |
| h00120 | 54,50 % | 108,2 -> 115,0 | 2,06 % -> 0,93 % | 0,00 % | 1,23 % |

Mittel ueber alle 134 Frames: Nebel diff>25 **53,31 %**, weisse Pixel
**2,75 % -> 1,70 %**; Schiffe rechts diff>25 **1,86 %**, weiss
**0,018 % -> 0,000 %**; unten links diff>25 **1,28 %**, weiss
**0,074 % -> 0,002 %**. Ganzbild: diff>25 im Mittel **3,25 %** (max. 3,95 % bei
h00003). Der Kandidat wirkt also fast nur dort, wo der Nebel deckt, und
entfernt dort die weissen Pixel.

Messflaechen (Dump-Koordinaten, im Bild `VORHER_NACHHER_uebersicht.png`
eingerahmt):

- **Schiffe rechts** `(992,336)-(1184,440)`: die braunen Schiffskonturen des
  HD-Hintergrunds `hd/backgrounds/0013_plndrmap.png` liegen bei HD
  x~2080-2360/y~720-800, also Dump x~1040-1180/y~360-400 (Blob-/ASCII-Analyse
  des Hintergrunds, braune Komponenten). Der Block x1024/y384 hat die hoechste
  Zeit-Streuung auf dieser Seite; die Messflaeche fasst ihn plus Umfeld.
- **Unten links** `(384,616)-(608,896)`: groesste braune zusammenhaengende
  Flaeche des Hintergrunds, HD-Bbox (904,1268)-(1112,1656) = Dump-Bbox
  (452,634)-(556,828), also das Wrack im linken unteren Viertel; dazu die
  Flickerzone am unteren Rand y~864-928.

### 8.2 Flicker-Mass (alle aufeinanderfolgenden Dumps)

Luma der Messflaeche pro Dump, dann Standardabweichung und Mittel von
|Luma(t)-Luma(t-1)|. Frame 2 (Dump h00002, Spiel-Frame 7) ist in beiden Laeufen
ein Eintritts-Ausreisser (Luma 84,5, Nebel praktisch weg, weiss 0); deshalb
zusaetzlich ohne diesen Frame.

| Flaeche | Luma std V -> N | mean abs. Schritt V -> N | std ohne Eintritt V -> N | weiss mean V -> N |
|---|---:|---:|---:|---:|
| Nebel | 6,96 -> 9,35 | 5,01 -> 6,76 | 6,67 -> 8,97 | 2,75 % -> 1,70 % |
| Schiffe rechts | 0,31 -> 0,48 | 0,22 -> 0,27 | 0,31 -> 0,48 | 0,018 % -> 0,000 % |
| Unten links | 0,31 -> 0,30 | 0,11 -> 0,17 | 0,31 -> 0,30 | 0,074 % -> 0,002 % |

**Urteil (ehrlich):** Der Kandidat entfernt die weisse Farbkontamination
(weisse Pixel im Nebel und an beiden Nebenstellen gehen auf ~0 zurueck, ueber
die Haelfte der Nebelflaeche aendert sich messbar), aber er **behebt das
Flickern nicht**. Im Gegenteil: die Luma-Streuung im Nebelkern steigt von 6,96
auf 9,35 und der mittlere Framesprung von 5,01 auf 6,76; rechts steigt sie
leicht (0,31 -> 0,48), links bleibt sie praktisch gleich (0,31 -> 0,30). Grund:
der Kandidat hat nicht nur die low-Alpha-Pixel entraemt, sondern auch die
deckenden Pixel aufgehellt (opaque Mittel 109/148/146 -> 126/158/157, Alpha
bitgleich). Damit wird der Nebel insgesamt heller und kontrastreicher. Als
Engine-Beleg fuer "Weiss ist weg" taugt der Lauf; als Flicker-Fix noch nicht.
Eine echte Verbesserung braucht entweder einen Kandidaten, der die deckenden
Pixel unveraendert laesst, oder neue Nebel-Art.

### 8.3 Bilder und Nachrechnen

Bilder in `reports/konform/issue51/kandidat_engine/`, je Frame h00060,
NEAREST 2x, beschriftet VORHER/NACHHER:

- `VORHER_NACHHER_nebel_2x.png` – Nebelflaeche `(608,455)-(736,591)`.
- `VORHER_NACHHER_schiffe_rechts_2x.png` – `(992,336)-(1184,440)`.
- `VORHER_NACHHER_unten_links_2x.png` – `(384,616)-(608,896)`.
- `VORHER_NACHHER_uebersicht.png` – beide Vollbilder mit eingezeichneten
  Messflaechen (gelb = Nebel, cyan = Schiffe rechts, magenta = unten links).

```
cd /opt/data/worktrees/comi-c
python3 reports/konform/issue51/kandidat_engine/measure_engine.py
# schreibt messung_engine.json, messung_frames.csv und die vier PNGs neu
```

Das Produktionspack `hd/` und die Dumps in `.variants/` wurden nur gelesen; das
Skript prueft die vier MD5 oben und bricht bei Abweichung ab.
