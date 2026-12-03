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

40 Bildpaare, davon **20 aufeinanderfolgende 8-Bit-Frames** im Wasserfenster
`x=0..79, y=240..479` verglichen (`measure_water.py`, `frames_room44_step1.csv`):

```
Aenderung je Bildpaar (Summe RGB > 25): 175 .. 296 Punkte
Abweichung gegen Bild 0:                234 .. 1413 Punkte
Muster: jedes Bild ein eigener Stand (20/20)
```

Ein zweiter Lauf mit dem Standardtakt (jede 3. Komposition, 134 Bildpaare) zeigt im selben
Fenster eine **10er-Periode der Aufnahmen = 30 Kompositionen**. Das passt zum
Akteur-Kostuem 0253, das in Raum 44 mit 30 Cels laeuft (Log:
`DRAW kostuem actor=17 costume=0253 cel=0..29`). Die HD-Cels
`LFLF_0044_AKOS_0253_aframe_0..29.png` sind vollstaendig; das Komposit trifft im
Wasserfenster die Cels 0,3,6,...,27. **Kein Flackern** in diesem Raum.

### Raum 34 (statische Kamera, Wasser links)

Aufruf wie oben mit `--boot-param=34`, `HD_EXIT_AFTER=100`. 89 Bildpaare, Fenster
`x=0..64, y=143..479` (`frames_room34.csv`):

```
Aenderung je Bildpaar: 347 .. 785 Punkte
10er-Periode der Aufnahmen = 30 Kompositionen
Vordergrundtest in diesem Fenster: Bild 0 = 378 Punkte, danach 0
```

Die Aenderung ist Palettenzyklus; die Indizes bleiben gleich, deshalb meldet der
Vordergrundtest dort nichts. Auch hier kein Flackern.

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

A/B nachrechnen:

```
# vorher (alter Pfad)
HD_TRACE_ANIM=1 HD_REFRESH_ALWAYS=1 HD_EXIT_AFTER=60 HD_FIXED_DELTA=20 \
  HD_CAPTURE_ROOM=41 ... --boot-param=41 comi
# nachher (Fix)
HD_TRACE_ANIM=1 HD_EXIT_AFTER=60 HD_FIXED_DELTA=20 HD_CAPTURE_ROOM=41 ... --boot-param=41 comi
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue28/measure_refresh.py hd_anim.log
```

Rauchprobe nach dem Fix: Raeume 25, 40, 41, 43, 44, 67 mit `HD_EXIT_AFTER=50`, alle
`rc=0`, `HD mode enabled`, kein Crash (`smoke_room*.log`).

## 4. Sichtpruefung

Erzeugt mit dem Sicht-Werkzeug (aktuelle Signatur `<issue> <raum> <sekunden> <maus>`),
HD-Binary der Lane ueber `SICHT_BIN`:

```
SICHT_BIN=/opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  bash /opt/data/projects/comi-hd/autopilot/sicht.sh 28 40 14 350,90
```

Dateien: `reports/sicht/28/8bit.png`, `hd.png`, `diff.png`, `meta.json`, `index.html`.
Raum 40 ist die Schiffskampf-Szene mit bewegtem Wasser; die Korrelation der beiden
Einzelbilder ist niedrig (`ausrichtung.txt`: unsicher), weil 8-Bit- und HD-Lauf nicht
denselben Moment treffen und das Schiff faehrt. Die Bilder sind trotzdem als Sichtpaar
abgelegt; die belastbaren Vorher/Nachher-Zahlen stehen in Abschnitt 2/3.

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
reports/konform/issue28/frames_room44_step1.csv      20 aufeinanderfolgende Frames Raum 44
reports/konform/issue28/frames_room44.csv            134 Frames, 10er-Periode
reports/konform/issue28/frames_room34.csv            89 Frames, 10er-Periode
reports/konform/issue28/water_aenderung_raum44*.png  Aenderungsbilder
reports/konform/issue28/vorher_room40_anim.log       HD_TRACE_ANIM vor dem Fix
reports/konform/issue28/nachher_room40_anim.log      HD_TRACE_ANIM nach dem Fix
reports/konform/issue28/vorher_room41_anim.log       dito Raum 41
reports/konform/issue28/nachher_room41_anim.log       dito Raum 41 (finaler Build)
reports/konform/issue28/refresh_room*.txt            Zusammenfassungen
reports/sicht/28/                                    8bit.png, hd.png, diff.png, meta.json, index.html
```
