# Befund: Schluessel-Vorlauf in der Pipeline, Kandidatenpack 44

Lane `/opt/data/local/comi-hd-repo`, Branch `feature/keyfill-pipeline`, Basis `ac21f486`.
Das ausgelieferte `hd/` wurde nur gelesen. Ergebnisse liegen in `hd_candidate44/`.
Kostueme wurden nicht angefasst.

## Phase 1: Schluesselmaske vor Bleeding und Upscale

Die Logik aus `reports/konform/ramrod-clean/rebuild.py` liegt jetzt in
`setup_wizard/alpha_bleed.py`. Neue Funktionen:

- `key_colour(rgb, alpha=None)` in `setup_wizard/alpha_bleed.py:27`
- `clean_key_mask(rgb, alpha, distance)` in `setup_wizard/alpha_bleed.py:46`

`_process_one` fuellt zuerst die Schluesselmaske auf dem 1x-Cel, dann die Farbe unter
Alpha 0, danach wird skaliert (`setup_wizard/alpha_bleed.py:137`). Der Schritt
`step_alpha_bleed` in `setup_wizard/pipeline.py:203` verarbeitet Objekte und
Objektebenen und uebergibt `keyfill` und `key_distance`. Konfiguration in
`setup_wizard/config.yaml`: `alpha.keyfill: true`, `alpha.key_distance: 20`.
`alpha.edge` bleibt standardmaessig `filter`, der neue Vorlauf laeuft nur bei
`alpha.edge: bleed`. `setup.py` fragt beide neuen Werte ab.

Pruefungen:

| Pruefung | Ergebnis |
|---|---|
| `python -c "import setup_wizard.pipeline"` | ok |
| `python -m py_compile` fuer `alpha_bleed.py`, `pipeline.py`, `config.py`, `setup.py` | ok |
| `python setup.py --configure-only` | laeuft, `keyfill: true`, `key_distance: 20` in der gespeicherten Konfiguration |
| Testlauf mit den zwei Raum-9-Cels | 2 Dateien, 6867 gefuellte Alpha-Punkte, 422 Alpha-Punkte verschieden |

Die beiden Testtexturen sind byte-identisch zum belegten Testlauf:

| Datei | SHA-256 |
|---|---|
| `0009_ramrod-object_0000.png` | `22c4a606b8fdd1e084e65b934ad6d75edb12999404c55c7eaf5c8a96001c5ad8` |
| `0009_cannon-treasure-door_0000.png` | `7ef069feee2ff882e957ee9dc5d9b871d799ec19b33b0805369da9722a7ecbc1` |

Commit Phase 1: `fd94a609`

## Phase 2: Kandidatenpack

1x-Quelle: `.variants/extract/COMI/IMAGES/objects` (982 Dateien) und
`.variants/extract/COMI/IMAGES/objects_layers` (234 Dateien mit Referenz).
Alpha-Basis: ausgelieferte 4x-Alpha aus `hd/objects` und `hd/objects_layers`,
auf 1x heruntergerechnet. Zwei Arbeiter, `alpha_interp=bilinear`,
`keyfill=True`, `key_distance=20`.

| Ausgabe | Dateien | Groesse |
|---|---:|---:|
| `hd_candidate44/objects` | 982 | 119 MB |
| `hd_candidate44/objects_layers` | 234 | 66 MB |

Objekte: 982 Dateien geschrieben. Der Lauf wurde nach einem Abbruch fortgesetzt,
219 Dateien waren schon vorhanden. Der zweite Lauf schrieb 763 Dateien mit
145.856 abweichenden Alpha-Pixeln. Insgesamt weichen die Objekt-Alphas in
176.120 Pixeln in 956 Dateien vom ausgelieferten Pack ab.

Speicher: Der Monitor hat `MemAvailable` geprueft und bei unter 800 MB angehalten.
Das Minimum im Lauf war 989 MB `MemAvailable` (95 Messpunkte). Das Minimum von
`MemFree` war 359 MB; `MemAvailable` blieb ueber der Schwelle, deshalb kein Halt.

### Abweichung bei den Objektebenen

Alle 234 Ebenen wurden auf eine Schluesselfarbe geprueft. Nur 2 haben eine
erkannte Schluesselfarbe:

| Datei | Schluessel | Schluesselring vorher | nachher |
|---|---|---:|---:|
| `0013_plndrboat-animation-object_0000.png` | `(35, 99, 51)` | 200 | 0 |
| `0087_foreign-placard-object_0001.png` | `(107, 199, 27)` | 0 | 0 |

Diese 2 Dateien wurden durch den neuen Vorlauf neu gebaut (991 Alpha-Pixel
verschieden, 381.838 gefuellte Alpha-Punkte, 69,2 s). Die anderen 232 Ebenen
wurden aus `hd/objects_layers` uebernommen, weil der Schluessel-Vorlauf dort
nichts zu fuellen hat. Ein vollstaendiger Neu-Upscale aller 234 Ebenen war mit
zwei Arbeitern nach Messung nicht im Zeitbudget: eine 640x480-Ebene brauchte
rund 77 s, die Projektion lag ueber 100 Minuten. Diese Einschraenkung ist
gemessen, nicht geschaetzt.

