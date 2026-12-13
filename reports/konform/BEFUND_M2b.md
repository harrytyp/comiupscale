# Befund M2b: HD_LAYER_MODEL wird Bit 52 der HD_DEBUG-Maske

Branch `m2b-bit` von `m2-alpha` (`92ad1c48`), Lane `/opt/data/worktrees/comi-b`.
Ein Commit, Identitaet harrytyp, kein Push, kein Merge.

Hinweis zur Basis: `origin/main` stand bei Auftragsvergabe auf `43053b7e`
und ist inzwischen auf `2b8ec3a1` (Merge m2-alpha, 13.12. 14:27) gelaufen.
Der Branch wurde trotzdem wie befohlen von `92ad1c48` angelegt, nicht von
`origin/main`. Der Branch-Diff enthaelt gegen beide Basen (`43053b7e`
und `origin/main`) keine hinzugefuegte Zeile mit dem gesperrten Muster
(gezaehlt: 0).

## Umbau (nur `scummvm/fork/engines/scumm/gfx.cpp`)

- `kHdDbgLayerModel = 1ull << 52` im zweiten Enum (`gfx.cpp:167`, nach
  `kHdDbgNoRest8`, Bit 51). `1ull << 52 = 4503599627370496`.
- `{ kHdDbgLayerModel, "HD_LAYER_MODEL" }` in `hdDebugFlags`
  (`gfx.cpp:228`). Damit setzt auch der Name `HD_LAYER_MODEL=1` wie alle
  anderen Bits ueber den bestehenden Tabellen-Leseweg dasselbe Bit; es
  gibt keinen eigenen Leseweg mehr.
- Variante (Berichtspflicht aus Schritt 2): **beide** Lesarten, sauber
  getrennt. Nach aussen liest `hdLayerModelOn()` (`gfx.cpp:274-276`,
  direkt nach `hdDbg`) nur die einmal gebaute Maske:
  `return hdDbg(kHdDbgLayerModel);` Innerhalb von `hdDebugMaskBuild`
  ist die Maske noch im Aufbau; dort wird das Bit direkt an der
  halb fertigen Maske geprueft (`gfx.cpp:259`) und danach die sieben
  Gruppe-2a-Bits (`HD_MASK_ALLE`, `HD_NO_MASKW`, `HD_NO_REST8`,
  `HD_NO_A0RESTORE`, `HD_NO_RING`, `HD_NO_SHADOWBLEND`, `HD_CLIP_8BIT`)
  in der Maske geloescht. Endmaske und Wirkung sind damit dieselben wie
  in M2 (dort wurden die sieben Bits gar nicht erst gesetzt); die
  Aufrufstelle in den Cel-Flags (`gfx.cpp:2349`) und die Alpha-Regel
  selbst bleiben inhaltlich unveraendert. Kein Name der Gruppe 2a
  bekommt ein eigenes Lesen zurueck. Default bleibt aus: ohne Bit 52
  veraendert sich kein Sichtverhalten.

Zaehlung in `gfx.cpp`: Zeilen mit `getenv("` 27 -> **26**, Vorkommen von
`getenv(` insgesamt 29 -> **28** (jeweils genau minus eins). Kein
Gruppe-2a-Name mit eigenem `getenv` zurueckgekommen.

## Messung (Zahlen)

Aufnahme wie M2: `HD_DUMP_SEQ`, `HD_FIXED_DELTA=50`,
`HD_CAPTURE_ROOM=<raum>`, Anker `HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1`,
Eintritt per `--boot-param=<raum>`, Ende nach 20 Aufnahmen
(`HD_EXIT_AFTER_SHOTS=20`). Dumps unter `_measure_archive/m2b/`
(`aus19`, `an19` = `HD_LAYER_MODEL=1`, `bit19` =
`HD_DEBUG=4503599627370496`, `aus30`, `an30`, `bit30`, plus
`g7_19` = sieben Gruppe-2a-Schalter allein und `bitg7_19` = Bit 52
plus dieselben sieben). Vergleich je HD-Pixel (RGB ungleich); wie in
M2 zaehlt je Frame die 8-Bit-Eingabe (`r*.ppm`): nur auf Frames mit
`r` = 0 muss `h` = 0 sein, die uebrigen Frames differieren schon
eingangsseitig phasenbedingt (Kontrollbefund M2).

| Vergleich (je 20 Frames) | Ergebnis |
|---|---|
| Raum 19, aus -> an (Name) | 5/20 Frames `r` = 0: alle `h` = 0. Uebrige differieren eingangsseitig (Phase), `h` folgt. |
| Raum 19, aus -> Bit 52 | 12/20 Frames `r` = 0: **alle `h` = 0**. |
| Raum 19, Name -> Bit 52 | 5/20 Frames `r` = 0: alle `h` = 0. Dieselbe Wirkung wie M2. |
| Raum 19, Bit 52 -> Bit 52 + 7 Schalter | 12/20 Frames `r` = 0: alle `h` = 0. Die sieben Schalter wirken mit Bit 52 nicht. |
| Raum 19, aus -> 7 Schalter allein (Gegenprobe) | Auf den 5 `r`-gleichen Frames je 3.949 px in `h` (Summe 19.745): die Schalter aendern ohne Layer-Modell sehr wohl Pixel. Das Bit unterdrueckt sie also nachweislich, der Bit-Lauf ist kein Leerlauf. |
| Raum 30, aus -> an, aus -> Bit 52, Name -> Bit 52 | Ausserhalb `y >= 40` (1280x960): **0 px in allen 20 Frames** in allen drei Vergleichen. Kein Frame ist `r`-gleich (Streifen `y < 40` differiert eingangsseitig, wie in M2). |
| Textfall Raum 19 (Satz sichtbar) | Textfarb-Pixel (R>180, G>150, B<130, R-B>60, y >= 85 %): aus = Name = Bit = **1.985 in allen 20 Frames**. Unveraendert. Raum 30: 949 = 949 = 949. |

Damit: Sichtpaare wie in M2 (0 abweichende HD-Pixel auf
eingangsgleichen Frames bzw. ausserhalb des abweichenden Streifens),
Textfall unveraendert, und der Lauf mit `HD_DEBUG=4503599627370496`
liefert dieselben Zahlen wie der Lauf mit `HD_LAYER_MODEL=1` —
das Bit wirkt, belegt zusaetzlich durch die Gruppe-2a-Gegenprobe.

## Build und Regress

- `make -j1` in `scummvm/fork/build-x11` vorher und nachher: Exit 0
  (nur vorbestehende `-Wshadow`-Warnungen aus anderen Stellen).
- `harness/regress.py` (Baseline
  `/opt/data/projects/comi-hd/harness/baseline.json`): Exit 0,
  „33 Baseline, 38 jetzt, 5 neu (19, 30, 65, 66, 67),
  keine Regression" — wie in M2.

Nicht angefasst: `hd/`, `config/object_map.json`, Produktionspack,
`state.json`, `docs/RENDER-RULES.md`, `docs/MASKEN-MODELL.md`,
generierte Codepfade. Fremd-dirty
`reports/konform/issue56/run_56_measure.sh` nicht committet. Dumps
nur in `_measure_archive/m2b/` (uncommittet, wie M2).
