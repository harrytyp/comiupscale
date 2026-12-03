# BEFUND 28 – Wasser flackert

**Ergebnis:** Eine konkrete Flacker-Ursache ist belegt und behoben: In Raeumen mit
kamerabewegtem Wasser (Schiffskampf 40/41) rief `redrawBGAreas` bei reiner
Kamerabewegung ohne Streifenzeichnung trotzdem `hdRefreshCleanBackground` auf. Damit wurde
die Vergleichsvorlage in jedem Bild aus dem Virt-Screen neu aufgenommen, in dem noch die
Figuren und Animationen des **vorherigen** Bildes standen. Der Vordergrundtest sah diese
Reste im naechsten Bild als Aenderung und malte sie in 8 Bit ueber das HD-Bild – dieselbe
Alternation, die #28 beschreibt. Der Fix nimmt die Vorlage nur noch auf, wenn in diesem
Durchlauf wirklich Hintergrundstreifen gezeichnet wurden.

Der in #28 vermutete Pfad „animiertes Wasser als Raumobjekt“ liess sich in den statischen
Wasserraeumen 44 und 34 **nicht** bestaetigen (siehe Abschnitt 1). Dort ist das Wasser
entweder ein Akteur-Kostuem mit vollstaendigen HD-Cels (44) oder Palettenzyklus (34); in
beiden faellt der Vordergrundtest nicht darauf herein. Die gemessene und behobene
Flacker-Signatur sitzt in den kamerabewegten Wasserraeumen.

## 1. Raum mit animiertem Wasser: Messung

Alle Laeufe im Lane-Verzeichnis, Binary `scummvm/fork/build-x11/scummvm`, Dumps in
`projects/comi-hd/work/dumps/hd_seq/` (vorher weggeschoben, nichts geloescht). Die
`r*.ppm` sind die 8-Bit-Referenz, die die Engine mit `HD_DUMP_SEQ=1` schreibt.

### Raum 44 (statische Kamera, Wasser links)

Aufruf:

```
cd /opt/data/worktrees/comi-b/run
DISPLAY=:99 JEV_CMD_FIFO=/opt/data/tmp/jev_cmd_comi-b.fifo \
  HD_CAPTURE_ROOM=44 HD_DUMP_SEQ=1 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1 \
  HD_EXIT_AFTER=40 HD_FIXED_DELTA=20 \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=44 comi
```

Der Lauf endet nach 40 Bildern; ausgewertet sind die **ersten 20 aufeinanderfolgenden
8-Bit-Frames** im Wasserfenster `x=0..79, y=240..479` (`measure_water.py`,
`frames_room44_step1.csv`, 20 Datenzeilen frame 0..19):

```
Aenderung je Bildpaar (Summe RGB > 25): 175 .. 296 Punkte
Abweichung gegen Bild 0:                234 .. 1413 Punkte
Muster: jedes Bild ein eigener Stand (20/20)
```

Ein zweiter Lauf mit Standardtakt wurde ebenfalls mit **20 aufeinanderfolgenden
8-Bit-Frames** ausgewertet (`frames_room44.csv`, 20 Datenzeilen, kein 134-Zeilen-Lauf):

```
Aenderung je Bildpaar: 311 .. 708 Punkte
Abweichung gegen Bild 0: 0 .. 1328 Punkte
```

Innerhalb dieser 20 Zeilen wiederholt sich das Muster nach 10 Frames: der md5 des
Wasserfensters ist fuer Frame 0 und 10 gleich, ebenso 1/11 bis 9/19. Eine **10er-Periode
ist damit aus 20 Zeilen belegt**. Die frueher genannte Gleichsetzung mit 30 Kompositionen
laesst sich aus den abgelegten Dateien nicht nachrechnen und wird hier nicht mehr
behauptet. **Kein Flackern** in diesem Raum.

### Raum 34 (statische Kamera, Wasser links)

Aufruf wie oben mit `--boot-param=34`, `HD_EXIT_AFTER=100`. Die abgelegte
`frames_room34.csv` hat **20 aufeinanderfolgende 8-Bit-Frames** (frame 0..19), Fenster
`x=0..64, y=143..479`:

```
Aenderung je Bildpaar: 347 .. 785 Punkte
Muster nach 10 Frames in den 20 Zeilen (md5 0=10 ... 9=19)
```