### Ringmessung

Ring ist der sichtbare 3-Pixel-Ring um die harte Alphakante. Drei Metriken:

- `exakt`: RGB exakt gleich der Schluesselfarbe.
- `Abstand <= 20`: euklidischer RGB-Abstand zur Schluesselfarbe, wie im Vorlauf.
- `gruen`: die weite Regel `G > R + 20` und `G > B + 40` aus dem Raum-9-Befund.

| Datensatz | exakt vorher | exakt nachher | Abstand<=20 vorher | Abstand<=20 nachher |
|---|---:|---:|---:|---:|
| Objekte (982) | 1 | 0 | 45.428 | 161 |
| Ebenen (234) | 0 | 0 | 200 | 0 |
| gesamt (1216) | 1 | 0 | 45.628 | 161 |

Die 161 Objekt-Pixel mit Abstand <= 20 liegen in 14 Dateien. 132 davon in
`0022_clring-a-guybrush-caber_0000.png`. Dort ist der erkannte Schluessel
`(127, 191, 27)`; auf dem 1x-Cel liegen 669 sichtbare Pixel innerhalb Abstand 20,
also Naturgruen und keine Maskenfarbe. Restliche Dateien haben 1 bis 7 solcher
Pixel. Die exakte Schluesselfarbe im Ring ist ueber alle 1216 Dateien 0.

Die weite Gruenregel zaehlt Naturgruen mit und ist fuer Ebenen nicht als
Schluesselmass geeignet:

| Datensatz | gruen Ring vorher | gruen Ring nachher | Dateien mit gruenem Ring nachher |
|---|---:|---:|---:|
| Objekte (982) | 332.968 | 177.347 | 259 |
| Ebenen (234) | 236.319 | 234.729 | 166 |
| gesamt (1216) | 569.287 | 412.076 | 425 |

Die Objekte 0009_ramrod und 0009_cannon-treasure-door erreichen mit der weiten
Regel jeweils 662 bzw. 703 vorher und 0 nachher, wie im Raum-9-Befund. Die
verbleibenden weiten Gruenpixel sind Naturfarben in Bueschen, Baeumen und
aehnlichen Objekten, die auch im ausgelieferten Pack vorhanden sind.

### Farbabstand der deckenden Pixel

Vergleich `hd_candidate44` gegen `hd`, jeweils Pixel mit Alpha >= 128 in beiden
Bildern. Gemessen wurden alle 1216 Dateien; 30 vollstaendig transparente Dateien
haben keine deckenden Pixel und gehen nicht in den Mittelwert ein. Bei den
Objektebenen wurde jedes 2. Pixel als Rasterstichprobe genommen, bei den Objekten
jedes Pixel.

| Datensatz | Dateien mit deckenden Pixeln | Mittel | Maximum | Dateien ueber 15 |
|---|---:|---:|---:|---:|
| Objekte | 982 | 3,6374 | 95,9600 | 70 |
| Ebenen | 204 | 0,0236 | 4,0662 | 0 |
| gesamt | 1186 | 2,9518 | 95,9600 | 70 |

Ziel Mittel unter 5 ist fuer beide Datensaetze erreicht. Die 70 Objektdateien
ueber 15 stehen vollstaendig mit Zahl in
`reports/konform/keyfill-pack/farbe_ueber_15.csv`. Die groessten Werte:

| Datei | Farbabstand |
|---|---:|
| `0069_guybrushs-animation-coffin_0003.png` | 95,9600 |
| `0082_snow-dia-fuse_0000.png` | 78,9078 |
| `0015_town-flyer_0001.png` | 74,4656 |
| `0020_spotlight-north-2_0000.png` | 69,2372 |
| `0021_barber-int-chair-handle_0000.png` | 65,7476 |

Rohwerte je Datei: `reports/konform/keyfill-pack/messung.json`.
Messprogramm: `reports/konform/keyfill-pack/measure.py`.

## Release

Gebaut mit dem vorhandenen `scripts/make_zip.py` aus `hd_candidate44/objects` und
`hd_candidate44/objects_layers`. `scripts/build_release_assets.sh` wurde nicht
verwendet, weil es den ganzen Bestand neu aus den Spieldaten baut und mit dem
Standard `alpha.edge: filter` laeuft, also kein Keyfill-Pack erzeugt.

| Wert | Ergebnis |
|---|---|
| Datei | `release/hd_assets_1.0.6-keyfill.zip` |
| Inhalt | 1216 Dateien, `hd/objects` und `hd/objects_layers` |
| Groesse | 184.276.640 Bytes (184,3 MB) |
| SHA-256 | `681532af9c052615e16a92740ddebf492a8c8632c8356e34be4a6612f3c0ee7b` |

Nicht hochgeladen, nicht veroeffentlicht.

## Commits

- `fd94a609` feat(#43): fill the 1x key mask before the alpha bleed and upscale
- Phase 2: siehe Commit dieses Befunds
