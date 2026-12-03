# BEFUND 24 – Objekt-Layer-Texturen tragen ihre Maske durch NUTcracker-Index 39

**Ergebnis:** Der ausgelieferte Stand ist gemessen. Alle **234** Dateien in
`hd/objects_layers` sind RGBA, **keine** ist mehr vollstaendig deckend. Die
Gegenprobe gegen die Geschwister-Objekte ergibt fuer **220 von 225** vergleichbaren
Dateien exakt 0,000 % Abweichung; die drei im Issue genannten Dateien sind exakt.
**5 Dateien** weichen ab, weil die Geschwister in `hd/objects` nach dem Layer-Bau
aktualisiert wurden. Ein Kandidatenpack `hd/objects_layers_candidate24` korrigiert
genau diese 5 und erreicht **225/225 exakt 0,000 %**. Das Produktionspack bleibt
unangetastet. Zur Laufzeit werden Layer-Dateien nicht geladen.

Lane: `/opt/data/worktrees/comi-c`, Branch `fix/lane-c24`, Basis `12b92568`.

## 1. Ist-Zustand im ausgelieferten Pack (alle 234 Dateien)

Befehl:

```
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue24/measure_layers.py
```

Messung ueber `hd/objects_layers/*.png` (Skript: `reports/konform/issue24/measure_layers.py`,
Rohdaten `layers_stats.json`):

| Kennzahl | Wert |
|---|---:|
| Dateien | 234 |
| Modi | ausschliesslich RGBA |
| Pixel gesamt | 1.511.362.560 |
| deckend (alpha=255) | 26.378.676 = 1,7454 % |
| transparent (alpha=0) | 1.484.983.884 = 98,2546 % |
| vollstaendig deckende Dateien | **0** |
| Anteil deckend je Datei: min / median / max | 0,0000 % / 0,3260 % / 86,0209 % |
| Anteil transparent je Datei: min / median / max | 13,9791 % / 99,6740 % / 100,0000 % |

Damit ist die Stichprobe des Orchestrators bestaetigt und auf alle 234 Dateien
ausgedehnt: Die Layer sind nicht mehr voll deckend, der Canvas-Bereich ist transparent.

## 2. Gegenprobe gegen die Geschwister-Objekte

Befehl:

```
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue24/crosscheck_tight.py
```

**Exaktes Kriterium:** sichtbar = `alpha > 0` (binaer, Toleranz 0). Von Layer und
Geschwister-Objekt wird jeweils die enge Boundingbox der sichtbaren Pixel gebildet;
die Formen muessen dieselbe Groesse haben (trifft auf alle 225 vergleichbaren Dateien
zu). Verglichen werden die binaeren Masken Pixel fuer Pixel. Ausgabe ist
`XOR-Pixel / sichtbare Objektpixel * 100`; die Flaechenabweichung ist
`|Layer sichtbar - Objekt sichtbar| / Objekt sichtbar * 100`. Die neun uebrigen
Dateien sind auf beiden Seiten vollstaendig leer (`both_empty`), also kein Fehler.

Gesamt (vor Kandidat, ausgeliefertes Pack):

| Kennzahl | Wert |
|---|---:|
| vergleichbare Dateien | 225 |
| exakt (XOR = 0) | 220 |
| Median Abweichung | 0,000000 % |
| Worst Case | 10,390528 % (`0001_logo-logo-object_0000.png`) |
| beide leer | 9 |

14er-Stichprobe (inkl. der drei im Issue genannten Dateien):

