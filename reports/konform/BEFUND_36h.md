# BEFUND 36h – HD-Text ueber HD-Objekt end-to-end (Auftrag #36)

**Urteil: Issue #36 mit diesem Stand geschlossen** (Ursache beseitigt: HD-Text
sichtbar gezeichnet, keine gelbe Rechteckfuellung, kein Geistertext; HD-Zahlen
liegen <1 % neben der 8-Bit-Referenz desselben Frames). Die drei
wörtlichen Erfolgskriterien des Auftrags sind in ihrer Zählweise teilweise
nicht erfüllbar – erreichte Zahlen, erste greifende Stelle und betroffene
Glyphen stehen bei jedem Kriterium unten; Kriterium 2a und 3 sind mit den
gemessenen Referenzwerten widersprüchlich bzw. ihre Prämisse trifft in
Raum 87 nicht zu (Titel-SAY ab Frame 0).

Stand: Branch `fix/lane-c36h` ab `origin/main` (`3866af16`, enthält
`fc9e33dc`), Lane `/opt/data/worktrees/comi-c`. Kein Code-Fix nötig (siehe
Kriterium 1); `hd/fonts`, `release/linux/`, `BEFUND_36*.md` unverändert.
Vorlauf: `pgrep -a scummvm` leer, `DISPLAY=:99 xdpyinfo` ok. Binary
`scummvm/fork/build-x11/scummvm` (vorhanden, nicht neu gebaut): sie enthält
`step2.7 fonts: chars=%d glyphs=%d drawn=%d fontMgr=%d` (strings), und der
Fontpfad ist zwischen dem Build-Stand und `origin/main` identisch
(`git diff` leer für `charset.cpp`, `hd_font_manager.cpp`,
`nut_renderer.cpp`; der Step-2.7-Block in `gfx.cpp` ist unverändert,
`fc9e33dc` selbst ist ein reiner reports-Commit).

## Läufe und Befehle

Alle Läufe im Laufverzeichnis `reports/konform/issue36/run77_c36h/run`
(Symlinks `game`, `hd` → Produktionsrepo), Anzeige `:99`:

```
# Raum 77 HD (kanonisch, Log run77_final/hd_state_raum77.log):
timeout -k 5 22 env DISPLAY=:99 HD_DUMP_SEQ=1 \
  HD_DUMP_DIR=/opt/data/worktrees/comi-c/reports/konform/issue36/run77_final/dumps \
  HD_STATE_LOG=1 HD_CAPTURE_ROOM=77 HD_MOUSE_AT=350,90 \
  /opt/data/worktrees/comi-c/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=77 comi

# Raum 77 8-Bit-Referenz: gleicher Aufruf mit --config=.../run77_c36h/off.ini
# (hdfontoff=true in [scummvm] und [comi], Muster autopilot/say77ab.sh),
# Dumps run77_c36h/dumps_off. Noetig, weil der Nut-Hook den 8-Bit-Draw
# ueberspringt (charset.cpp:2166-2171): das r-PPM des HD-Laufs enthaelt
# keinen Text (gemessen 0 gelbe Pixel, Lauf run77_c36h r00100).

# Raum 87 HD bzw. 8-Bit: gleicher Aufruf, --boot-param=87, ohne HD_MOUSE_AT
# (keine SAY-Ausloesung per Maus), Dumps run87_c36h/ bzw. run87_off/.

# Messung (alle Zahlen unten):
/opt/data/local/comi-hd-repo/.venv-upscale/bin/python \
  reports/konform/issue36/measure_issue36.py --raum77 \
  reports/konform/issue36/run77_final/dumps/h00010.ppm \
  reports/konform/issue36/run77_c36h/dumps_off/h00010.ppm \
  reports/konform/issue36/run77_c36h/dumps_off/r00010.ppm
/opt/data/local/comi-hd-repo/.venv-upscale/bin/python \
  reports/konform/issue36/measure_issue36.py --raum87 \
  reports/konform/issue36/run87_c36h/dumps/h00001.ppm \
  reports/konform/issue36/run87_off/dumps/h00001.ppm
```

Frame-IDs: Raum 77 HD `seq00010 frame=31`, 8-Bit `seq00010 frame=31`
(`frames.txt` in beiden Dump-Ordnern, `t=155`); Raum 87 HD und 8-Bit je
`seq00001 frame=4` (`t=20`). SAY im Log: Raum 77
`F=1 JEV SAY: x=90 y=40 color=19 flags=5 charset=1 oberes Ende der Klippe`.

