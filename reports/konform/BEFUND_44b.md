# BEFUND 44b – Melder-Spielstand Raum 16: gruener Balken im HD-Bild

**Urteil in einem Satz:** Der gruene Balken steht **nicht** in der 8-Bit-Vorlage
(Tischbereich 0 gruene Pixel), sondern **nur in der HD-Komposition** (560 gruene Pixel
im 2x-Dump); die HD-Textur liefert die Key-Farbe dort mit **Alpha 255**, also zeichnet
ihn allein die HD-Ebene -> **Engine-/Alpha-Problem**, kein 8-Bit-/Pack-Problem.

## 1. Reproduktion mit dem Melder-Spielstand

Spielstand: `saves-issue44/comi.s13`, sha256
`8e58de236d975f84d6cbc51f7c24e897500def792e9b19abb307f9e782ac28f6`
(gzip; entpackt ScummVM-Header `SCVM`, Version 124, Name `restaurant`).

Wichtig fuer die Reproduktion: der savepath muss **explizit** auf den Lane-Ordner
zeigen. Ein erster Lauf nur mit der Config (`[comi] savepath=...`) meldete
`Invalid savegame 'comi.s13'` (im Release-Ordner liegt ein anderer Slot 13, die Config
setzte sich hier nicht durch). Mit `--savepath=/opt/data/worktrees/comi-b/saves-issue44`
kam `JEV HARNESS: LOAD slot=13 -> No error!` (`run_issue44b.log:86`).

```
cd /opt/data/worktrees/comi-b/reports/konform/issue44b/run
DISPLAY=:99 JEV_CMD_FIFO=jev_cmd.fifo \
  HD_CAPTURE_ROOM=16 HD_CAPTURE_INV=1 HD_TRACE_DRAW=1 HD_TRACE_ARM=1 \
  HD_DUMP_SEQ=1 HD_DUMP_DIR=/opt/data/projects/comi-hd/work/dumps/hd_seq \
  HD_EXIT_AFTER=360 \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/worktrees/comi-b/issue44.ini \
  --savepath=/opt/data/worktrees/comi-b/saves-issue44 \
  --path=game --boot-param=16 comi
# FIFO: bei F>=40 "inv close", bei F>=55 "load 13"
```

Der Lauf schrieb 120 HD/8-Bit-Paare (`h00000..h00119`, `r00000..r00119`). Die
Beladung ist am Objekt belegbar: Objekt 441 wird erst ab **F=57** gezeichnet, danach
in jedem Frame (z. B. `F=181 DRAW raumobj obj=441 room=16 state=0 hd=(1696,1344)
8bit=(424,336) sz=288x192 surf=288x192 fl=0`). Ausgewertet wurde **Shot 60 =
Spielbild 181** (`frames.txt: 00060 frame=181`), also klar nach `load 13`.

## 2. Gruene Pixel im selben Frame (Shot 60 / F=181)

Tischbereich = 8-Bit-Objektbereich von 441: `x=424..496, y=336..384` (72x48); im
HD-Dump (1280x960 = 2x Spielbild) entsprechend `x=848..992, y=672..768`. Maske wie im
alten Befund: `g-r>60`, `g-b>60`, `g>110`.

| Bild | gruene Pixel im Tischbereich | gruene Pixel im ganzen Bild |
|---|---:|---:|
| 8-Bit-Referenz `r00060.ppm` | **0** | **0** |
| HD-Komposition `h00060.ppm` (2x) | **560** | **560** |

Ueber alle aufgenommenen Bilder nach dem Laden (Shots 19..119) ist das konstant:
8-Bit `0`, HD `560`. Die gruene HD-Flaeche liegt im Dump bei
`(963,748)-(991,767)`, in Spielkoordinaten `(481.5,374.0)-(495.5,383.5)`. Dominante
HD-Farbe `(109,201,22)`; an derselben Stelle im 8-Bit-Bild steht Tischbraun
(`(227,115,27)` 72 px, `(211,91,35)` 21 px usw.), kein Gruen. Zahlen:
`messung_8bit_hd_scan.csv`.

