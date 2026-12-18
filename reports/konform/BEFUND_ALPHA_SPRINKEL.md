# Befund Alpha-Sprenkel in Objekttexturen (#34)

Stand 2026-12-18, Branch `alpha34-sprinkel` (Basis `68d4b71a`, Auftrag nennt `e0028d16`).
Ergebnis: Die kleine Alpha-0-Inseln sind in allen betroffenen Objekttexturen geschlossen
(239 reparierte PNGs, 982 Objekte insgesamt), grosse gewollte Innenloecher und RGB sind
unveraendert, und der Erzeugungsweg schliesst die Inseln kuenftig selbst.

## Zaehlung (Regel wie im Issue)

Gemessen wird ausschliesslich der Alpha-Kanal: zusammenhaengende Alpha-0-Bereiche in
8er-Nachbarschaft, die den Bildrand nicht beruehren, mit Flaeche `< 64` Pixel. Fuer die
Issue-Zahl werden zusaetzlich nur Dateien mit mindestens 32 Sprenkelpixeln gezaehlt.
Werkzeug (neu mitcommittet, erweitert um `--count`/`--alpha-only`):

```
/opt/data/local/comi-hd-repo/venv/bin/python3 scripts/fill_alpha_speckles.py \
  --input <PNG-Ordner> --count --max-hole 64 --min-file-px 32 --report <csv>
```

| Messung | Vorher (Issue-Stand) | Vorher (heutiger Produktionsstand) | Nachher (Kandidat) |
|---|---:|---:|---:|
| Dateien mit Sprenkeln, Meldegrenze >= 32 px | **113** | 112 | **0** |
| Sprenkelpixel, Meldegrenze >= 32 px | **33051** | 33009 | **0** |
| Dateien mit Sprenkeln, ohne Meldegrenze | 241 | 239 | **0** |
| Sprenkelpixel, ohne Meldegrenze | 34639 | 34590 | **0** |

Die Issue-Baseline 113 / 33051 ist mit derselben Regel reproduziert. Der heutige
Produktionsstand ist um genau `0016_gross-chicken-object_0000.png` (5 Inseln / 42 px)
kleiner, weil diese Datei zwischen Issue-Messung (3.12.) und heute durch die #44-Arbeit
bereits bereinigt wurde (`_0001.png` lag mit 7 px unter der Meldegrenze). Die Differenz
113 - 1 = 112 und 33051 - 42 = 33009 ist exakt. Nach der Reparatur sind beide Zaehlungen
0 / 0.

## Zehn groesste Dateien (Vorher -> Nachher)

| Datei | Inseln vor | Pixel vor | Inseln nach | Pixel nach | grosse Loecher vor/nach | groesstes Loch vor/nach |
|---|---:|---:|---:|---:|---:|---:|
| `0087_foreign-placard-object_0000.png` | 3960 | 6477 | 0 | 0 | 0 / 0 | 0 / 0 |
| `0019_stage-broken-dishes_0000.png` | 961 | 2875 | 0 | 0 | 27 / 27 | 4801 / 4801 |
| `0012_treasure-flotation-device_0000.png` | 701 | 2440 | 0 | 0 | 10 / 10 | 1297 / 1297 |
| `0037_lc-plank-plank_0001.png` | 1101 | 2283 | 0 | 0 | 20 / 20 | 5254 / 5254 |
| `0023_clearing-b-rubber-tree-anim-obj_0000.png` | 308 | 1249 | 0 | 0 | 11 / 11 | 1727 / 1727 |
| `0036_lc-qurtr-bucket-lid-anim-object_0000.png` | 277 | 1165 | 0 | 0 | 7 / 7 | 250 / 250 |
| `0012_nickel-bag_0001.png` | 325 | 1131 | 0 | 0 | 8 / 8 | 684 / 684 |
| `0036_lc-qurtr-porthole_0000.png` | 369 | 1053 | 0 | 0 | 16 / 16 | 2110 / 2110 |
| `0087_easyhard-choice-object_0000.png` | 481 | 839 | 0 | 0 | 0 / 0 | 0 / 0 |
| `0023_clearing-b-caber-pile-anim-obj_0000.png` | 269 | 751 | 0 | 0 | 6 / 6 | 2741 / 2741 |

Vollstaendige Tabelle je Datei: `reports/konform/issue34/messung_vorher_nachher.csv`
(982 Zeilen, alle Spalten vor/nach). Verifikation:
`reports/konform/issue34/verify_alpha_speckles.py`,
Ausgabe `reports/konform/issue34/verifikation.txt`:

- reparierte PNGs im Kandidaten-Overlay: **239** (743 unveraenderte Objekte bleiben
  Produktion; zusammen 982 Objekte)
- RGB-Differenzen: **0** (RGB-Kanaele bytegleich), Randalpha-Differenzen: **0**
- grosse Innenloecher je Datei: Anzahl und groesstes Loch **identisch**, gesamt 280 vorher
  und 280 nachher
- `hd.json` und 8-Bit-Referenz unveraendert, kein Asset ausser den 239 betroffenen
  Objekttexturen neu geschrieben

Die reparierten Dateien liegen als Overlay unter
`reports/konform/issue34/nachher_objects/` (nur die 239 geaenderten PNGs).
Das Produktionspack unter `release/` wurde in diesem Coder-Lauf nicht beschrieben.
Erzeugt wurden sie mit `scripts/fill_alpha_speckles.py --alpha-only`, das nur den
Alpha-Kanal setzt (Ersatz-Alpha vom naechsten deckenden Pixel, bei diesen Masken 255).

## Geaenderte Erzeugungs-Stellen

Die Heilung sitzt im Erzeugungsweg, nicht nur im PNG-Patch:

1. `scripts/alpha_speckles.py` (neu): `schliesse_kleine_alpha_inseln()` und
   `zaehle_alpha_sprenkel()`. Labelt Alpha-0 mit 8er-Nachbarschaft, schliesst nur
   randfreie Inseln `< 64` px, fuellt nur Alpha.
2. `scripts/fix_mask_alpha.py`: direkt nach der Masken-/Objekt-Alpha-Berechnung
   (`alpha_new`) werden kleine Alpha-0-Inseln geschlossen; der Schliess-Bereich ist in
   der Abbruchregel (`allowed`) enthalten. Gilt fuer Objekt- und Ebenen-Zweig.
3. `scripts/upscale_esrgan.py`: in beiden Alpha-Zweigen (binaere SCUMM-Maske und
   Chaikin-Kontur) wird `alpha_4x` vor dem RGB-Nullen und vor dem Schreiben bereinigt.
   Ein neuer Upscale-Lauf fuegt die Sprenkel damit nicht wieder ein.
4. `scripts/fill_alpha_speckles.py`: `--count`/`--min-file-px` fuer die Issue-Zaehlung,
   `--alpha-only` fuer RGB-erhaltendes Schliessen; die alte `repariere()`-Funktion bleibt
   fuer bestehende Tests erhalten.

## Risiko

Die Schwelle 64 Pixel ist dieselbe wie in der Issue-Definition; ein echtes gewolltes
Detail-Loch unter 64 px wuerde mitgeschlossen, ist in den 982 Objekten aber nicht
beobachtet (die 280 grossen Loecher sind alle >= 64 px und unveraendert). Weil der
Kandidat als Overlay gepflegt ist und das Produktionspack nicht ueberschrieben wurde,
muss die Uebernahme der 239 PNGs nach `hd/objects` beim Release-/Sichtschritt bewusst
erfolgen; ein neuer Upscale-/Maskenlauf ist dagegen bereits geheilt.
