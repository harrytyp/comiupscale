# BEFUND 63 – Raum 30, Mort nach Pin-Aufnahme

**Status:** Teilbefund. Der Pin ist in Raum 30 erreichbar und sichtbar, die exakte
Nach-Pin-Szene wurde im Budget aber nicht ausgeloest. Gemessen ist Mort in Raum 72
(Schluesselraum/Krypta) aus einem eigenen Lauf. Keine Code-Aenderung.

Lane: `/opt/data/worktrees/comi-b`, Branch `fix/lane-b63`, Basis `origin/main` (`f05ed8e2`).

## 1. Reproduktion

- Build: `scummvm/fork/build-x11/scummvm` (Stand 2026-12-08 21:36, Wrapper-Lauf ohne Neuuebersetzung).
- Save-Slot `39` aus `release/linux/saves/comi.s39` ist **nicht ladbar**:
  `gzip -dc comi.s39 | head -c4` = `SG09`, der Lane-Build meldet beim Laden
  `WARNING: Invalid savegame 'comi.s39'!`. `HD_LOAD_SLOT=39` laedt daher nicht.
- Reproduktion von Raum 30 ueber `--boot-param=30`:
  ```
  cd /opt/data/worktrees/comi-b/run
  DISPLAY=:99 HD_STATE_LOG=1 HD_TRACE_ACTORS=1 HD_TRACE_DRAW=1 HD_TRACE_LIMBS=1 \
    HD_CAPTURE_ROOM=30 HD_DUMP_SEQ=1 HD_DUMP_REF=1 HD_CAPTURE_STEP=1 \
    HD_DUMP_DIR=/opt/data/worktrees/comi-b/reports/konform/issue63/run63/dumps \
    HD_EXIT_AFTER=1000000 \
    /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
    --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
    --path=game --boot-param=30 comi
  ```
  Zustand im Log `run63/hd_state.log`: `ROOM CHANGE: entering room 30`,
  `obj=707 name=voodoo-pin-object pos=(392,328) sz=(16x40) where=1`, `JEV INV: count=0`.
  Der Pin liegt also im Raum, das Inventar ist leer.
- Pin-Aufnahme versucht mit `click 400 350` (Ergebnis nur `JEV SAY: ... Nadel`),
  `useobj 707 5/6/7/8/14` (jeweils `where=1` unveraendert) und
  `press 400 350` + `hold`/`release` auf vier Coin-Richtungen (je 50 px Abstand).
  Keine Aufnahme, `where` blieb 1. Skripte: `issue63/run63.sh`,
  `issue63/run63_trypick.sh`, `issue63/run63_pick7.sh`.
- **Naechstbester Lauf:** `--boot-param=72` zeigt Mort in Raum 72 direkt:
  `costume HIT: actor=4 costume=0363 cel=24 pos=(408,1012) surf=580x500`
  (`issue63/run72/hd_state.log`). Aus diesem Lauf stammt das Frame-Paar.

## 2. Messung und Dump-Paar

Frame-Paar (Raum 72, F=30, Mort-Kostuem 0363, Cel 24):

```
reports/konform/issue63/h00030.ppm   HD-Komposit 1280x960
reports/konform/issue63/r00030.ppm   8-Bit-Referenz 640x480
```

Referenzen ohne Figuren, im selben Lauf per `HD_DUMP_BG=1 HD_DUMP_CLEAN=1` erzeugt
und nach `issue63/refs/` kopiert:
`hd_bg_loaded_0072.ppm` (HD) und `hd_clean_full_0072.ppm` (8 Bit).

Messbefehl und Zahlen:

```
python3 reports/konform/issue63/measure_63.py
HD(1280x960): suchbox=290x250@204,506 flaeche=15016 bbox=2,0,288x250
8bit(640x480): suchbox=145x125@102,253 flaeche=8074 bbox=1,0,144x125
Flaeche HD=15016 px, 8bit=8074 px, Verhaeltnis=1.860 (ideal bei 2x linear: 4.0)
Breite HD/8bit=2.000, Hoehe HD/8bit=2.000
HD-Bbox in 8-Bit-Koordinaten: 1.0,0.0 144.0x125.0
```

Lesehilfe: Das HD-PPM ist 2x so breit wie die 8-Bit-Referenz, also ist bei gleicher
Silhouette ein Flaechenverhaeltnis von 4,0 zu erwarten. Die Bounding-Box entspricht mit
288x250 gegen 144x125 exakt dem 2x-Faktor, in vollen HD-Koordinaten 576x500 gegen
144x125 (4x). Die gezaehlte HD-Flaeche ist mit 1,86x aber deutlich kleiner als die erwarteten
4x; das ist eine messbare Abweichung (teiltransparente HD-Raender und die harte
8-Bit-Palette tragen dazu bei, siehe Grenzen).