Auch hier ist die 10er-Periode nur aus den 20 Zeilen ableitbar; eine
30-Kompositionen-Periode ist aus dieser Datei nicht belegt. Die Aenderung ist
Palettenzyklus; die Indizes bleiben gleich, deshalb meldet der Vordergrundtest dort
nichts. Kein Flackern.

## 2. Ursache im Code (gemessen, nicht vermutet)

`ScummEngine::scummLoop_handleDrawing` ruft `redrawBGAreas()` schon dann auf, wenn sich nur
die Kamera bewegt (`camera._cur != camera._last`). In `redrawBGAreas` wird aber nur bei
`_fullRedraw`, `_bgNeedsRedraw` oder einer Kamera-Differenz in Streifenbreite wirklich ein
Streifen neu gezeichnet. Am Ende stand bisher **unbedingt**:

```
drawRoomObjects(val);
_bgNeedsRedraw = false;
hdRefreshCleanBackground();   // nahm den Virt-Screen auf, auch ohne Streifenzeichnung
```

Zu diesem Zeitpunkt sind die Akteure des vorherigen Bildes noch nicht geloescht
(`scummLoop_handleActors` laeuft erst nach `scummLoop_handleDrawing`). Die Vorlage bekam
deren Pixel mit. Die Diagnose `HD_TRACE_ANIM=1` schreibt je Aufnahme `REFRESH ... changed=N`.

Vor dem Fix, gleiche 60 Bilder, `HD_FIXED_DELTA=20` (`vorher_room41_anim.log`,
`vorher_room40_anim.log`, ausgewertet mit `measure_refresh.py`):

| Raum | BGAREAS | STRIP | REFRESH | davon ohne STRIP | changed ohne STRIP (Summe / max) |
|---|---:|---:|---:|---:|---:|
| 41 | 60 | 9 | 60 | **51** | **3.499.197 / 85.594** |
| 40 | 60 | 8 | 60 | **52** | **1.941.854 / 51.947** |

Jeder dieser Aufrufe schrieb also im Schnitt zehntausende Punkte neu in die Vorlage, ohne
dass der Hintergrund neu gezeichnet worden war. Das ist die Kontamination, die im naechsten
Bild als Vordergrund wieder auftaucht.

## 3. Fix

`redrawBGAreas` merkt sich mit `bgRedrawn`, ob in diesem Durchlauf mindestens ein
Hintergrundstreifen gezeichnet wurde (alle fuenf `redrawBGStrip`-Aufrufe setzen die Flagge).
Nur dann wird die Vorlage erneuert:

```
if (bgRedrawn || refreshAlways)
    hdRefreshCleanBackground();
```

`HD_REFRESH_ALWAYS=1` stellt fuer den A/B-Vergleich das alte Verhalten wieder her; ohne die
Variable gilt der Fix. Die Vorlage wird ohne Streifenzeichnung weiterhin ueber
`hdShiftCleanBackground(x/y)` mit der Kamera mitgefuehrt.

Nach dem Fix, gleiche 60 Bilder:

| Raum | BGAREAS | STRIP | REFRESH | davon `reason=bg` ohne STRIP | changed ohne STRIP |
|---|---:|---:|---:|---:|---:|
| 41 | 60 | 2 | 3 | **0** | **0** |
| 40 | 60 | 9 | 9 | **0** | **0** |

Die Aufnahmen liegen nach einer echten Streifenzeichnung (Initialbild bzw. Kamera-/Dirty-
Neuzeichnung); in Raum 41 kommt eine Selbstheilung (`reason=heal`) nach einem Szenenwechsel
hinzu. Keine `reason=bg`-Aufnahme mehr aus einem ungezeichneten Bild. Weitere Diagnose:
`HD_TRACE_FG=x,y,w,h` zaehlt je Bild Vordergrund- und Vorlagenabweichungen in einem
8-Bit-Fenster.

### 3a. Wasser-Vordergrundpunkte je Frame (A/B, Raum 40)

Fuer eine Zahl, die der Melder nachrechnen kann, wurde die Kamera in beiden Laeufen
deterministisch gefahren (`HD_SCROLL_TEST=1 HD_CAM_FREEZE=1 HD_PAN_MS=20
HD_FIXED_DELTA=20`, `HD_TRACE_FG=0,280,640,200`, 90 Frames, `HD_DUMP_SEQ=1`,
`HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1`). Die Kamera steht in beiden Laeufen an jedem
Frame-Index auf derselben Stelle (`cam.txt`, 0 Abweichungen bei 90 Frames). Gemessen wird
die Zahl der als 8-Bit-Vordergrund gemalten Punkte im Wasserfenster `x=0..639, y=280..479`.

