# COMI E1 — HD-Ebene hinter die UI, hinter `HD_EBENEN_FIX` (Etappe 1)

Branch `fix/lane-ebenen1` von `origin/main`, Lane `/opt/data/worktrees/comi-b`.
Build: `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh
/opt/data/worktrees/comi-b/scummvm/fork/build-x11` — grün (`LINK scummvm`).

Hinweis zur Entscheidung: Der Auftrag nennt
`decisions/answered/comi-ebenen.md`; im Bestand liegt die Entscheidung als
`autopilot/decisions/pending/comi-ebenenschnitt.md` (Reihenfolge
8-Bit-Szene, HD-Komposit, UI; Etappe 1 hinter Schalter, Standard aus).

## Codestellen (`scummvm/fork/engines/scumm/gfx.cpp`, nur diese Datei)

- `gfx.cpp:587` — Schalter `HD_EBENEN_FIX` gelesen (Standard aus).
- `gfx.cpp:588` — Schalter aus: Verben (`kVerbVirtScreen`) und Text
  (`kTextVirtScreen`) wie bisher vor dem Hauptbild geblittet. Schalter an:
  diese beiden Blits entfallen an dieser Stelle.
- Hauptbild unverändert danach (inkl. Dirty-Range-Erfassung, die
  `renderHDComposite()` liest).
- `gfx.cpp:652` — Schalter an: Verben/Text werden **nach**
  `renderHDComposite()` geblittet (Reihenfolge: Hauptbild, HD-Komposit,
  UI). Schalter aus läuft der Block nie; die Reihenfolge ist exakt die
  alte (Verben, Text, Hauptbild, HD).
- `gfx.cpp:5094` und `gfx.cpp:5177` — Schritt 2.6b in
  `renderHDComposite()`: Schalter an hebt die `hdAlphaMask`-Ausnahme auf,
  sodass der 8-Bit-Diff gegen die saubere Vorlage auch über HD-Objekte/
  -Kostüme stempelt. Schauspieler-Bounding-Box-Schutz unverändert
  (kein Maskenumbau). Ein `getenv` je Bild, keins je Pixel.
- `akos.cpp` nicht angefasst (kein `getenv` dort).

Nicht angefasst: `hd/`, `config/object_map.json`, Produktionspack,
`state.json`, Sicht-HTML von Hand. Fremde Änderungen im Lane-Baum
(`reports/konform/issue56/`, `reports/konform/issue65b/`) liegen gelassen
und sind nicht committet.

## Zahl 1 — Schalter aus: Bild unverändert

- `harness/regress.py`: Exit 0, „keine Regression" (34 Baseline-Fälle mit
  Metrik). Die Baseline enthielt zusätzlich die Fälle 36 und 65 mit
  Urteil `kein_hd` (kein `diff_share`); mit ihnen crasht `regress.py`
  an `regress.py:42` (`KeyError: 'diff_share'`, vorbestehender
  Skriptfehler, Baseline ohne Metrik-Fälle gefiltert).
- Raum 19, neues Binary, Schalter aus, gegen Ist-Stand (altes Binary):
  Paar-`diff_share` 0,1898 statt 0,1896 (Δ +0,0002; Schwelle 0,02).
  `hd.png` gegen `hd.png`: 0,27 % der Pixel differieren
  (`diff_mean` 0,44) — nicht exakt 0, weil `sicht.sh` je Lauf das Paar
  mit höchster Korrelation aus der animierten Sequenz wählt (vorher
  `h00018`, nachher `h00003`). Textfarbe-Pixel im unteren Band:
  identisch 1985.

## Zahl 2 — Schalter an: Bild gemessen

Aufnahmen über `autopilot/sicht.sh` mit `HD_EBENEN_FIX=1`, Paare in
`reports/sicht/ebenen1/19/` und `reports/sicht/ebenen1/30/`
(`hd.png`/`8bit.png`, `index.html` über `sicht_html.py`):

| Raum | Korrelation | Paar-`diff_share` | `hd.png` an gegen vorher |
|------|-------------|-------------------|--------------------------|
| 19 | 0,967 | 0,1896 | 0,31 % Pixel geändert |
| 30 | 0,978 | 0,1908 | 0,38 % Pixel geändert |

## Zahl 3 — Text sichtbar (Pixelzahl, ehrlich)

Gemessen: Textfarbe-Pixel (blasses Gelb: R>180, G>150, B<130,
R−B>60) im unteren Band (y ≥ 85 %, `hd.png` 1280×960), vorher gegen
Schalter an; zusätzlich über alle Sequenz-Frames.

| Raum | vorher | Schalter an |
|------|--------|-------------|
| 19 (`Theaterbaum` sichtbar über HD-Sitzen) | 1985 | 1985 |
| 30 (Leerlauf, kein Sentence-/Talk-Text im Frame) | 949 | 949 |

Sequenz (32/33 Frames): Maximum = Median = 1985 (Raum 19) bzw. 949
(Raum 30), vorher und Schalter an gleich. Der Sentence-Text in Raum 19
wird in beiden Zuständen bereits von Schritt 2.7 (HD-Fonts) über die
HD-Ebene gezeichnet; in diesen Leerlauf-Aufnahmen lag kein verdeckter
Text vor, den die Ebenen-Umkehr hätte freilegen können. Die starke
Form des Kriteriums 3 (Textpixel-Zunahme) ist mit diesen Aufnahmen
**nicht** belegt — dafür braucht es ein Frame mit Talk-Text über
Figuren/Objekten. Offen: Talk-Text-Fall (#36) mit beiden Schalterständen
nachmessen; der Schritt-2.6b-Stempel über HD-Alpha-Flächen ist in
Leerlauf-Frames mit 0,31 %/0,38 % geänderten HD-Pixeln messbar, aber
ohne Text im Bild.

## Ergebnis

Schalter aus: unverändert (Zahl 1, bis auf die Frame-Wahl in `sicht.sh`).
Schalter an: HD-Komposit hinter Verben/Text und 8-Bit-UI-Stempel über
HD-Objekten (Zahl 2). Text-Kriterium in der starken Form offen (Zahl 3).
