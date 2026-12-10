# Befund #65f – GUI-Nachlage am Ende des Komposits (Stufe 3, env-gated)

Lane `/opt/data/worktrees/comi-b`, Branch `fix/lane-b65f`
(Basis `origin/main` `797fa5c9`, Gatter-Fix `6dda1b39` enthalten).
Urteil: **Ziel erreicht (Prompt und Menueflaeche gleichzeitig korrekt),
Code committet.** Neue Env-Variable `HD_GUI_OVER_HD=1`; ohne sie ist der
Pfad unveraendert (Gatter `gfx.cpp:599` nur um den Env-Term erweitert,
Nachlage-Block und Menue-Flag laufen nur mit Env). Kein Push, kein Merge,
`hd/` und `reports/sicht/65/meta.json` (sha256
`9cc06a80f9c76942020eaea902e979348e6cb3ef1788e8e70ba02776e4f5a671`,
vorher/nachher gleich) nicht angefasst.

## Schritt 1 – Panel-Rechtecke (Beleg im Code, nichts geraten)

- Hauptmenue (COMI v8 erbt `ScummEngine_v6::setUpMainMenuControls`,
  `gfx_gui.cpp:3928ff`): Outer-Box x20…300, y `yConstantV6-60`…
  `yConstantV6+60` (`yConstantV6 = topline + h/2` des Main-VirtScreens).
  Das Rechteck steht zur Laufzeit in
  `_internalGUIControls[GUI_CTRL_OUTER_BOX]` (`relativeCenterX/Y`,
  `xPos`, `yPos`; gesetzt in `setUpInternalGUIControl`,
  `gfx_gui.cpp:683ff`) – die Nachlage liest genau dieses Rechteck.
- Quit-Rueckfrage (`queryQuit`, `gfx_gui.cpp:951-969`): Hauptbox
  `boxWidth = ((getGUIStringWidth(msg)+32) & 0xFFF0) + 8`, mindestens
  400, Anker `(320-boxWidth/2, 190)`, `xEff = boxWidth/2+319`,
  `yEff = 190-(-90) = 280`. Die Nachlage rechnet `boxWidth` mit
  derselben Formel und Charset-1-Messung nach (`gfx_gui.cpp:948-953`
  als Vorlage) statt einen Wert zu raten. Ja/Nein-Buttons
  (`gfx_gui.cpp:1002-1039`) liegen in dieser Box (y240-270).

## Schritt 2 – Umbau (nur `HD_GUI_OVER_HD=1`)

- `gfx.cpp` im Gatter (`:599`): Komposit laeuft mit Env auch bei
  offenem Menue/Prompt; ohne Env bytegleich alte Bedingung.
- `gfx.cpp` Schritt 2.6e **nach** 2.5/2.6, 2.6b und 2.6c/2.6d
  (nach dem Inventarbrett-Block, vor `drawCostumeEntries(true)`,
  Schritt 2.7 Schrift und Schritt 2.9 Cursor): Menue-Outer-Rechteck
  und – bei offenem Prompt – Prompt-Rechteck werden aus dem
  VirtScreen wie in Schritt 2 skaliert (Quelle
  `vs->getBasePtr(sdX+sx, sy+sdTop)`, Zielblock
  `sx*hdW/visW…(sx+1)*hdW/visW`) ueber das Komposit geschrieben –
  **ohne** `hdAlphaMask`-Ausnahme (die in Schritt 2.6b, `gfx.cpp:5099`,
  die Kanonenflaeche schuetzt) und ohne Aktor-BBox-Schutz. Index 255
  bleibt als transparenter Sentinel ausgelassen wie in Schritt 2.
