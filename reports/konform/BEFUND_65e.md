# Befund #65e – HD-Komposit vor GUI/8-Bit statt Sperre (Reihenfolge-Hypothese verworfen)

Lane `/opt/data/worktrees/comi-c`, Branch `fix/lane-c65e`
(Basis `origin/main` `7789b09f`, Gatter aus `6dda1b39` enthalten).
Urteil: **Hypothese in dieser Form verworfen.** Der Prompt wird mit
entferntem Gatter wieder sichtbar (20008 px), aber die HD-Kanone liegt
wieder exakt wie vor dem Fix ueber der Menueflaeche (Menueflaeche
254083 px < 300000 px, blaue Balken 5540 px identisch zum Archiv-HD).
Die Code-Aenderung wurde daher per `git checkout` zurueckgenommen und
das Binary sauber neu gebaut (s.u.); es gibt keinen Code-Commit in
dieser Lane. Kein Push, kein Merge, `hd/` nicht angefasst.

## Schritt 1 – Reihenfolge in `drawDirtyScreenParts` (Beleg, Zeilennummern auf main)

Datei `scummvm/fork/engines/scumm/gfx.cpp`, Funktion
`ScummEngine::drawDirtyScreenParts()` ab `:566`:

- `:581` `updateDirtyScreen(kVerbVirtScreen)` – 8-Bit-Anteil Verb
- `:584` `updateDirtyScreen(kTextVirtScreen)` – 8-Bit-Anteil Text
- `:587-593` Spielbereich: bei Kamerabewegung
  `drawStripToScreen(vs, 0, vs->w, 0, vs->h)` (`:589`), sonst
  `updateDirtyScreen(kMainVirtScreen)` (`:592`)
- `:599` HD-Gatter (Fix `6dda1b39`):
  `if (_hdScale > 1 && _hdBackgroundSurface.getPixels() && !_mainMenuIsActive && !_comiQuitMenuIsOpen)`
- `:617` `renderHDComposite()`, danach Cursor-Neuzeichnen `:620-623`

8-Bit-Praesentationspfad: `updateDirtyScreen` (`:693`) ruft
`drawStripToScreen` (`:754`), die bei `:933` mit
`_system->copyRectToScreen(src, pitch, x, y, width, height)` in den
System-/Praesentationspuffer schreibt.

HD-Kompositpfad: `renderHDComposite()` (`:2053`) baut `_hdComposite`
– Schritt 1 HD-Hintergrund (`:2425`ff), Schritt 2 8-Bit-Vordergrund aus
dem Main-VirtScreen gegen die saubere Vorlage (`:2649`ff; die GUI steht
bereits als VirtScreen-Inhalt darin, Menue/Prompt zeichnen dorthin,
z.B. `drawBox` `gfx.cpp:6677`, Prompt `gfx_gui.cpp:987-1042`) – und
kopiert den ganzen Buffer bei `:5561` ueber den 8-Bit-Anteil.
Ohne Komposit bleibt dieser skalierte Pfad aus: Das System ist per
`initSize(bg.w, bg.h)` auf HD-Aufloesung gestellt
(`scummvm/fork/engines/scumm/scumm.cpp:1061`), die 8-Bit-Streifen
werden aber unskaliert (640x480-Koordinaten) in den 2560x1920-Puffer
kopiert (`:933`). Das ist der in `BEFUND_65d.md` gemessene
eingefrorene Frame (Prompt logisch betreten, nicht praesentiert).

Entscheidend fuer die Kanone ist die Reihenfolge **innerhalb** des
Komposits, nicht erst in `drawDirtyScreenParts`: Schritt 2 (GUI/8-Bit,
`:2649`) laeuft **vor** Schritt 2.5 HD-Objekte (`:2936`ff) und
Schritt 2.6 HD-Kostueme (`:3993`ff). Die spaetere 8-Bit-UI-Nachlage
Schritt 2.6b (`:4998`ff) ueberspringt alle per `hdAlphaMask`
markierten HD-Pixel (`:5099`ff) – die Kanonenflaeche wird also nie
von der GUI neu uebermalt.

## Schritt 2 – Umbau (env-gated, gemessen, dann verworfen)

In `drawDirtyScreenParts` (Zeilennummern im Experiment, +16 ab `:580`):

- `:585` `hdCompositeFirst = getenv("HD_COMPOSITE_FIRST")`
- `:586-623` bisheriger Komposit-Block (Maus-Warp, `renderHDComposite()`
  jetzt `:604`, Cursor, hdperf) als Lambda `hdRunComposite`