| Datei | Layer sichtbar | Objekt sichtbar | XOR % | Flaeche % |
|---|---:|---:|---:|---:|
| 0022_clring-a-gb-banjo-object_0000.png | 16152 | 16152 | 0,000000 | 0,000000 |
| 0009_cannon-door-keyhole_0000.png | 21768 | 21768 | 0,000000 | 0,000000 |
| 0072_morts-lantern_0000.png | 19032 | 19032 | 0,000000 | 0,000000 |
| 0009_cannon-treasure-door_0000.png | 421918 | 421918 | 0,000000 | 0,000000 |
| 0001_logo-logo-object_0000.png | 79920 | 89187 | 10,390528 | 10,390528 |
| 0087_easyhard-choice-object_0001.png | 316346 | 321567 | 1,623612 | 1,623612 |
| 0087_easyhard-choice-object_0000.png | 357677 | 360718 | 0,843041 | 0,843041 |
| 0087_foreign-placard-object_0000.png | 4228100 | 4260969 | 0,771397 | 0,771397 |
| 0001_logo-disclaimer_0000.png | 38819 | 39055 | 0,604276 | 0,604276 |
| 0001_logo-bear-mouth_0000.png | 21468 | 21468 | 0,000000 | 0,000000 |
| 0010_fort-wall-10_0000.png | 2475 | 2475 | 0,000000 | 0,000000 |
| 0012_nickel-bag_0000.png | 25781 | 25781 | 0,000000 | 0,000000 |
| 0015_town-door-1a_0000.png | 41847 | 41847 | 0,000000 | 0,000000 |
| 0014_big-glowing-ember-object_0000.png | 12217 | 12217 | 0,000000 | 0,000000 |

Die im Issue genannten **0,000 %** sind damit fuer die drei genannten Dateien und
220/225 insgesamt nachgeprueft. Die 5 Abweichungen sind kein Maskenfehler des
Layer-Zweigs, sondern Folge der neueren Objektdateien im ausgelieferten Pack: die
Layer wurden gegen aeltere Objekt-Alpha gebaut. Beleg (MD5 Geschwister-Objekt):

| Datei | shipped `hd/objects` | im Layer-Bau-Zip |
|---|---|---|
| 0001_logo-disclaimer_0000.png | 3bfc3ce2cd9e43c4949b1d9557b78f4f | 1fcf91ecf3b578ec11a75a63666b2709 |
| 0001_logo-logo-object_0000.png | ed9d2e957ac3650acbfb9f7c6a5e16d9 | 0c89d4784a282ac0d10b85a34898cc5d |
| 0087_easyhard-choice-object_0000.png | e75d662e9fb19c93e24d1fef907da99d | 4b57889d30b76e43ce0366e37ac265ae |
| 0087_easyhard-choice-object_0001.png | 45ab772544021bc06b8e3869fd4a786e | 2cd0e729e3020878adc3dee09e927d35 |
| 0087_foreign-placard-object_0000.png | ffeb0275806ae430b40e963276d9e3a3 | 432de2df7fbda86b092b0fc082d5363f |

## 3. Skript-Pfad

- **Canvas-Maske Index 39:** `scripts/mask_index.py:40-69`. `extra_indices` wird in
  `:55` zu den Magenta-Kandidaten addiert; die Randberuehrung wird in `:62-66`
  gefordert. Fuer die Layer uebergibt `fix_mask_alpha.py:246` bei `--layer`
  `extra = (39,)`.
- **Objekt-Rechteck:** `scripts/fix_mask_alpha.py:144-165`. `:149-152` nimmt die
  Boundingbox der Nicht-39-Flaeche (`~mask_bool`) als exaktes Objektrechteck.
- **Alpha vom Geschwister-Objekt:** `fix_mask_alpha.py:153-164`. `:155` liest
  `hd/objects/<name>` RGBA, `:156-158` skaliert nur bei Groessenabweichung mit
  NEAREST, `:159-164` legt das Alpha an `4*x0, 4*y0` auf die 4x-Leinwand.
  `:182` setzt `alpha_new = min(alpha_old, cv)`, also nur verkleinern.
- **4-px-Randfuellung:** `fix_mask_alpha.py:191-198`. `:197` bildet
  `band = dilate(hole, 4) & ~hole`, `:198` fuellt rein geometrisch; der Kommentar
  `:192-196` nennt ausdruecklich, dass die Canvas-Maske eine normale Raumfarbe ist.
- **Abbruchregel:** `:207-210` und `:223-225`; geaenderte Pixel muessen in der
  dilatierten Maskenflaeche liegen.

Der Code passt zu den Messwerten: Index 39 wird nicht ueber Farbe, sondern ueber
Palettenindex plus Randberuehrung gefunden; das Objekt-Rechteck kommt aus der
Nicht-39-Flaeche; das Alpha kommt aus der bereits freigegebenen Objekttextur.

Quellprobe (Original-ZIP, `objects_layers`): `0009_cannon-door-keyhole` Palette[39] =
`(63,63,27)`, Randanteil 1,000, Bildanteil 99,31 %; `0022_clring-a-gb-banjo-object`
Palette[39] = `(107,79,19)`, Randanteil 1,000; `0072_morts-lantern` Palette[39] =
`(39,11,0)`, Randanteil 1,000. Die im Issue genannte Raumfarbe ist damit fuer Raum 9
und 22 reproduziert.