| Lauf | BGAREAS | STRIP | REFRESH | davon ohne STRIP | changed ohne STRIP (Summe / max) |
|---|---:|---:|---:|---:|---:|
| Fix | 90 | 18 | 18 | **0** | **0 / 0** |
| `HD_REFRESH_ALWAYS=1` | 90 | 18 | 90 | **72** | **3.926.517 / 111.058** |

Fuenf aufeinanderfolgende Frames 45..49 (identischer Kamerastand in beiden Laeufen,
`ab_room40_fg.csv`):

| Frame | Kamera (sdX, sdTop) | Fix fg | `HD_REFRESH_ALWAYS=1` fg |
|---:|---|---:|---:|
| 45 | (0, 40) | 1.388 | 5.231 |
| 46 | (0, 44) | 1.417 | 4.941 |
| 47 | (0, 48) | 1.441 | 4.701 |
| 48 | (0, 52) | 1.466 | 4.391 |
| 49 | (0, 56) | 1.462 | 4.129 |

Mittel: Fix **1.435** Punkte, alter Pfad **4.679** Punkte, also rund **69 Prozent weniger**
Wasser-Vordergrund im selben Kamerastand. Die Folge steht als Streifenbild in
`reports/sicht/28/folge_40.png` (links Fix, rechts alter Pfad, Zeile = Frame).

Kontrolle mit stehender Kamera: `HD_SCROLL_TEST=1 HD_CAM_FREEZE=1` (Kamera fest auf
sdX=sdTop=0) liefert mit Fix **und** mit `HD_REFRESH_ALWAYS=1` jeweils
`bgareas=1 strip=1 refresh=1`; es gibt dort also keinen A/B-Unterschied. Das ist kein
Widerspruch: der Fehlerpfad wird nur bei Kamerabewegung ohne Streifenzeichnung betreten
(bei 4 Pixeln je Bild ist `diff/8 = 0`). Deshalb ist die belastbare Folge eine
deterministische Kamerafahrt und kein eingefrorenes Einzelbild.

A/B nachrechnen:

```
# vorher (alter Pfad)
HD_TRACE_ANIM=1 HD_REFRESH_ALWAYS=1 HD_EXIT_AFTER=60 HD_FIXED_DELTA=20 \
  HD_CAPTURE_ROOM=41 ... --boot-param=41 comi
# nachher (Fix)
HD_TRACE_ANIM=1 HD_EXIT_AFTER=60 HD_FIXED_DELTA=20 HD_CAPTURE_ROOM=41 ... --boot-param=41 comi
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue28/measure_refresh.py hd_anim.log

# Wasser-Vordergrund A/B (Raum 40), je Lauf einmal mit und ohne HD_REFRESH_ALWAYS=1:
DISPLAY=:99 JEV_CMD_FIFO=$FIFO HD_CAPTURE_ROOM=40 HD_DUMP_SEQ=1 \
  HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1 HD_EXIT_AFTER=90 HD_FIXED_DELTA=20 \
  HD_TRACE_ANIM=1 HD_TRACE_FG=0,280,640,200 HD_SCROLL_TEST=1 HD_CAM_FREEZE=1 \
  HD_PAN_MS=20 [HD_REFRESH_ALWAYS=1] ... --boot-param=40 comi
# danach die Dumps aus hd_seq/ fortschieben und die beiden Laeufe vergleichen:
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue28/measure_refresh.py hd_anim.log
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue28/measure_fg_ab.py \
  reports/konform/issue28/pan_room40_fix reports/konform/issue28/pan_room40_always 45 49
```

Rauchprobe nach dem Fix: Raeume 25, 40, 41, 43, 44, 67 mit `HD_EXIT_AFTER=50`, alle
`rc=0`, `HD mode enabled`, kein Crash (`smoke_room*.log`).

## 4. Sichtpruefung

Raum 40 ist die Schiffskampf-Szene mit bewegtem Wasser. Zwei getrennte Laeufe treffen den
Moment nicht: `sicht.sh` mit eingefrorener Kamera (`HD_SCROLL_TEST=1 HD_CAM_FREEZE=1
HD_SCROLL_HOLD=100000`, 12 s) ergab `korrelation=0.385` (`ausrichtung.txt: unsicher`),
weil der 8-Bit- und der HD-Lauf unterschiedlich schnell spielen und das Schiff daher
woanders steht. Das getrennte Paar ist verworfen; die Messung liegt in
`reports/konform/issue28/sicht_getrennt_messung.txt`.