## 3. HD-Kostuem Mort

- Raum 72, sichtbarer Mort: **AKOS 0363**. Im Pack:
  `ls hd/costumes | grep -c AKOS_0363` = **104** PNGs, u. a.
  `LFLF_0072_AKOS_0363_aframe_24.png` (das in F=30 gezeichnete Cel).
- Die Nach-Pin-Szene im vorhandenen Trace `reports/konform/issue47i/hd_state_zip/hd_state.log`
  zeigt dagegen **AKOS 0365**, Cel 0, in Raum 72:
  `grep -an 'costume=0365' reports/konform/issue47i/hd_state_zip/hd_state.log`
  → `F=1920 costume HIT: actor=4 costume=0365 cel=0 pos=(1008,972) surf=576x624`.
- Fuer AKOS 0365 liegen **12** PNGs im Pack, alle 576x624
  (`ls hd/costumes | grep AKOS_0365`; Groesse per Python/PIL geprueft).
  Eine HD-Textur fehlt also in beiden Faellen **nicht**.

## 4. Urteil

- Der Pin ist in Raum 30 vorhanden und anklickbar; die exakte Aufnahme danach
  (Uebergang Raum 30 -> 72 mit Mort als AKOS 0365) wurde mit den automatischen
  FIFO-Kommandos im Budget **nicht ausgeloest**. Save 39 ist ungueltig (SG09), daher
  kein Save-Normalweg.
- Belegt ist: Mort besitzt HD-Texturen (AKOS 0363 im Raum 72, AKOS 0365 in der
  Nach-Pin-Szene). Die gemessene HD-Flaeche in Raum 72 ist mit 1,86x unter dem
  erwarteten 4x-Faktor, die Bounding-Box passt dagegen exakt. Ohne das Frame-Paar der
  echten Nach-Pin-Szene ist das kein belastbarer Beweis fuer den Issue-Fehler.
- **Keine Code-Aenderung.** Naechster konkreter Schritt: einen ladbaren Spielstand
  kurz vor der Pin-Aufnahme in Raum 30 erzeugen (SCVM-Slot, nicht SG09) oder den
  Pin per korrektem Verb-Coin-Kommando aufnehmen und dann `HD_CAPTURE_ROOM=72` mit
  Frame-Paar wiederholen.

## Grenzen

- Nur ein Frame-Paar aus Raum 72 (Kostuem 0363), nicht aus der eigentlichen
  Nach-Pin-Szene (Kostuem 0365). Der Trace-Beleg fuer 0365 stammt aus einem
  vorhandenen Fremdlauf, nicht aus diesem Messlauf.
- Die Flaecenzahl haengt von der Schwelle `Summe|dRGB|>60` und der weichen
  HD-Alpha-Kante ab; die Bounding-Box ist davon unabhaengiger und stimmt.
- `hd_bg_loaded`/`hd_clean_full` wurden in einem separaten kurzen Raum-72-Lauf
  erzeugt; sie liegen als Kopie unter `issue63/refs/`.

# 63d – Pin-Aufnahme und Nach-Pin-Szene (Lane C)

Lane: `/opt/data/worktrees/comi-c`, Branch `fix/lane-c63d`, Basis `origin/main`.
Ziel: den Pin in Raum 30 tatsaechlich aufnehmen, die Folgeszene mit Mort ausloesen
und ein Frame-Paar (HD-Komposit + 8-Bit-Referenz) desselben Frames sichern. Kein Codefix.

Vorgehen und Reproduktion (Branch `fix/lane-c63d`, Basis `origin/main` `8ad03c3b`):

- Raum 30 per `--boot-param=30`, FIFO wie im Briefing. `run63d/run_entry.sh` fragt
  `entry 707 v` fuer v=1..160 ab. Liefert einen Objekt-Einstieg fuer die Verben
  **5 -> 369, 6 -> 179, 7 -> 335, 8 -> 278, 47 -> 587, 49 -> 352, 91 -> 137**
  (alle anderen 0, `where=1`).
- `run63d/run_act.sh` schickt der Reihe nach `act 5 707` bis `act 8 707`. **`act 7 707`
  nimmt den Pin auf**: Logzeile `F=243 JEV INV: count=1 objs=707`; der naechste
  `JEV OBJSTATE: obj=707` (F=344) meldet `where=0 untouch=1`. Damit ist Verb 7 das
  Aufnehmen; die frueheren `useobj`-Versuche scheiterten nur, weil sie das Laufen
  zum Objekt ueberspringen.