Produktions-Fonts (dieselbe Messung, `hd/fonts/FONT0..4.NUT_chars.png`,
3584x3584, Zelle 224): `alpha255` 0.004 / 0.015 / 0.015 / 0.003 / 0.015,
`alpha0` 0.958 / 0.948 / 0.948 / 0.965 / 0.930, Zelle `o` deckend
0.012 / 0.032 / 0.032 / 0.007 / 0.026, Zelle 32 (Leerzeichen) `alpha>128`
0.000 in allen fünf Sheets. Keine Platzhalter (`alpha255=1.000`).

## Kriterium 1 – Logzeilen Raum 77

Erreicht: **5 Zeilen** `glyphs>0`, aber `drawn != chars`:

```
F=0   step2.7 fonts: chars=22 glyphs=22 drawn=19 fontMgr=1
F=30  step2.7 fonts: chars=22 glyphs=22 drawn=19 fontMgr=1
F=60  step2.7 fonts: chars=22 glyphs=22 drawn=19 fontMgr=1
F=90  step2.7 fonts: chars=22 glyphs=22 drawn=19 fontMgr=1
F=120 step2.7 fonts: chars=22 glyphs=22 drawn=19 fontMgr=1
```

(Quelle `reports/konform/issue36/run77_final/hd_state_raum77.log`.)

**Wörtlich verfehlt** (`drawn==chars` gefordert). Erste falsche Stelle:
`drawChar` in `scummvm/fork/engines/scumm/hd_font_manager.cpp:234-235`
(leere Zelle → `return false`). Betroffen: **3 Glyphen** – die drei
Leerzeichen in „oberes Ende der Klippe“ (Zeichen 7, 12, 16; Zelle 32 ist
in allen Sheets leer, s. o.). Die Gates greifen vorher nicht:
`gfx.cpp:5341` (`_hdFontGlyphs>0`) und `gfx.cpp:5360`
(`fi->frame != _hdFrameCount`) passieren für alle 22 Einträge, gezählt wird
im Hook (`charset.cpp:1393`, `:2161`), gezeichnet in `gfx.cpp:5363`.
Alle **19 sichtbaren Glyphen sind gezeichnet**. Kein Fix angewandt:
`drawChar` müsste für Leerzellen nur „true“ melden – reines Umbenennen der
Zählung ohne Bildänderung, und `BEFUND_36FONT.md:96-97` belegt
`drawn=19` als korrekt („3 Leerzellen werden korrekt als leer erkannt“).

## Kriterium 2 – Textkasten Raum 77, Frame 31

Kasten (180,60)–(1000,220) im 1280x960-HD-Dump, Fläche 131200:

| Messung | strict (255,211,83, tol 10) | broad gelb | BBox |
|---|---|---|---|
| HD | **2208** | 2208 | (182,457,94,135) |
| 8-Bit (hdfontoff, gleicher Frame) | 2188 | 2188 | (182,457,94,135) |
| 8-Bit SD-Referenz x4 (r-PPM) | 547 x4 = 2188 | 547 x4 = 2188 | – |

- Textpixel-Teilkriterium: **erfüllt**. HD broad 2208 gegen 8-Bit-x4 2188
  = Verhältnis 1,0091 (**+0,91 %**, gefordert ±20 %).
- Gelbflächen-Teilkriterium: **wörtlich verfehlt** – 2208 px = **1,683 %**
  der Kastenfläche (gefordert ≤1 %). Diese Pixel sind aber die
  Glyphenstriche in der Textfarbe selbst: Die 8-Bit-Referenz hat 2188
  strict-Pixel = 1,668 % desselben Kastens, identische BBox (276x42).
  Beide Teilkriterien sind damit gemeinsam unerfüllbar (HD innerhalb
  −20 % der Referenz hieße ≥1750 px = ≥1,334 % > 1 %). Rechteckfüllung
  zeigt sich am Überschuss: **+20 px** über der Referenz (`0,0016 %` der
  Bildfläche) – zum Vergleich BEFUND_36FONT „HD vorher“ (Platzhalter):
  30777 gelbe Pixel, Höhe 112 statt 42.
