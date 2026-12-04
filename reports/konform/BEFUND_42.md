# BEFUND_42 – Issue #42: Graphical glitches in the game menu

Stand: 2026-12-04, Lane `comi-b`, Branch `fix/lane-b42`.
Kein Fix angewandt (Ursache nicht belegt, siehe Abschnitt 6).

## 1. Fragestellung und Methode

Die beiden Screenshots `reports/konform/issue42/shot1.png` (2553x1905) und
`shot2.png` (2532x1866) wurden gegen die drei Kandidaten gestellt:

- (a) ScummVM-GUI (F5, von ScummVM gezeichnet)
- (b) Spiel-Hauptmenue (Raum 87, Titelbild/Schwierigkeitswahl)
- (c) Inventar-Ring

Kein ganzer-Frame-Abgleich als Hauptkriterium, sondern Text-/Zeilenstruktur.
Vorgehen (dateibasiert, Graustufen, jeweils auf 640x480 normiert, weil beide
Screenshots ~4x-vergroesserte 640x480-Frames sind: 2553/640 = 3.99,
1905/480 = 3.97):

- Normalisierte Kreuzkorrelation (NCC, Mittelwert/Std. entfernt) gegen die
  Kandidatenbilder.
- Zeilenprofil der Kantenenergie |d/dx|+|d/dy|; Schwelle `mean+std`; zusammen-
  haengende Zeilengruppen mit Hoehe >= 2 = Textzeilen; daraus Anzahl, Lage und
  x-Ausdehnung.
- 8-Bit vs. HD desselben Frames: Pixel-Differenz, Schwelle >40 bzw. >60,
  zusammenhaengende Regionen (8er-Nachbarschaft, >=50 px).

Vergleichsbilder:
- Raum 92: frischer Lauf, `r00000` (8-Bit-Referenz) und `h00000` (HD-Komposit)
  aus `run42/`.
- Raum 87: HD-Asset `run/game/hd/backgrounds/bg_0087.png` (identisch zu
  `0087_easyhard.png`, md5 `2f57f204...`).
- Raum-92-Asset: `run/game/hd/backgrounds/0092_saveload.png`.
- Inventar: `reports/konform/issue42/dumps_inv/h00000.ppm` (Vorlauf).
- Menu-Dump 03.12.: `reports/konform/issue42/dumps_menu/h00000.ppm` (Vorlauf).

## 2. Identifikation der Oberflaeche

### 2.1 NCC-Tabelle (Graustufen, 640x480)

| Kandidat / Bild | Mittelwert | NCC vs. shot1 | NCC vs. shot2 |
|---|---:|---:|---:|
| shot1 | 142.8 | 1.0000 | 0.2590 |
| shot2 | 124.5 | 0.2590 | 1.0000 |
| **Raum 92, 8-Bit `r00000`** | 139.1 | **0.8457** | 0.2282 |
| **Raum 92, HD `h00000`** | 138.0 | 0.7978 | 0.1894 |
| **Raum-92-Asset `0092_saveload`** | 148.8 | **0.7757** | 0.3115 |
| Raum 87 `bg_0087` (Hauptmenue) | 74.2 | 0.2648 | -0.0211 |
| Inventar-Dump `dumps_inv/h00000` | 118.6 | -0.0932 | -0.0692 |
| Menu-Dump 03.12. `dumps_menu/h00000` | 118.2 | -0.0964 | -0.0745 |

Damit ist **shot1 das spieleigene Save/Load-Menue in Raum 92**
(Hintergrund-Asset `0092_saveload.png`), nicht ScummVM-GUI, nicht Raum 87 und
nicht der Inventar-Ring.

### 2.2 Text-/Zeilenstruktur

Textzeilen = Kanten-Zeilengruppen (Hoehe >= 2), x-Ausdehnung der Kanten.