- Die Folgeszene startet direkt danach: `F=243 ROOM CHANGE: entering room 72`,
  `F=243 ACTORS i=4 ... costume=0365 room=72 ... visible=1`,
  `F=243 DRAW kostuem actor=4 costume=0365 cel=5 hd=(1008,972) 8bit=(252,243) blit=576x624 sort=380`.
  Mort bleibt bis `F=282` sichtbar (Cels u. a. 5,3,11,0,1,6,7,2,4), bei
  `F=283 ROOM CHANGE: entering room 30` endet die Szene. Kein Save/load noetig.

## Frame-Paar (Szene, nicht Raum-72-Ersatz)

`HD_DUMP_SEQ` schreibt hoechstens 200 Bilder, jedes dritte Composit. Die Szene
F=243..282 liegt daher in den Aufnahmen `h00081`..`h00093` (`frames.txt`:
`00081 frame=244`, `00085 frame=256`, `00093 frame=280`). Gewaehlt wurde
**F=256, Mort-Cel 0** (dieselbe Cel wie die Pack-Analyse):

```
reports/konform/issue63/run63d/scene/h_scene_f256.ppm   HD-Komposit 1280x960
reports/konform/issue63/run63d/scene/r_scene_f256.ppm   8-Bit-Referenz 640x480
```

Messbefehl (eigenes Skript, liest nur die beiden PPMs):

```
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue63/run63d/measure_scene.py
HD  (1280x960): box=288x312@504,486 weiss=7105 px (7.91% der Box) groesste=7104 bbox=(54,138) 114x99
8bit(640x480): box=144x156@252,243 weiss=0 px (0.00% der Box) groesste=0 bbox=(0,0) 0x0
```

Reiner Weiss-Begriff: alle drei Kanaele >= 250, gezaehlt in der Mort-Box
(`hd=(1008,972)/2`, `blit=576x624` -> 288x312 im h-PPM; 8 Bit entsprechend 144x156).
Im HD-Bild sitzt ein zusammenhaengender **weisser Block 114x99 px** im Oberkoerper,
in der 8-Bit-Referenz desselben Frames ist **kein** reiner Weiss-Pixel vorhanden.
Bild: `reports/konform/issue63/BILD_63d_mort_weissblock.png` (HD links, 8 Bit x2 rechts,
roter Rahmen = Weissblock).

## Ursache: Weissblock steckt in der HD-Textur

Pack-Analyse der 12 PNGs zu AKOS 0365 (nur lesend,
`/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue63/analyze_63c.py`):

```
AKOS_0365: 12 Frames, jeder Frame weiss ~28800 px,
           groesste zusammenhaengende Flaeche ~28740 px, bbox=(108,274) 228x201, fill=0.627
AKOS_0363: 104 Frames, weiss=0
```

Der Weissblock ist in **allen 12** AKOS-0365-Frames identisch gebacken
(228x201 in der 576x624-Textur, /2 = 114x100.5). Das deckt sich exakt mit der
114x99-Bbox im gerenderten HD-Bild. AKOS 0363 (Mort in Raum 72) hat keinen
reinen Weiss-Pixel. Der Zeichenweg ist damit als Ursache ausgeschlossen: der
Fehler kommt aus dem HD-Kostuem-Pack, nicht aus Maske/Alpha/Reihenfolge.

## Urteil 63d

Ursache belegt: Mort erscheint in der Nach-Pin-Szene (Raum 72, AKOS 0365) mit einem
flachen reinweissen Rechteck im Oberkoerper. Das Rechteck ist in der HD-Textur
AKOS_0365 aller 12 Frames enthalten; die 8-Bit-Referenz desselben Frames zeigt es
nicht. Kein Code geaendert.

## Grenzen 63d

- Gemessen ist ein Frame-Paar (F=256, Cel 0); die uebrigen Szenen-Cels wurden nur
  ueber das Log (Cels 0..11) und die Textur (alle 12 Frames mit Weissblock) belegt.
- Der Weissbegriff ist hart (alle Kanaele >= 250); weiche Grau-/Alpha-Kanten zaehlen
  nicht mit. Die Bbox-Vergleichbarkeit Textur/Render ist davon unabhaengig.
- Die Szene wurde mit `act 7 707` per Harness ausgeloest, nicht ueber einen Save;
  ein Save war fuer die Messung nicht noetig.