## 3. Alpha der HD-Pixel an derselben Stelle

Der HD-Dump ist ein PPM ohne Alpha-Kanal; gemessen wurde deshalb die HD-Textur, die
laut Log in diesem Frame gezeichnet wird: Objekt 441, **Zustand 0**,
`0016_gross-chicken-object_0000.png` (288x192). Der gruene Bereich der Textur
`(230,151)-(287,191)` entspricht ueber Position `(1696,1344)` exakt der gruenen Flaeche
im Dump.

| Alpha-Wert | gruene Texturpixel | gesamtes gruenes Texturbild |
|---|---:|---:|
| 0 | **0** | 97 (nur nicht-gruene Pixel) |
| 128 | **0** | 0 |
| 255 | **2264** | 55199 |

Im gruenen Textur-Rechteck liegen 2378 Pixel, davon 2264 gruen und 114 nicht-gruen;
**alle 2378 haben Alpha 255**. Die HD-Textur liefert die Key-Farbe also deckend.
Zahlen: `messung_hd_textur_alpha.csv`. (Zustand 1 hat 1943 gruene Pixel, ebenfalls alle
Alpha 255; der im Log genannte HD-Zustand 0 ist also nicht die Ursache des Gruen-
Durchschlags, nur die Auswahl der Flaeche.)

## 4. Pfad:Zeile im Code

- HD-Zeichnung des Raumobjekts: `scummvm/fork/engines/scumm/gfx.cpp:3536`
  (`DRAW raumobj ... state=%d hd=(...) 8bit=(...)`).
- Alpha-Komposition der HD-Textur: `scummvm/fork/engines/scumm/gfx.cpp:3572`
  (`if (oa == 255) dstRow[mx] = pix;`) und `gfx.cpp:3574` (Teilalpha-Blenden).
  Hier wird **nur das Textur-Alpha** ausgewertet; die 8-Bit-Key-Farbe wird nicht
  konsultiert. Alpha-255-Pixel der Textur werden unveraendert geschrieben.
- 8-Bit-Gegenstueck: `scummvm/fork/engines/scumm/object.cpp:755`
  (`8BITDRAW oi=22 nr=441 state=1` an F=57).

## 5. Grenze der Aussage

- Ein Spielstand, ein Raum (16), ein ausgewerteter Frame (Shot 60 / F=181). Die
  Zaehlung ist ueber alle 101 Bilder nach dem Laden konstant, aber nicht ueber andere
  Spielstaende/Raeume belegt.
- Der HD-Dump ist um Faktor 2 heruntergerechnet (Mittelung), daher 560 statt der
  2264 Texturpixel; die Texturzahl ist separat gemessen.
- Alpha ist an der HD-Textur gemessen, nicht an der PPM-Komposition (die hat keinen
  Alpha-Kanal).
- Kein Code und kein Asset geaendert; kein Produktionspack ueberschrieben. Ein Fix
  waere erst nach einem Vorher/Nachher-Lauf mit demselben Frame zu bauen.

## 6. Ablage

- `reports/konform/issue44b/8BIT_tisch_zoom.png`, `HD_tisch_zoom.png`
  (NEAREST-Zoom gleicher Spielausschnitt), `HD_obj441_state0_gruen_zoom.png`.
- `reports/konform/issue44b/8BIT_frame00060.png`, `HD_frame00060.png` (Vollbilder).
- `reports/konform/issue44b/messung_8bit_hd_scan.csv`,
  `messung_hd_textur_alpha.csv`.
- `reports/konform/issue44b/run_issue44b.log`,
  `hd_state_raum16_load13.log`, `hd_state_obj441_ausschnitt.log`.
- Skripte: `scan_gruen.py`, `analyse_gruen.py`, `export_crops.py`,
  `run_capture.sh`.