| Bild | Anzahl Textzeilen | Zeilenlagen (y0..y1) | x-Ausdehnung |
|---|---:|---|---|
| shot1 | 5 | 32-34, 115-117, 167-171, 333-335, 471-478 | 0-638 |
| shot2 | 4 | 31-33, 91-104, 235-237, 447-456 | 0-638 |
| r00000 (Raum 92, 8-Bit) | 9 | 89-92, 94-96, 100-108, 110-116, 145-147, 167-172, 201-208, 226-228, 362-369 | 2-636 |
| h00000 (Raum 92, HD) | 6 | 89-92, 94-96, 100-113, 167-169, 201-209, 362-369 | 1-638 |
| Raum 87 `bg_0087` | 4 | 99-122, 137-146, 187-210, 273-282 | **119-624** |
| Inventar-Dump | 7 | 113-134, 146-155, 157-159, 166-171, 182-189, 309-320, 323-332 | 5-637 |

shot1/shot2 liegen bei den Zeilenlagen und der vollen x-Ausdehnung (0-638) auf
dem Raum-92-Muster. Das Raum-87-Titelbild hat einen klar eingerueckten
Menueblok (x 119-624) und passt nicht. Inventar-Dump und Menu-Dump 03.12.
passen weder in NCC noch in der Zeilenstruktur.

### 2.3 shot2 – offen

shot2 ist ebenfalls am besten auf Raum 92 (NCC 0.3115 gegen das
`0092_saveload`-Asset, alle anderen Assets <= 0.17). Der Wert ist aber deutlich
schwaecher als bei shot1 (0.7757). shot2 zeigt gegenueber dem statischen
Boot-Zustand zusaetzlich einen dunklen Listen-/Dialogblock rechts der Mitte
und einen Textblock bei y 91-104. Das ist ein anderer Raum-92-Zustand
(Seite/Popup), der aus dem reinen Boot-Zustand nicht reproduziert wurde.
**Offen:** shot2 exakt = welche Raum-92-Seite/welcher Dialog. Keine Vermutung.

ScummVM-GUI wurde nicht positiv getroffen: das erwartete zentrierte
GUI-Fenster fehlt; alle gemessenen Kandidaten liegen naeher an Raum 92. Ein
eigener F5-Screenshot der ScummVM-GUI konnte in diesem Lauf nicht erzeugt
werden (siehe 3.2), daher ist die GUI nur ueber die Bildstruktur, nicht ueber
einen eigenen GUI-Dump ausgeschlossen.

## 3. Deterministische Aufnahme

### 3.1 Raum 92 (die erkannte Oberflaeche)

Frischer Lauf (rc=0), Befehl wie im Auftrag:

```
FIFO=/opt/data/tmp/jev_cmd_comi-b.fifo   (mkfifo)
cd /opt/data/worktrees/comi-b/run
DISPLAY=:99 JEV_CMD_FIFO=$FIFO HD_CAPTURE_ROOM=92 HD_DUMP_SEQ=1 HD_EXIT_AFTER=200 \
  scummvm/fork/build-x11/scummvm --config=.../scummvm_video.ini --path=game \
  --boot-param=92 comi
```

Ergebnis: 67 Frame-Paare (h/r) in `HD_DUMP_SEQ`. `cam.txt` durchgehend
`fg=3.0 clean=1 heal=4 mask=0`, also HD-Schicht aktiv (nur ~3 % 8-Bit-
Vordergrund). `frames.txt` bis `frame=199`. Die Aufnahme ist statisch
(alle r-Frames untereinander identisch), d. h. reproduzierbar.

Kopiert nach `reports/konform/issue42/run42/`: `r00000.ppm` (8-Bit),
`h00000.ppm` (HD), `cam.txt`, `frames.txt`, `diff_r00000_h00000.png` sowie
Ausschnittsbilder `region_8bit_r00000.png`, `region_hd_h00000.png`,
`region_shot1.png`, `region_shot2.png`, `region_8bit_diff_hd.png`.

### 3.2 Live-X11-Aufnahme (nur versucht, verworfen)

`DISPLAY=:99 ffmpeg -f x11grab -video_size 2560x1920` lieferte ein
vollstaendig schwarzes Bild (Mittelwert 0, NCC gegen alle Frames ~0.0). Die
tatsaechliche Spieleausgabe ist offenbar nicht als Root-Fenster abgreifbar
bzw. der Grab traf das falsche Fenster. Die Aufnahme wurde daher verworfen;
belegt ist die Oberflaeche ueber die `HD_DUMP_SEQ`-Dumps. Fuer die
ScummVM-GUI waere `xwd`/`import` der richtige Weg, stand hier aber nicht zur
Verfuegung (nur ffmpeg vorhanden).

