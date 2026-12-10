# #65b – Graphical glitches im Exit-Menü (Teil 2, Versuch 2)

Lane `comi-c`, Branch `fix/lane-c65b`, Basis `def571a9` (origin/main).
Fix-Commit: `6dda1b39` „fix(#65): kein HD-Komposit unter Hauptmenue und Quit-Prompt“.
Build: `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-c/scummvm/fork/build-x11` → rc=0 (Log: `reports/konform/issue65b/build.log`).

## 1. Die entscheidende Zeile (Beleg, gelesen statt vermutet)

`scummvm/fork/engines/scumm/gfx.cpp:596` (vor dem Fix):

```cpp
// HD composite: replace system buffer with native-resolution 32-bit composite
if (_hdScale > 1 && _hdBackgroundSurface.getPixels()) {
```

→ Zeile 614 `renderHDComposite();` läuft damit in **jedem** `drawDirtyScreenParts()`,
auch wenn eine GUI-Fläche gerade in den 8-Bit-Virt-Screens gezeichnet wurde.
`renderHDComposite()` selbst (`gfx.cpp:2050`) hat nur zwei Früh-Ausstiege:
Smush (`:2096`) und `HD_OFF_UNTIL` (`:2107`) — kein Menü-Gatter.

Aufrufkette zum Quit-Prompt (gelesen):

- Hauptmenü: `_mainMenuIsActive = true` (`gfx_gui.cpp:2525`), Schleife ruft
  `executeMainMenuOperation` (`:2628`) → `GUI_CTRL_QUIT_BUTTON` (`:2900-2903`) →
  `queryQuit()`.
- `ScummEngine_v7::queryQuit` (v8-Zweig, `gfx_gui.cpp:895`): setzt
  `_comiQuitMenuIsOpen = true` (`:912`), zeichnet Prompt-Box und Ja/Nein-Buttons
  in die Virt-Screens (`:987-1039`) und ruft `ScummEngine::drawDirtyScreenParts()` (`:1042`).
  `_mainMenuIsActive` ist in dieser Kette noch `true` (wird erst nach der Menüschleife
  auf `false` gesetzt, `:2667`) — der HD-Zweig an `gfx.cpp:596` ignorierte es aber.
- Zweiter Einstieg: `EVENT_QUIT` im Input (`input.cpp:313-343`) ruft `queryQuit()`
  nur bei `!_mainMenuIsActive` (`:323`) — dort ist nur `_comiQuitMenuIsOpen` gesetzt.

Ergebnis vor dem Fix: Nach dem 8-Bit-Frame mit Menü/Prompt malt das HD-Komposit
HD-Objekte (hier: die Kanone, Raum 9) über die GUI-Fläche. Das deckt die
Sicht-Messung (`reports/sicht/65/messung.txt`: Menüfläche 502124 → 254713 px,
blaue Balken 30990 → 5540 px).

## 2. Fix (1 Bedingung, 1 Zeile, Commit `6dda1b39`)

```cpp
if (_hdScale > 1 && _hdBackgroundSurface.getPixels() && !_mainMenuIsActive && !_comiQuitMenuIsOpen) {
```

(Kommentar im Code verweist auf Issue #65.) Kein Umbau des Compositors, keine
Änderung unter `hd/`. Schließt beide Einstiege (Hauptmenü-Pfad über
`_mainMenuIsActive`, Event-Quiet-Pfad über `_comiQuitMenuIsOpen`).

## 3. Messung – ehrlicher Stand: Quit-Prompt in dieser Lane nicht erreicht

Vorlage `reports/konform/issue65/measure65.sh` nach `issue65b/` kopiert
(`LANE=comi-c`, `DISP=:102`, Ausgabe nach `issue65b/<tag>/`). Je Lauf ein
ScummVM-Prozess, vorher `pgrep -a scummvm` leer, kein Altprozess.

**Laufpaar `vorher_8bit` / `nachher_hd`** (Original-Klick 1048,1132): Der Klick
traf den Quit-Button nicht — beide `quit_prompt.png` zeigen noch das Hauptmenü,
keinen Ja/Nein-Prompt (Prompt-Textfarbe (255,210,82): nur 2 px statt 20008 in
`reports/sicht/65/`). Button-Geometrie lt. `gfx_gui.cpp:4157` (v6-Setup):
Quit-Zentrum y≈262 (Spiel), yPos=262+lh+4; Klick y=283 lag darunter/knapp daneben.

Zahlen dieser beiden Läufe (Menü-Stufe, `count65b.py`/`count65b.txt`):

| Bild | Menüfläche (255,238,123) | Blaue Balken (24,64,213) |
|---|---|---|
| `vorher_8bit/quit_prompt.png` (Menü) | 354633 px | 17355 px |
| `nachher_hd/quit_prompt.png` (Menü, mit Fix) | 674860 px | 48697 px |
| Sicht-Referenz 8-Bit (Prompt offen) | 502124 px | 30990 px |
| Sicht-Referenz HD alt (Prompt offen) | 254713 px | 5540 px |

Im HD-Lauf mit Fix ist die Menüfläche vollständig sichtbar und die HD-Kanone
liegt nicht mehr über der Fläche (s. `nachher_hd/quit_prompt.png` vs.
`vorher_8bit/quit_prompt.png`); Diff >30 gegen den eigenen 8-Bit-Lauf:
453198 px, davon x≥1280: 0 px. Wegen der unterschiedlichen Stufe (Menü statt
Prompt) sind diese Zahlen **kein** direkter Vorher/Nachher-Beleg für den Prompt.

**Weitere Versuche (ebenfalls ohne Prompt-Bild):**

- `nachher_hd2`: Klick auf Spiel-(262,272) traf den Play-Button (Rechteck
  ab y≈247, `gfx_gui.cpp:4151`) zuerst — Menü schloss, kein Prompt.
- `nachher_hd3`: Quit per Ctrl-Q aus dem Spiel — in dieser Harness/Xvfb-Umgebung
  kam kein Prompt zustande (Prompt-Text 2 px).

Die Prompt-stufige Vorher/Nachher-Messung (Masken wie `measure_sicht65.py`)
steht damit noch aus; der Klick muss in das schmale y-Fenster zwischen
Play-Unterkante und Quit-Unterkante (15·lh-Fenster, s. §1-Geometrie) oder über
einen anderen, verlässlichen Quit-Auslöser laufen. Das ist der offene Rest.

## 4. Fazit

- Die den Glitch verursachende Zeile ist benannt und belegt:
  `gfx.cpp:596` (HD-Komposit ohne Menü-Gatter), Aufruf `:614`.
- Der Fix (`6dda1b39`) sperrt das HD-Komposit bei offenem Hauptmenü und
  COMI-Quit-Prompt; Build erfolgreich (rc=0).
- Messung vor Ort: Menü-Stufe bestätigt die Wirkrichtung (volle Menüfläche,
  keine HD-Kanone darüber); die Prompt-stufige Maskenzählung gegen
  `reports/sicht/65/` wurde in dieser Lane nicht erreicht (s. §3) und bleibt
  als Verifikation offen. Der Fix wurde deshalb **nicht** zurückgenommen —
  „ändert nichts“ ist durch die Menü-Stufen-Zahlen widerlegt, die Code-Kette
  ist unabhängig davon eindeutig.

Artefakte: `reports/konform/issue65b/{measure65.sh,measure65_hd3.sh,xtest.py,scummvm_issue65.ini,count65b.py,count65b.txt,build.log,vorher_8bit/,nachher_hd/,nachher_hd2/,nachher_hd3/}`.
Nachrechnen: `python3 reports/konform/issue65b/count65b.py`.
