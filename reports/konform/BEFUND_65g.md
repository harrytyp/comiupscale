# Befund #65g – Prompt-Stufe mit gemergtem Fix gemessen, 8bit-Seite fehlt

Lane `/opt/data/worktrees/comi-c`, Branch `fix/lane-c65g` auf
`origin/main` (`aa5af311`, Fix `eed9fc81` enthalten). Kein Push/Merge,
Issue bleibt offen. `reports/konform/issue65f/`, `hd/` und die
`run_*`-Verzeichnisse nicht angefasst (der Treiber schreibt seine
Laufartefakte wie vorgegeben dorthin; deren getrackte Dateien
`run_rapid_hd/markers.txt`/`rapid_00.png` sind vom Lauf veraendert,
wurden aber nicht committet – Commits enthalten nur die unten
genannten Dateien).

## Gemessen (HD, Prompt-Stufe)

Aufruf: `HD_GUI_OVER_HD=1 python3 reports/sicht/65/run_rapid65.py hd`
(Klick y=288, x=262 wie `run_rapid65f.py`; Treiber unveraendert,
Raum 9/Save 3, DISPLAY :99, `pgrep` vorher leer).
`markers.txt`: MENU 2/562317, HELD 2/562013,
MOVE0 Prompt 20008 / Panel 323460, PROMPT_FOUND.

Eigene Farbzaehlung (`reports/sicht/65/hd.png`, 2560x1920):

| Bild | Prompt (255,210,82) | Menue (255,238,123) | Blau (24,64,213) |
|---|---|---|---|
| `hd.png` (Prompt) | **20008 px**, x696-1764 y530-1076 | **323460 px**, x84-1279 y728-1503 | 38112 px, x416-763 y812-1203 |
| `run_rapid_hd/menu.png` (ohne Prompt) | 2 px | 562317 px | 77856 px, gleiche Bbox |
| #65f zum Vergleich | 20008 px | 323172 px | 38112 px, gleiche Bbox |

Prompt-Innenflaeche x1850-2049/y780-819 einfarbig (156,113,41);
Near-white rechts 0 px; saettiges Gruen unten-mittig 0 px.
Die Promptstufe ist mit dem gemergten Fix sichtbar und vollstaendig.

## Offen: 8bit-Seite (kein neues 8bit.png)

`python3 reports/sicht/65/run_rapid65.py 8bit` (ohne `HD_GUI_OVER_HD`)
praesentiert mit diesem Binary deterministisch **keinen** Prompt:

- 2x wie vorgegeben (`hd` -> `empty_hd`): Prompt 0 px, Panel 0 px,
  Bild fast schwarz mit Garble oben links. Ohne Background greift
  das Composite-Gatter `gfx.cpp:599` nie; nur unskalierte Streifen
  werden in den 2560-Buffer kopiert (vgl. #65d-Zusatzlauf).
- 1x Variante mit echtem Pack (Laufverzeichnis-`hd` als
  Symlink-Farm, Treiber unveraendert): Menue 364419 px praesentiert,
  Prompt nach Klick+Moves 2 px (Gate-First-Frame, Gefrierzustand).
- Codegrund: `HD_OFF_UNTIL` ist fuer COMI v8 wirkungslos –
  `ScummEngine_v8::setupScummVars` (`vars.cpp:496ff`) setzt
  `VAR_TIMER_TOTAL` nie (bleibt `0xFF`), die Bedingung in
  `gfx.cpp:2117` ist immer falsch. Reines 8-Bit ohne HD-Pack ist
  nicht praesentierbar (`hd_path` leer wird verworfen,
  Sibling-Fallback `scumm.cpp:1029ff`, Scale immer 4).

Kein Archivbild als `8bit.png` uebernommen. `meta.json` enthaelt
genau eine Frage (a/b/c) zur Nachlieferung der 8bit-Seite;
`bilder` nennt `hd.png` (gemessen) und `8bit.png` (fehlt, mit
Begruendung – wird von `sicht_html.py` ohne Datei uebersprungen).

## Ablage

- Commit 1: `reports/sicht/65/hd.png` + `messung.txt` (#65g-Abschnitt
  angehaengt, alte Zeilen unveraendert).
- Commit 2: `reports/sicht/65/meta.json` + `index.html`
  (`/opt/data/local/comi-hd-repo/venv/bin/python …/sicht_html.py …`)
  + dieser Befund.

Vorbestand, nicht committet: `scummvm_issue65.ini` und
`FixFiles.bat` waren schon vor dem Lauf veraendert (Umsortierung/
Zeilenenden, u.a. durch ScummVM-Laufschreibvorgange); die
Treiber-Laufdateien unter `run_rapid_hd/` (s.o.).
