# Befund #65d – Quit-Prompt-Sichtpaar mit aktivem Fix (Raum 9, Save 3)

Lane `/opt/data/worktrees/comi-c`, Branch `fix/lane-c65d` (Basis `origin/main` `e1c6c874`,
Fix `6dda1b39` in `scummvm/fork/engines/scumm/gfx.cpp:599` enthalten).
Ergebnis **Weg 3**: Kein neues `8bit.png`/`hd.png`-Paar in `reports/sicht/65/` erstellt.
`meta.json`/`messung.txt`/`index.html` dort und `archive/sicht65-vor-fix/` unverändert.
Der Prompt wurde logisch erreicht (eingetreten und blockiert, s.u.), ist mit dem
Fix-Binary in HD aber **nicht präsentierbar** – deshalb kein HD-Prompt-Screenshot
und kein Paar. Zahlen unten sind mit `measure_sicht65.py`-Definitionen nachrechenbar.

## Weg 1 – WM-Close statt Klick: gescheitert am SDL2-Backend

- `xdotool`/`wmctrl` nicht vorhanden. `WM_PROTOCOLS`/`WM_DELETE_WINDOW`
  (`proto=228 delete=229` auf `:99`) per `XSendEvent` (ctypes, Skript
  `reports/sicht/65/run_wmclose65.py`) an WID `0x200015` gesendet, `res=1`.
  Zustellung an einen Mini-X-Client mit gleicher Struktur (Offsets per C-Test
  verifiziert: `type=0 send_event=16 window=32 message_type=40 format=48 data=56`)
  funktioniert mit Maske 0.
- ScummVM (SDL2) reagiert nicht: `backends/events/sdl/sdl2-events.cpp:773ff`
  behandelt `SDL_WINDOWEVENT` nur für EXPOSED/SIZE_CHANGED/FOCUS – `CLOSE`
  fällt auf `default: return false`, es entsteht kein `SDL_QUIT` und damit
  kein `EVENT_QUIT`/`queryQuit()`. Prozess blieb am Leben, Promptfarbe 2 px.
- Fallbacks in derselben EVENT_QUIT-Familie, je einmal in *einer* X-Verbindung
  (Modifier gehalten): `Ctrl+Q` (Keymapper-POSIX, `default-events.cpp:366`),
  `Ctrl+C` (Engine-Pfad `input.cpp:1333`), `Alt+X` (`input.cpp:1333`).
  Alle: Prozess lebte, Promptfarbe 2 px, Menüefläche 0 px (Spielszene).

## Weg 2 – Hit-Test gemessen: Klicks treffen Quit, Prompt wird betreten und blockiert

- Eine env-gated Logzeile `RT_GUIHIT=1` in
  `ScummEngine::getInternalGUIControlFromCoordinates` (`gfx_gui.cpp:863`;
  `forbidden.h` verlangt `::getenv` + `warning()` statt `fprintf`). Bau über
  `build-lane.sh` erfolgreich. Instrumentierung wurde nach den Läufen per
  `git checkout` revertiert und sauber neu gebaut (`strings` auf
  `RT_PROMPT|RT_GUIHIT` im Binary = 0 Treffer).
- Raster (Hold-Klicks, `x=262`, absteigend 320→260, Screenshot je Klick,
  Menü per FIFO `setvar 65 109` + `key m` geöffnet; Skripte
  `run_grid65.py`, `run_hold65.py`, `run_scan65.py`, Logs in den `run_*-Dirs`):
  - `y304–320 → id=-1` (kein Control), `y300 → id=26` (Outer-Box)
  - **`y284–296 → id=13` (GUI_CTRL_QUIT_BUTTON)**, `y268–280 → id=12` (PLAY)
  - `y264 → id=11` (LOAD, nach Reopen), `y260 → id=15` (LOAD-Seite Cancel)
  - Engine sieht exakt die geklickten Koordinaten (`x=262`, `y=` Klick-y):
    kein Skalierungs-/Versatzfehler der XTest-Klicks (`screen = spiel*4`).
  - Damit ist die Annahme des #65c-Zwischenstands („Quit-Klicks blieben
    wirkungslos / Registrierung unklar", `meta.json` unverändert s. Weg 3,
    dortige Frage dadurch überholt) **widerlegt**: Die Klicks registrieren
    und treffen Quit zuverlässig. Ausführung erfolgt erst nach Button-Up
    (Slider-Drag-Schleife `gfx_gui.cpp:2594ff` wartet auf Release).