- `gfx_gui.cpp` `showMainMenu()`: mit Env steht `_mainMenuIsActive`
  bereits vor dem ersten Menue-Draw (`drawMainMenuControls` →
  `drawDirtyScreenParts`, `:4353`) statt erst danach (`:2525`,
  unveraendert). Sonst kennt der erste (und im Menue-Loop oft einzige)
  Composite-Frame den offenen Menue-Zustand nicht (#65d-Befund).
  Benoetigt `FORBIDDEN_SYMBOL_EXCEPTION_getenv` am Dateikopf.

Bau erfolgreich ueber `build-lane.sh`
(`/opt/data/worktrees/comi-b/scummvm/fork/build-x11`).

## Schritt 3 – Messung

Treiber `reports/konform/issue65f/run_rapid65f.py` (Kopie von
`reports/sicht/65/run_rapid65.py`, nur `ROOT` auf comi-b, `RUN`/`DEST`
nach `issue65f/`, `game`-Fallback auf
`/opt/data/local/comi-hd-repo/game` weil comi-b keinen `game`-Symlink
hat). Aufruf:

```
HD_GUI_OVER_HD=1 /opt/data/local/comi-hd-repo/venv/bin/python \
  reports/konform/issue65f/run_rapid65f.py hd 288
```

Vor dem Lauf `pgrep -a scummvm` leer, `DISPLAY=:99 xdpyinfo` ok.
`markers.txt`: `MENU prompttext=2 panel=560359`,
`HELD prompttext=2 panel=560055`,
`MOVE0 prompttext=20008 panel=323172`, `PROMPT_FOUND move0 y=288`.

Exakte Farbzaehlung (2560x1920, Prompt `(255,210,82)`,
Menueflaeche `(255,238,123)`, Blau `(24,64,213)`), mit
`numpy`/`PIL` nachgerechnet:

| Bild | Prompt | Menueflaeche | Blau | Blau-Bbox |
|---|---|---|---|---|
| **65f `rapid_00.png`/`quit_prompt.png` (Prompt)** | **20008 px** | **323172 px** | 38112 px | x416-763 y812-1203 |
| 65f `menu.png` (Menue ohne Prompt) | 2 px | 560359 px | 77856 px | x416-763 y812-1203 |
| Archiv-HD vor Fix (#65e) | 20008 px | 254713 px | 5540 px | x416-479 y812-958 |
| Archiv 8-Bit vor Fix (#65e) | 20008 px | 502124 px | 30990 px | x416-763 y812-1219 |
| Mit Gatter (#65d, Prompt nicht praesentiert) | 2 px | 364181 px | 11620 px | x416-763 y812-942 |

Erfolgskriterium Prompt >15000 px **und** Menueflaeche >300000 px
ist im Promptbild erfuellt (20008 / 323172).

Zum Blau-Kriterium („Bbox-Hoehe bis ~y958 wie im HD-Archiv“):
**Abweichung belegt, kein Erfolg in dieser Teilform.** Die
Blau-Bbox endet bei y1203 – das ist die 8-Bit-Ausdehnung (y1219),
nicht die HD-Archiv-Ausdehnung (y958). Grund aus der Lage der
Balken (Zeilenbaender y203-211, 217-225, 231-239, 259-267,
273-300 in 8-Bit-Koordinaten, in beiden 65f-Bildern identisch):
Blau sind die Menue-Slider. Im Archiv-HD-Bild deckt die HD-Kanone
das untere Band (Textgeschwindigkeit, y273-300) und die rechten
Slider-Teile ab – genau die Symptomflaeche. Eine GUI-Nachlage, die
das Menue ueber der Kanone wiederherstellt, stellt zwangsläufig
auch dieses Band wieder her; y958 ist der Zustand *mit* Kanone
darueber. Promptbild-Blau 38112 px liegt gegenueber dem 8-Bit-Prompt
(30990 px) um die HD-Szenenfarbe ausserhalb der Rechtecke hoeher,
die Bbox (x416-763) ist identisch zum 8-Bit.

## Schritt 4 – Nebenwirkungen

- Oberes linkes Viertel (640x480-Ausschnitt) im **Promptbild**:
  56 Einzelfarben, Mittelwert (30.1, 15.8, 0.0) – exakt die Werte
  des Archiv-HD-Bildes aus #65e (56 / (30.1, 15.8, 0.0)), gegen
  1566 Farben / (30.1, 17.2, 3.0) im verworfenen
  `HD_COMPOSITE_FIRST`-Lauf. Kein Streifenmuell.
- `menu.png` (Menue ohne Prompt): sauber, Promptfarbe 2 px (wie
  Gate-Zustand), Menueflaeche 560359 px, Blau-Bbox wie oben.
  TL-Ausschnitt dort: 146 Farben, Mittelwert (34.3, 17.3, 0.3) –
  dunkle Szenenfarben ohne Streifenmuster (B-Mittel 0.3 statt 3.0
  im Schaeden-Lauf); die Szene im TL-Viertel ist zwischen
  `menu.png` und dem ~6 s spaeteren Promptbild veraendert
  (274559 px Diff im TL-Viertel), daher kein direkter
  Archiv-Vergleich fuer dieses Bild.

## Verbleib

Code-Commit enthaelt nur diesen Fix (`gfx.cpp`, `gfx_gui.cpp`) plus
diesen Befund und die Messartefakte (`rapid_00.png`, `menu.png`,
`markers.txt` in `issue65f/run_rapid_hd/`). `reports/sicht/65/`- und
`hd/`-Bestaende unveraendert, nichts geloescht, kein Push.
Offen bleibt die Wertung der Blau-Abweichung (y1203 statt ~y958):
Nach Lage der Balken ist y1203 die korrekte 8-Bit-GUI – wer y958
als Erfolgskriterium haelt, muss die Nachlage auf die
Prompt-Box beschraenken und nimmt dann die Kanone ueber dem
Menue (254083 px, #65e) in Kauf.