Stattdessen stammt das Sichtpaar aus **einem** Lauf: `HD_DUMP_SEQ=1` schreibt je Frame
das HD-Komposit (`h*.ppm`) und die 8-Bit-Referenz (`r*.ppm`) desselben Moments. Frame 10
eines Laufs mit stehender Kamera (`HD_SCROLL_TEST=1 HD_CAM_FREEZE=1 HD_SCROLL_HOLD=100000
HD_SCROLL_STEP=8`, sdX=sdTop=0) ergibt:

```
reports/sicht/28/messung.txt
8bit=(640, 480) hd=(1280, 960)
korrelation=0.858
abweichung_pixel=34900
```

`ausrichtung.txt` steht damit auf `sicher` (> 0,8). Dateien: `reports/sicht/28/8bit.png`,
`hd.png`, `diff.png`, `folge_40.png`, `meta.json`, `index.html`; die Rohpaare liegen in
`reports/konform/issue28/sicht_paar_room40/`. Fuer das Flackern ist das Einzelpaar nicht
der Beleg, sondern die Folge in Abschnitt 3a.

## 5. Grenzen

- Der vom Melder gesehene Raum und Moment steht nicht im Issue. Die statischen Wasserraeume
  44 und 34 flackern mit dem jetzigen Stand nicht; dort ist die Ursachenhypothese
  „Raumobjekt“ widerlegt.
- Der Fix entfernt die gemessene, per Bild stattfindende Neuaufnahme der Vorlage in
  kamerabewegten Wasserraeumen. Eine zusaetzliche per-Raum-Wasser-Maske wurde bewusst nicht
  eingebaut, weil sie nur den jeweils gemessenen Raum abdecken wuerde und der Fix bereits an
  der gemeinsamen Ursache sitzt.
- Falls nach diesem Fix in einem bestimmten Raum weiteres Flackern sichtbar bleibt, braucht
  es diesen Raum und die Kameraposition; dann ist die naechste Messung dieselbe
  `HD_TRACE_ANIM`/`HD_TRACE_FG`-Spur.

## Dateien

```
reports/konform/issue28/measure_water.py             Frame-Vergleich Wasserfenster
reports/konform/issue28/measure_refresh.py           REFRESH/STRIP-Auswertung
reports/konform/issue28/frames_room44_step1.csv      20 Frames Raum 44 (175..296 Punkte)
reports/konform/issue28/frames_room44.csv            20 Frames Raum 44 (311..708, 10er-Muster)
reports/konform/issue28/frames_room34.csv            20 Frames Raum 34 (347..785, 10er-Muster)
reports/konform/issue28/water_aenderung_raum44*.png  Aenderungsbilder
reports/konform/issue28/vorher_room40_anim.log       HD_TRACE_ANIM vor dem Fix
reports/konform/issue28/nachher_room40_anim.log      HD_TRACE_ANIM nach dem Fix
reports/konform/issue28/vorher_room41_anim.log       dito Raum 41
reports/konform/issue28/nachher_room41_anim.log       dito Raum 41 (finaler Build)
reports/konform/issue28/refresh_room*.txt            Zusammenfassungen
reports/konform/issue28/pan_room40_fix/              A/B Kamerafahrt, Fix (anim/cam/fg_region)
reports/konform/issue28/pan_room40_always/           A/B Kamerafahrt, HD_REFRESH_ALWAYS
reports/konform/issue28/frozen_room40_fix/           Kontrolle stehende Kamera, Fix
reports/konform/issue28/frozen_room40_always/        Kontrolle stehende Kamera, alter Pfad
reports/konform/issue28/ab_room40_fg.csv             Frames 45..49 Fix/Alter Pfad
reports/konform/issue28/fg_room40_pan.csv            alle 90 Frames mit Wasser-fg
reports/konform/issue28/folge_room40/                5 Frames beider Laeufe (HD als PNG, r*.ppm)
reports/konform/issue28/sicht_paar_room40/           r*.ppm und h*.png desselben Frames
reports/konform/issue28/sicht_getrennt_messung.txt   getrennte Laeufe: Korrelation 0.385
reports/sicht/28/                                    8bit.png, hd.png, diff.png, folge_40.png,
                                                     meta.json, index.html
```