## 4. 8-Bit vs. HD desselben Frames (Vorher-Beleg)

Frame `r00000` vs. `h00000` (beide 640x480, Raum 92):

- NCC 0.9155
- mittlere absolute Differenz 5.99 Graustufen
- 5955 Pixel (1.94 %) mit Differenz > 40
- Regionen (>=50 px):
  - **>60: 2 Regionen**, dominante Region **x=70 y=31 w=80 h=57, 4439 px**;
    zweite Region x=248 y=468 w=55 h=11 (224 px).
  - **>40: 7 Regionen**, dieselbe dominante Region 4449 px, dazu Randlinien
    (x=639, y=149..399; horizontale Linien y=114/170/226, x=50..187).

Inhalt der dominanten Region (x 70..150, y 31..88):

| Bild | Mittel | Std | Kanten | dunkel (<40) | hell (>180) |
|---|---:|---:|---:|---:|---:|
| r92 8-Bit | 151.8 | 38.0 | 9.58 | 3.1 % | 9.1 % |
| h92 HD | **62.9** | **106.6** | 12.20 | **74.3 %** | 23.4 % |
| shot1 | 154.5 | 36.3 | 4.46 | 3.2 % | 17.1 % |
| shot2 | 155.5 | 34.9 | 4.72 | 2.5 % | 16.5 % |
| Raum-92-Asset | 153.6 | 37.2 | 4.65 | 2.2 % | 16.8 % |

Also: im HD-Komposit ist an dieser Stelle ein **grosser schwarzer Block**
(74 % dunkel) mit fremden hellen Elementen an der Oberkante, waehrend 8-Bit,
Asset und beide Screenshots dort die helle Menueflaeche zeigen
(3 % dunkel). Das ist der messbare "fehlende Eintraege / fremde Elemente"-
Befund fuer Raum 92; er ist als Region und Pixelzahl belegt.

Die Screenshots zeigen diesen schwarzen Block **nicht** (shot1/shot2 dort
154/156 Mittel, 3 % dunkel). Sie sind damit entweder aus einem anderen
Build/Zustand oder einer anderen Raum-92-Seite. Der Befund oben ist der
Vorher-Zustand des aktuellen Lane-Builds, nicht als identisch mit den
Screenshots behauptet.

## 5. Kandidaten-Entscheidung (mit Zahlen)

- **shot1 = Raum-92-Save/Load-Menue** (NCC 0.8457 gegen 8-Bit-Frame,
  0.7757 gegen HD-Asset; Textzeilen und x-Ausdehnung passen). **Belegt.**
- **shot2 = Raum-92-Menue, anderer Zustand/Seite** (bester Asset-NCC 0.3115,
  alle anderen <=0.17; zusaetzlicher Listen-/Dialogblock). **Offen.**
- **Raum 87 Hauptmenue: ausgeschlossen** (NCC 0.2648 / -0.0211; Menueblok
  x 119-624 statt 0-638; Mittelwert 74.2 statt 124-143).
- **Inventar-Ring: ausgeschlossen** (NCC -0.093 / -0.069; Zeilenlagen
  unpassend).
- **ScummVM-GUI: nicht positiv belegt**, aber strukturell naeher an Raum 92;
  kein eigener GUI-Dump in diesem Lauf.

## 6. Ursache / Fix

Kein Fix. Der dominante HD-Defekt ist lokalisiert (x=70 y=31 w=80 h=57,
4439 px >60), aber die Ursache (fehlende HD-Heilung, falsch gezeichnetes
HD-Objekt oder Maske in dieser Region) ist nicht belegt. Ausserdem ist shot2
noch nicht reproduziert. Ein Fix ohne diesen Nachweis waere geraten.

**Ergebnis:** Oberflaeche shot1 = Raum-92-Save/Load-Menue, Aufnahme
reproduzierbar (Lauf oben, 67 Frame-Paare), 8-Bit/HD-Vorher-Beleg mit
Region/Pixelzahlen vorhanden; shot2 und die genaue Ursache bleiben offen.