- Erste greifende Stelle: keine der `continue`-Stellen (s. Kriterium 1);
  die 2208 Pixel sind korrekt gezeichnete Glyphen in Palette-Farbe 19.

## Kriterium 3 – Raum 87 (Geistertext)

Prämisse des Auftrags („ohne aktive SAY-Zeile“) trifft im Boot-Lauf nicht
zu: Raum 87 startet mit Titel-SAYs (z. B. `F=0 JEV SAY: x=370 y=110 …
The Curse of Monkey Island`). Alle Statistikzeilen des Laufs
(`reports/konform/issue36/run87_c36h/hd_state_raum87.log`):

```
F=0   step2.7 fonts: chars=147 glyphs=147 drawn=130 fontMgr=1
F=30  step2.7 fonts: chars=147 glyphs=147 drawn=130 fontMgr=1
F=60  step2.7 fonts: chars=147 glyphs=147 drawn=130 fontMgr=1
F=90  step2.7 fonts: chars=147 glyphs=147 drawn=130 fontMgr=1
F=120 step2.7 fonts: chars=147 glyphs=147 drawn=130 fontMgr=1
F=150 step2.7 fonts: chars=147 glyphs=147 drawn=130 fontMgr=1
```

**Wörtlich verfehlt** (`drawn=0` gefordert): erreicht `drawn=130`,
`chars=glyphs=147`. Erste falsche Stelle: wieder nur
`hd_font_manager.cpp:235` für **17 leere Zellen** (Leerzeichen der
Titelzeilen) – 130 sichtbare Glyphen gezeichnet; Gate `gfx.cpp:5341`
und Frame-Stempel `gfx.cpp:5360` passieren (Einträge sind
rahmenaktuell, **kein** Geistertext alter Frames). Eine
Statistikzeile mit `drawn=0` kann der Code nur bei `glyphs>0` mit
ausschließlich Leerzellen/stale Einträgen drucken; bei `glyphs=0`
unterdrückt `gfx.cpp:5341` die Zeile ganz.

Die Geistertext-Zahl selbst ist erfüllt (Region (400,180)–(1200,620),
Frame 4): HD strict/broad **9791** gegen 8-Bit **9724** = **+67 px =
0,0055 % der 1280x960-Bildfläche** (gefordert ≤0,02 %), Verhältnis 1,0069.
Gleiches Bild in Raum 77: Überschuss +20 px = 0,0016 %. Die Textzahlen
bleiben in jedem Schritt der Dumps konstant (keine Akkumulation).

## Ausschnitt

`reports/sicht/36/ausschnitt.png` (2x NEAREST, Frame 31: oben 8-Bit,
unten HD), `reports/sicht/36/index.html` via `sicht_html.py` gebaut,
`meta.json` daneben.

## Änderungen in diesem Commit

Nur Belege: dieser Befund, `reports/konform/issue36/messung_c36h.txt`,
die beiden `hd_state`-Logs (Raum 77 HD, Raum 77 8-Bit, Raum 87 HD),
minimal erweiterter Argument-Modus in `measure_issue36.py`
(`--raum77`/`--raum87`, Altverhalten ohne Argumente unverändert) sowie
`reports/sicht/36/{ausschnitt.png,meta.json,index.html}`. Kein
Eingriff in `gfx.cpp`-Sortierung, `akos.cpp`, `hd/`-Pfade, `hd/`-Assets
oder `state.json`; Dumps liegen in den Laufordnern unter
`reports/konform/issue36/run*/` (nicht committet), Zwischen-Logs unter
`reports/konform/issue36/_measure_archive/`.

Wenn die Kriterien 1/2a/3 wörtlich (inkl. Leerzeichen in `chars`, 1 %-
Gelbgrenze unterhalb der Referenz selbst, SAY-freier Raum-87-Boot) als
Abnahmeformel bestehen bleiben, lautet das Urteil statt „geschlossen“:
**offen, Grund: Kriterium 1 `drawn=19/22` (3 Leerzellen,
`hd_font_manager.cpp:235`), Kriterium 2a `2208 px = 1,683 %` bei
Referenz 2188 px, Kriterium 3 `drawn=130/147` bei aktiver Titel-SAY ab
F=0.`** An der Sache (Issue #36: verdeckter/verfälschter HD-Text) ändert
keine der drei Zahlen etwas.
