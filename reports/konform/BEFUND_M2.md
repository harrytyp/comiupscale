# Befund M2: Eine Alpha-Regel hinter HD_LAYER_MODEL (Gruppe 2a)

Branch `m2-alpha` von `origin/main` (`43053b7e`, beim Start nachgezogen),
Lane `/opt/data/worktrees/comi-b`. Kein Push, kein Merge. Grundlage:
`docs/MASKEN-MODELL.md` Etappe 2 und `docs/RENDER-RULES.md` (Regeln 1 und 2
unangetastet: Raumgate `gfx.cpp:2845`/`:2876`-Umfeld und Schatten als
Abdunklung im Alpha-0-Zweig bleiben stehen).

## Zaehlung vorher / nachher (`scummvm/fork/engines/scumm/gfx.cpp`)

Vorher frisch gezaehlt: **31 Zeilen** enthalten das Wort `getenv`,
**27 Code-Aufrufe** `getenv(` (28 Treffer inkl. eines Kommentars),
**26 Literal-Namen**. Die Briefing-Zahl „31 Aufrufe auf 28 Zeilen" zaehlt
die Kommentarzeilen mit; die Code-Zahl ist 27.

Nachher: 32 Zeilen, 28 Code-Aufrufe, 27 Literal-Namen. Neuer Name:
ausschliesslich `HD_LAYER_MODEL` (ein Aufruf, `gfx.cpp:231`). Kein weiterer
neuer `getenv`-Name.

Die sieben Schalter sind seit M1 keine `getenv` im Zeichenweg mehr: sie
stehen als Bits in der `HD_DEBUG`-Tabelle (`gfx.cpp:191,220-226`) und werden
einmal in der Maske und einmal in den Cel-Flags gelesen.

## Die sieben Sonderfaelle und ihre Wirkung (vorher)

