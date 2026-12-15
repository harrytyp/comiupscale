# Befund #65h – 8-Bit-Referenz lauffaehig, Sichtpaar #65 vollstaendig, Issue geschlossen

Lane `/opt/data/worktrees/comi-b`, Branch `fix/65acht` auf `origin/main`
(`f9600ff7`). Kein Push, kein Merge. `docs/RENDER-RULES.md` beachtet,
kein neuer `getenv`-Schalter, kein neues `-D`.

## Ursache und Codeaenderung

Ein existierendes, aber leeres `hd/`-Verzeichnis (im 8-Bit-Lauf `empty_hd` als
Symlink) galt bisher als aktives HD-Pack: `HDAssetManager::setHDPath` setzte
den Pfad nur bei fehlender Existenz zurueck, nicht bei fehlenden HD-Dateien.
`ScummEngine::init` setzte dann `_hdScale = 4`; ohne Backgroundsurface griff
der Komposit-Gatter nie, und das Bild blieb schwarz mit Garble oben links.

Geaendert wurde genau eine Stelle: `HDAssetManager::setHDPath` in
`scummvm/fork/engines/scumm/hd_asset_manager.cpp:72-79` scannt wie bisher
`backgrounds/` und verwirft den HD-Pfad, wenn `_bgFiles.empty()` ist
(`_hdPath.clear()`, HD aus, `_hdScale` bleibt 1, Systemgroesse 640x480). Mit
echtem Pack (`_bgFiles` nicht leer) ist der Pfad unveraendert; `hd_asset_manager.h`
und `scumm.cpp` brauchten keine Aenderung. `grep -c getenv
scummvm/fork/engines/scumm/gfx.cpp` = **21** (unveraendert).

## Vorher (Binary ohne Fix, 8bit-Treiber mit `empty_hd`)

`env -u HD_GUI_OVER_HD python3 reports/sicht/65/run_rapid65.py 8bit`:
MENU/HELD/MOVE0-7 `prompttext=0 panel=0`, Bild fast schwarz mit Garble
x0-255/y0-127 (Zahlen wie BEFUND_65g). `gfx.cpp`-getenv-Zaehlung 21.

## Nachher (Binary mit Fix, 8bit mit `empty_hd`)

Log ohne `HDAssetManager: HD mode ENABLED` / `HD mode enabled, scale=4` /
`HD: init at 2560x1920`; Engine laeuft in 640x480 (`_hdScale = 1`). Fuer den
unveraenderten Treiber-Koordinatenweg `screen = spiel*4` wurde das Fenster
nach dem Start per `XResizeWindow` auf 2560x1920 gebracht (SDL nearest,
Engine-Puffer bleibt 640x480); Klick bleibt logisch x=262, y=288.

Aufruf: `env -u HD_GUI_OVER_HD python3 reports/sicht/65/run_rapid65.py 8bit`

`markers.txt` (`run_rapid_8bit/`): MENU `prompttext=0 panel=807072`,
HELD `prompttext=0 panel=804970`, MOVE0 `prompttext=17840 panel=570906`,
`PROMPT_FOUND move0 y=288`, `RESULT ok_y=288`, RC=0.

Eigene Farbzaehlung `reports/sicht/65/8bit.png` (2560x1920):

| Bild | Prompt (255,210,82) | Menue (255,238,123) | Blau (24,64,213) |
|---|---|---|---|
| `8bit.png` (Prompt) | **17840 px**, x832-1763 y828-1075 | **570906 px**, x84-1279 y728-1503 | 43680 px, x416-763 y812-1219 |

Prompt-Innenflaeche x1850-2049/y780-819 einfarbig (156,113,41), 1 Farbe;
Near-white rechts (x1900-2559/y700-1149) 0 px; saettiges Gruen unten-mittig
(x853-1707/y1440-1919) 0 px, Gruenmaske untere Haelfte 0 px; Nicht-Schwarz-Anteil
97,79 % (kein schwarzes/vergarbtes Bild). Kein Archivbild, echter neuer Lauf.

## HD-Kontrolle (Binary mit Fix, echtes `hd/`)

Aufruf: `HD_LAYER_MODEL=1 env -u HD_GUI_OVER_HD python3 reports/sicht/65/run_rapid65.py hd`
(`#65g` nutzte `HD_GUI_OVER_HD=1` auf `aa5af311`; M3 auf main fuehrt dasselbe
ueber Bit 52 der bestehenden `HD_DEBUG`-Maske). `markers.txt`: MENU `2/692628`,
MOVE0 `prompttext=20008 panel=453268`, `PROMPT_FOUND move0 y=288`.

Kontrollzaehlung: Prompt (255,210,82) **20008 px**, Bbox x696-1764 y530-1076
(gleiche Zahl und Bbox wie BEFUND_65g); Menue 453268 px, Blau 39200 px (der
Unterschied zu #65g stammt aus dem M3-Layer-Modell auf main, nicht aus #65h).
Der Kontrolllauf wurde nicht als Paarbild uebernommen; `reports/sicht/65/hd.png`
bleibt der #65g-Stand. Mit echtem Pack ist `_bgFiles` nicht leer, der
HD-Pfad in `setHDPath` also unveraendert.

## Ablage

- Code: `scummvm/fork/engines/scumm/hd_asset_manager.cpp` (`#65h`-Fix).
- Bilder/Sicht: `reports/sicht/65/8bit.png`, `index.html` (hd.png + 8bit.png,
  alter Stand nicht ueberschrieben), `messung.txt` (#65h-Abschnitt angehaengt,
  alte Abschnitte unveraendert), `meta.json` (Stand #65h ergaenzt, alte
  findings erhalten, Fragezeile aufgeloest).
- Issue: #65 mit einem englischen Kommentar (3 Saetze, Zahlen 17840/570906/43680
  und 20008 aus #65g) geschlossen, `gh CLOSED 2026-12-15`; offene Issues 19 -> 18.
- `autopilot/done.json` Eintrag `"65"` nachgetragen.
- Regress: `python3 /opt/data/projects/comi-hd/harness/regress.py
  /opt/data/projects/comi-hd/harness/baseline.json` aus der Lane, Exit 0.