- `:625-628` bei `HD_COMPOSITE_FIRST=1`: Komposit **vor** den Strips
  und **ohne** `_mainMenuIsActive`/`_comiQuitMenuIsOpen`-Gatter
- `:630-643` Verb/Text/Main-Strips (`updateDirtyScreen`/`drawStripToScreen`)
- `:650-652` ohne Env: bisherige Reihenfolge inkl. Gatter unveraendert

Bau: `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh
/opt/data/worktrees/comi-c/scummvm/fork/build-x11` erfolgreich
(`LINK scummvm`, nur vorbestehende Warnungen).

## Schritt 3 – Messung

Vor dem Lauf: `pgrep -a scummvm` leer, `DISPLAY=:99 xdpyinfo` ok,
`reports/sicht/65/hd.png`/`8bit.png` existierten nicht,
`meta.json` sha256 `9cc06a80…f5a671` (unveraendert nach dem Lauf).

Aufruf (Umgebung wird vom Skript per `os.environ` an ScummVM vererbt):

```
cd reports/sicht/65 && HD_COMPOSITE_FIRST=1 \
  /opt/data/local/comi-hd-repo/venv/bin/python run_rapid65.py hd 288
```

`markers.txt` (dieser Lauf, `run_rapid_hd/`): Menue per
`setvar 65 109` + `key m`, Klick `x=262 y=288` (Quit-Zone belegt in
`run_scan_hd/markers.txt`, `gfx_gui.cpp`-Hit-Test aus #65d):

```
MENU prompttext=2 panel=355944
HELD prompttext=2 panel=355771 alive=True
MOVE0 to=(262,288) alive=True prompttext=20008 panel=254083
PROMPT_FOUND move0 y=288 / RESULT ok_y=288
```

Das Skript kopiert den Fund bei `prompttext>15000` zusaetzlich nach
`reports/sicht/65/hd.png` (`run_rapid65.py:21,107`). Diese Datei
existierte vorher nicht; die Kopie (sha256
`43a1597e…f5344`, identisch zu `run_rapid_hd/quit_prompt.png` und
`rapid_00.png`) wurde nach der Auswertung wieder entfernt, damit der
Vorher-Zustand (kein `hd.png` dort) gilt. Belegbild dieser Lane:
`run_rapid_hd/rapid_00.png` (= `quit_prompt.png`), getrackte
`markers.txt` im selben Verzeichnis.

Exakte Farbzaehlung (2560x1920, `(255,210,82)` Prompt,
`(255,238,123)` Menueflaeche, `(24,64,213)` blaue Balken), mit
`numpy`/`PIL` nachgerechnet; Vorher-Werte vor dem Lauf am alten
`rapid_00.png`/#65d-Stand gegengeprueft:

| Bild | Prompt | Menueflaeche | Menue-Bbox | Blau | Blau-Bbox |
|---|---|---|---|---|---|
| Mit Gatter (main, #65d, Prompt lt. Log offen aber nicht praesentiert) | 2 px | 364181 px | x88-1279 y728-1503 | 11620 px | x416-763 y812-942 |
| **Nachher `HD_COMPOSITE_FIRST=1`, `rapid_00.png` (Prompt)** | **20008 px** | **254083 px** | x88-1279 y728-1503 | **5540 px** | **x416-479 y812-958** |
| Nachher, `menu.png` (Menue vor Quit-Klick) | 2 px | 355944 px | x88-1279 y728-1503 | 12538 px | x416-763 y812-958 |
| Archiv HD vor Fix (`archive/sicht65-vor-fix/hd.png`) | 20008 px | 254713 px | x88-1279 y728-1503 | 5540 px | x416-479 y812-958 |
| Archiv 8-Bit vor Fix (`archive/sicht65-vor-fix/8bit.png`) | 20008 px | 502124 px | x84-1279 y728-1503 | 30990 px | x416-763 y812-1219 |

Erfolgskriterium (Prompt >15000 px **und** Menueflaeche >300000 px):
Prompt erfuellt (20008 px), Menueflaeche im Promptbild **nicht**
(254083 px). Zum Vergleich: Schon im reinen Menuebild (`menu.png`)
ist Blau mit 12538 px und Bbox-Hoehe bis y958 statt y1219
(8-Bit) vom HD-Bild beschnitten.

## Schritt 4 – Gegenprobe Symptom (Kanone ueber Menueflaeche): positiv, alter Fehler

- Blau im Nachher-Promptbild: **5540 px, Bbox x416-479 y812-958 –
  pixelgenau der Archiv-HD-Wert** (8-Bit: 30990 px, x416-763
  y812-1219). Rechte und untere Haelfte der blauen Balken sind durch
  die HD-Kanone verdeckt – exakt das gemeldete Symptom und der
  Archiv-HD-Befund aus #65 (`messung.txt` dort: Diff-Bbox
  x16-1275 y796-1547).
- Diff >30 (max. Kanaldifferenz), nachgerechnet:
  Nachher gegen Archiv-8Bit 480313 px, Bbox x16-1275 y190-1547
  (Spiel x4-318 y47-386) gegen Archiv-HD gegen 8Bit 467399 px,
  Bbox x16-1275 y796-1547 (Spiel x4-318 y199-386): gleiche
  Kanonen-X-Spanne; die Ausdehnung nach oben (y190) ist der
  zusaetzliche Schaden der Reihenfolge selbst (s.u.).
  Nachher gegen Archiv-HD nur 13466 px (Bbox x120-1091 y190-1195) –
  das Nachher-Bild ist im Kanonen-/Menuebereich praktisch das
  Vor-Fix-HD-Bild.
- Warum die Reihenfolge in `drawDirtyScreenParts` das nicht heilen
  kann: Die Strips nach dem Komposit schreiben unskaliert nur in das
  obere linke 640x480-Systemrechteck (Kopie `:933`), die Kanone liegt
  im skalierten Bild bei y796-1547/x16-1275 und wird von dort nie
  erreicht. Messbar: Im oberen linken 640x480-Ausschnitt hat das
  Nachher-Bild 1566 Einzelfarben gegen 56 im Archiv-HD (Streifenmuster
  der unskalierten Palette-Bytes im 32-Bit-Puffer), Mittelwert
  (30.1, 17.2, 3.0) gegen Archiv-HD (30.1, 15.8, 0.0). Die
  Prompt-Sichtbarkeit kommt allein vom entfernten Gatter (Schritt 2
  im Komposit skaliert die GUI aus dem VirtScreen), nicht von der
  neuen Reihenfolge – und sie bringt die Kanone zurueck.

## Urteil und Verbleib

**Verworfen.** Die Reihenfolge `Komposit vor 8-Bit-Strips` in
`drawDirtyScreenParts` macht den Prompt sichtbar, stellt aber den
alten Fehler (HD-Kanone ueber Menue/Prompt, Menueflaeche 254083 px)
wieder her und zerstoert zusaetzlich das obere linke Viertel.
Ursache ist die Reihenfolge **innerhalb** `renderHDComposite`:
HD-Objekte/-Kostueme (2.5/2.6) werden nach der GUI (Schritt 2)
gezeichnet, und Schritt 2.6b darf Alpha-maskierte HD-Pixel nicht mit
8-Bit-GUI uebermalen.

Code-Aenderung daher per `git checkout` zurueckgenommen, sauber neu
gebaut; `strings` auf `HD_COMPOSITE_FIRST` im Lane-Binary nach dem
Rebuild = 0 Treffer, Gatter steht wieder bei `gfx.cpp:599`. Kein
Code-Commit; dieser Befund (fruh angelegt + Ergebnis) und die
Messartefakte `rapid_00.png`/`markers.txt` sind getrennt davon
committet. `reports/sicht/65/8bit.png`/`hd.png`/`meta.json`
unveraendert (s.o.), `archive/sicht65-vor-fix/` und `hd/` nicht
angefasst, nichts Vorbestehendes geloescht, kein Push.

Naechster Schritt (kein Fix in dieser Lane): GUI-Nachlage **im**
Komposit nach 2.5/2.6 – fuer Menue/Prompt-Rechteck die 8-Bit-GUI
(4x skaliert, wie Schritt 2/2.6b) auch ueber `hdAlphaMask`-Pixeln
zeichnen, oder HD-Objekte/Kostueme unterdruecken, deren Rechteck die
offene GUI schneidet; dazu muss `_mainMenuIsActive` vor dem ersten
Menue-Draw stehen (#65d). Danach ist das Prompt-Sichtpaar mit
denselben Skripten (`run_rapid65.py hd 288`, Erfolg Prompt >15000 px
bei Menueflaeche >300000 px und Blau unveraendert) erneut zu messen.