| Schalter | Wirkung im Code (Stand vorher) |
|---|---|
| `HD_MASK_ALLE` | Sichtbarkeitsprobe fuer Objekte ohne HD-Bild entfaellt; jedes Rechteck wird Missing-Maske (`gfx.cpp:2885` alt). |
| `HD_NO_MASKW` | `hdAlphaMask` wird bei gemalten HD-Punkten nicht gesetzt (5 Stellen in Schritt 2.6). |
| `HD_NO_REST8` | rest8-Durchlauf entfaellt: eigene 8-Bit-Reste werden nicht durch HD-Hintergrund ersetzt (`gfx.cpp:5180` alt). |
| `HD_NO_A0RESTORE` | Alpha-0-Zweig tut nichts: kein Hintergrund-Restore, kein Schatten (Schritt 2.6, `else`-Zweig). |
| `HD_NO_RING` | Eigener 8-Bit-Rest gilt als „Inhalt darunter" und bleibt stehen (Saum um die Figur, `besitzer == ai`). |
| `HD_NO_SHADOWBLEND` | Schatten-Abdunklung auf den HD-Hintergrund im Alpha-0-Zweig entfaellt (Issue #29). |
| `HD_CLIP_8BIT` | HD-Punkte nur an der 8-Bit-Silhouette (`hdFg8Map`, Toleranz `HD_CLIP8_TOL`); sonst `continue`. |

## Umbau (nur `gfx.cpp`)

- `hdLayerModelOn()` (`gfx.cpp:231`): `HD_LAYER_MODEL` einmal gelesen
  (`static const`), Default aus. Einziger neuer Name.
- `hdLayerAlpha(maske8, hdAlpha)` (`gfx.cpp:243`): die eine Regel
  `alpha = max(maske8, hdAlpha * (1 - maske8))`, in 0..255 gerechnet.
  Einzige Stelle der Formel.
- Masken-Builder (`gfx.cpp:255`): mit `HD_LAYER_MODEL` an werden die sieben
  Bits gar nicht erst gesetzt (kein `getenv` fuer diese Namen).
- Cel-Flags (`gfx.cpp:2342`): mit `HD_LAYER_MODEL` an werden die sieben
  Sonderfaelle nicht abgefragt; sie bekommen die Regel-Werte (Default aus:
  `clip8=false`, `keinA0Restore=false`, `keineMaske=false`, `ringAn=true`,
  `keinShadowBlend=false`, `noRest8=false`).
- Verwendungsstellen: `HD_MASK_ALLE` per Kurzschluss (`gfx.cpp:2929`),
  Maske setzen ueber `setztMaske` (`gfx.cpp:4939`), Silhouetten-Schnitt
  `!layerModel && clip8` (`gfx.cpp:5032`), Alpha-0-Eintritt und
  Schatten (`gfx.cpp:5105`, `:5147`), rest8-Gate (`gfx.cpp:5253`).
- Alpha-0-Entscheidung im Layer-Modell (`gfx.cpp:5192`): `maske8` ist die
  Clean-Differenz des Punktes, `hdAlpha` ist hier 0, also
  `alpha = hdLayerAlpha(maske8, 0)`. Die 8-Bit-Decke gewinnt nur fremd
  (`besitzer != ai`); der eigene Rest wird vom HD-Kostuem abgeloest
  (HD-Hintergrund zurueck). Schatten bleibt vorherige Abdunklung
  (RENDER-RULES Regel 2), kein Layer.
- Aus (`HD_LAYER_MODEL` nicht gesetzt): alle Pfade laufen wie vorher; die
  Regeln oben fallen auf die alten Bedingungen zurueck.

## Messung (Zahlen)

Aufnahme je Raum als Sequenz `h*.ppm`/`r*.ppm` (`HD_DUMP_SEQ`,
`HD_FIXED_DELTA=50`, `HD_CAPTURE_ROOM=<raum>`, Anker
`HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1`). Dumps unter
`_measure_archive/m2/`. Vergleich je HD-Pixel (RGB ungleich).

Wichtig zur Frame-Gleichheit: schon der Kontrolllauf **aus -> aus** (gleiches
Binary, gleiche Env, keine Codeaenderung) ist in Raum 19 nicht indexgleich:
15/20 Frames identisch, Summen `r` 916 px / `h` 8.504 px. Die Animationsphase
haengt am Aufnahmetakt, nicht am Code. Deshalb zaehlt unten je Frame, ob die
8-Bit-Eingabe (`r*.ppm`, von dieser Aenderung unberuehrt) identisch ist.

| Lauf | Ergebnis |
|---|---|
| Raum 19, aus -> an (20 Frames, gleicher Index) | 12/20 Frames `h` = 0 px. In **allen** Frames mit `r` = 0 ist auch `h` = 0. Uebrige Frames: `r` differiert (Phase), `h` folgt; groesster Fall Frame 18: `h` 5.293 px, BBox (406,304)-(549,445) in 1280x960, `r` dazu 863 px, BBox (203,152)-(272,222) in 640x480 (dieselbe Figur, Faktor 2). |
| Raum 19, Kontrolle aus -> aus | 15/20 Frames `h` = 0; Phasenrauschen wie oben. |
| Raum 30, aus -> an (20 Frames) | Ausserhalb `y >= 40` (1280x960): **0 px in allen 20 Frames**. Im Streifen `y < 40`: Summe 2.228 px, groesste Frame-BBox (334,0)-(651,37). Derselbe Streifen differiert eingangsseitig in `r` (53-90 px je Frame, SD); innerhalb eines Laufs ist das Muster periodisch (Frame 0 = Frame 12, `r`-Diff 0), zwischen Laeufen phasenverschoben. |
| Raum 19, an gegen an + alle 7 Schalter (`HD_MASK_ALLE`, `HD_NO_MASKW`, `HD_NO_REST8`, `HD_NO_A0RESTORE`, `HD_NO_RING`, `HD_NO_SHADOWBLEND`, `HD_CLIP_8BIT` je `=1`) | 9 Frames mit `r` = 0: alle `h` = 0. Die sieben Schalter wirken mit `HD_LAYER_MODEL=1` nicht (nicht abgefragt, s. o.). |
| Textfall Raum 19 (Satz sichtbar) | Textfarb-Pixel (blasses Gelb wie in BEFUND_EBENEN1, unteres Band): aus = an = **1.985 in allen 20 Frames**. Unveraendert. |

Damit ist die Regel auf eingangsgleichen Frames pixelgleich zum alten Weg
(0 px). Streng indexgleich ueber alle Frames ist das Kriterium in Raum 19
und 30 **nicht** erfuellt, weil schon die 8-Bit-Eingabe `r` zwischen zwei
identischen Laeufen phasenbedingt differiert (Kontrolle aus -> aus oben).
Das ist eine Aufnahme-/Phasenstelle (`HD_CAPTURE_FRAME`-Anker
`gfx.cpp:6345` alt bzw. `r`-Phasen im Raum), keine Stelle der Alpha-Regel
(`gfx.cpp:5192`). Thema insoweit **gesperrt**: ein indexgleiches
Vollbild-0 in Raum 19/30 ist mit dieser Aufnahme nicht belegbar; belegt ist
0 px auf eingangsgleichen Frames und 0 px ausserhalb des eingangsseitig
differierenden Streifens in Raum 30.

## Laufzeit vorher / nachher

Wall-Clock bis 33 Frames (Standard-Aufnahme, je ein Lauf; Schwankung
~0,5 s):

| Raum | Baseline-Binary (M1) | neu aus | neu an |
|---|---|---|---|
| 19 | 16,83 s | 16,45 s | 17,07 s |
| 30 | 15,86 s | 16,05 s | 15,94 s |

Frame-verankert (20 Frames): aus 8,63 s und 8,47 s, an 8,83 s,
an + 7 Schalter 9,45 s. Kein messbarer Unterschied ueber das Rauschen
hinaus. Einordnung: fuer diese sieben Namen gibt es seit M1 kein
`getenv` je Pixel (einmal Maske/Cel-Flags); die Regel kostet einen
`MAX`-Vergleich nur im Alpha-0-Zweig, der ohnehin verzweigt. Die
Behauptung „`getenv` je Pixel ist teuer" gilt fuer den Stand vor M1,
nicht fuer diese Schalter heute; gemessen ist oben, nicht geschaetzt.

## Regress

`harness/regress.py` (Haupt-Repo, Baseline
`/opt/data/projects/comi-hd/harness/baseline.json`) gegen die Lane:
Exit 0, „33 Baseline, 38 jetzt, 5 neu (19, 30, 65, 66, 67),
keine Regression".

Nicht angefasst: `hd/`, `config/object_map.json`, Produktionspack,
`state.json`, `docs/RENDER-RULES.md`. Fremd-dirty
`reports/konform/issue56/run_56_measure.sh` nicht committet.