- Gezielter Quit-Klick `y=288` (Mitte der Quit-Zone) mit Zusatzlogs
  `RT_QUIT`/`RT_PROMPT` (temporär, revertiert):
  `RT_GUIHIT x=262 y=288 id=13` → `RT_QUIT execute op=QUIT rtl=0 version=8`
  → `RT_PROMPT entered version=8 confirm=1`. **Kein** Prompt-Loop-Ausstieg
  im Log in >35 s Beobachtung inkl. Mausbewegungen – der Ja/Nein-Prompt ist
  geöffnet und blockiert in `waitForBannerInput` (`gfx_gui.cpp:1062ff`).

## Warum trotzdem kein HD-Prompt-Screenshot: Präsentation friert mit Fix ein

- Alle Screenshots nach dem Quit-Klick zeigen das **unveränderte Menübild**:
  Promptfarbe `(255,210,82)` = **2 px** (Archiv-Prompt: 20008 px),
  Menüfläche/Farben identisch zum Bild *vor* dem Release
  (`run_rapid_hd/held.png` = `rapid_00.png`: je 2 / 364181 / 11620 px für
  Prompttext/Menüfläche/blaue Balken; Rapid-Serie 24 Bilder über ~32 s
  unverändert). Move-only im Prompt ändert nur Cursor-Pixel.
- Auch ein Seitenwechsel ist nicht sichtbar: Nach Save-Klick (`y240`, id10)
  zeigt `run_grid_hd/probe_244.png` weiterhin die MAIN-Seite statt der
  Save-Seite. Der präsentierte HD-Frame ist der **erste Composite-Frame**
  beim Menüöffnen – inkl. HD-Kanone über der Menüfläche (trotz Fix, weil
  `drawMainMenuControls()` bei `gfx_gui.cpp:2527` noch vor
  `_mainMenuIsActive=true` (`:2540`) präsentiert wird).
- Mechanismus (Code-Lektüre): Der Fix überspringt `renderHDComposite()`
  in `drawDirtyScreenParts()` (`gfx.cpp:599`), solange Hauptmenü oder
  Quit-Prompt offen ist. Im HD-Modus ist genau dieses Composite der
  skalierte Präsentationspfad (8-Bit-Streifen werden unskaliert in den
  2560-Buffer kopiert, `gfx.cpp:933`; das Composite überschreibt den
  Buffer vollständig, `gfx.cpp:5561`). Ohne Composite bleibt der stale
  Composite-Frame stehen; Prompt-/Seitenwechsel-Streifen erreichen den
  präsentierten Frame nicht (Promptfarbe im Promptrechteck identisch zum
  Vorher-Bild: 3109 px Szenenfarbe, kein Prompttext). Der Prompt ist also
  da, wird aber in HD unsichtbar – **der Fix behebt die Überlagerung nicht
  sichtbar, sondern friert das Bild ein** (inkl. Kanone auf dem ersten
  Menüframe). Ein Fix wird hier auftragsgemäß nicht gebaut.

## 8-Bit-Gegenlauf

- `HD_OFF_UNTIL=999999` (und auch `2000000000`) erzeugte im Lane-Binary
  weiterhin HD-Kostüme/-Kanone (Bedingung `gfx.cpp:2110ff` über
  `VAR_TIMER_TOTAL` griff für diesen Save/Binary nicht; Archiv-8bit zeigt
  dagegen 8-Bit-Kostüme). Prompt in diesen Läufen ebenfalls nur
  logisch betreten, im Screenshot nicht sichtbar (2 px).
- Zusatzlauf ohne HD-Pack (leeres `hd`-Ziel) erreichte Raum 9 per
  `HD_LOAD_SLOT` nicht (keine RT-Zeilen, Zählungen 0) – nicht weiter
  verfolgt (Zeitbox). Ein regelkonformes 8bit-Paar nach Auftrag
  (`HD_OFF_UNTIL=999999`) war damit in dieser Lane nicht herstellbar.