## 4. Engine-Pfad

`hd_object_manager.cpp:240` `loadObject()` baut den Pfad in `:263` mit
`buildObjectPath()`. `buildObjectPath()` steht in `:59-62` und zeigt auf
`hd/objects`; `buildLayerPath()` in `:64-67` zeigt auf `hd/objects_layers`, wird aber
nirgends aufgerufen (nur Deklaration `hd_object_manager.h:132`). Der Kommentar
`:260-262` sagt explizit, dass Layer pre-composited auf dem vollen Hintergrund sind
und fuer Runtime-Kompositing nicht taugen.

Logbeleg (Raum 22, `engine_trace_room22.log`): `HdObjectManager: Loaded 560 object
mappings`, `OBJQUEUE: 982 object textures queued for lazy loading`; der Queue-Code
`hd_object_manager.cpp:496` benutzt `buildObjectPath()`. Treffer fuer
`objects_layers` im gesamten Lauf: **0**. Damit ist im Spiel kein Sichtfehler aus den
Layer-Dateien erwartbar. Es wurde kein Engine-Code geaendert.

## 5. Kandidatenpack bei echtem Rest

Die Messung zeigt 5 echte Restdateien (Worst Case 10,39 %), deshalb wurde ein
Kandidatenpack ausserhalb des Produktionspacks gebaut:

```
/opt/data/local/comi-hd-repo/hd/objects_layers_candidate24
```

- 234 Eintraege: **229 Hardlinks** auf unveraenderte Produktionsdateien, **5 neu
  geschrieben** (Alpha aus dem aktuellen Geschwister-Objekt, RGB unveraendert).
- Vorher/Nachher (sichtbare Pixel Layer / Objekt):

| Datei | vorher | nachher | Objekt |
|---|---:|---:|---:|
| 0001_logo-disclaimer_0000.png | 38819 | 39055 | 39055 |
| 0001_logo-logo-object_0000.png | 79920 | 89187 | 89187 |
| 0087_easyhard-choice-object_0000.png | 357677 | 360718 | 360718 |
| 0087_easyhard-choice-object_0001.png | 316346 | 321567 | 321567 |
| 0087_foreign-placard-object_0000.png | 4228100 | 4260969 | 4260969 |

Erzeugung: `reports/konform/issue24/build_candidate24.py`; Nachmessung:
`reports/konform/issue24/measure_candidate.py .../objects_layers_candidate24` →
**225/225 exakt, Median 0,000000 %, Worst Case 0,000000 %**. Das Produktionspack
`hd/objects_layers` wurde nicht veraendert.

## 6. Sichtpruefung

```
SICHT_BIN=/opt/data/worktrees/comi-c/scummvm/fork/build-x11/scummvm \
  bash /opt/data/projects/comi-hd/autopilot/sicht.sh 24 9
```

Ergebnis: Paar `h00108.ppm/r00108.ppm`, **Korrelation 0.858**, mittlere Differenz
18.68, 173871 Pixel >25. Das liegt ueber der 0,8-Schwelle; das Paar stammt aus einem
eigenen `HD_DUMP_SEQ`-Lauf auf `:99`. Dateien im Lane-Verzeichnis:
`reports/sicht/24/{8bit.png,hd.png,diff.png,messung.txt,ausrichtung.txt,cam.txt,meta.json,index.html}`.
`meta.json` enthaelt genau eine Frage mit drei Optionen; `index.html` wurde mit
`sicht_html.py` erzeugt. Das Issue bleibt offen.

## 7. Verwendete Messausgaben

- `reports/konform/issue24/layers_stats.json` – alle 234 Layer (Modus, Alpha-Zaehler)
- `reports/konform/issue24/crosscheck_tight.json` – Gegenprobe ausgeliefertes Pack
- `reports/konform/issue24/candidate24_report.json` – 229 Hardlinks, 5 Korrekturen
- `reports/konform/issue24/candidate24_crosscheck.json` – Nachmessung Kandidat
- `reports/konform/issue24/engine_trace.log`, `engine_trace_room22.log` – Engine-Laeufe