## Symptomzahlen (Promptstufe mit Fix: nicht messbar, Prompt nicht präsentiert)

Definitionen wie `measure_sicht65.py`. Bilder: `run_rapid_hd/rapid_00.png`
(nach Quit-Klick, Prompt laut Log offen+blockiert), `run_scan_hd/scan_292.png`
(Menü nach Quit-Klick), `run_grid_hd/probe_244.png` (nach Save-Klick).

| Bild | Prompttext (255,210,82) | Menüfläche (255,238,123) | Blaue Balken (24,64,213) | Near-white x1900–2559/y700–1149 | Sätt. Grün x853–1707/y1440–1919 (untere Hälfte) |
|---|---|---|---|---|---|
| `rapid_00.png` (Prompt lt. Log offen) | 2 px | 364181 px | 11620 px | 0 px | 0 px (505 px) |
| `scan_292.png` (Menü) | 2 px | 354544 px | 17355 px | 0 px | 0 px (505 px) |
| `probe_244.png` (nach Save-Klick) | 2 px | 354488 px | 17355 px | 0 px | 0 px (505 px) |
| Archiv 8bit vor Fix | 20008 px | 502124 px | 30990 px | 0 px | 0 px (517 px) |
| Archiv HD vor Fix | 20008 px | 254713 px | 5540 px | 0 px | 0 px (517 px) |

- (a) Fehlende Texte: Promptstufe mit Fix nicht messbar (Prompt nicht
  präsentiert, 2 px statt 20008 px). Menü-Buttontexte im Menübild weiterhin
  nicht sichtbar (unverändert zum Archivstand); alle Prompt-Worte waren nur
  im Archivpaar vorhanden (s. `archive/sicht65-vor-fix/messung.txt`).
- (b) Weißer Artefakt rechts: 0 px in allen drei Fix-Bildern und beiden
  Archivbildern – wie im Zwischenstand #65c.
- (c) Transparenz der Frage: Nicht messbar, Prompt in HD mit Fix unsichtbar.
  Archiv: Innenfläche einfarbig (156,113,41), max. Differenz 0.
- (d) Grüner Artefakt unten mittig: 0 px im unteren Mitteldrittel in allen
  Fix- und Archivbildern; Grünmaske untere Hälfte 505 px (Fix) bzw. 517 px
  (Archiv) – Hintergrundtextur, kein HD-Alleinunterschied.

## Dateien / Nachvollziehbarkeit

- Skripte: `reports/sicht/65/run_wmclose65.py`, `run_grid65.py`,
  `run_hold65.py`, `run_scan65.py`, `run_rapid65.py` (jeweils ein
  ScummVM-Prozess, `DISPLAY=:99`, Fenster per `xwininfo` auf 0,0).
  Läufe/Logs: `run_wm_hd/`, `run_grid_hd/`, `run_hold_hd/`,
  `run_scan_hd/`, `run_rapid_hd/`, `run_rapid_8bit/` (`markers.txt` je Dir).
- Belegbilder im Commit: `run_rapid_hd/rapid_00.png` (Prompt lt. Log
  offen, Bild = eingefrorenes Menü), `run_scan_hd/scan_292.png`,
  `run_grid_hd/probe_244.png` (Save-Seite nicht präsentiert).
- Archivpaar `archive/sicht65-vor-fix/` und `reports/sicht/65/meta.json`
  unverändert (Weg 3). Produktionspack `hd/` nicht angefasst, nichts
  gelöscht/verschoben, kein Push.
- Nächster Schritt (aus Befund, kein Fix in dieser Lane): Der Fix braucht
  neben dem Composite-Gatter einen skalierten 8-Bit-Präsentationspfad für
  Menü/Prompt (oder Composite-Reihenfolge mit GUI obenauf) und das
  `_mainMenuIsActive`-Flag muss vor dem ersten Menü-Draw stehen; danach
  ist das Prompt-Sichtpaar mit denselben Skripten (`run_rapid65.py hd 288`
  bzw. `8bit 288`, Erfolg Promptfarbe >15000 px) erneut zu fotografieren.
