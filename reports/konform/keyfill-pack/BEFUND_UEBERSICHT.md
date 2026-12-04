# Befund: Uebersichtsseite Kandidatenpack 44, Textur und Spiel

Lane `/opt/data/local/comi-hd-repo`, Branch `test/keyfill-showcase`. Seite:
`reports/konform/keyfill-pack/uebersicht.html`.

## Beleg fuer den Kandidaten

Vor dem Spielbetrieb:

| Pruefung | Wert |
|---|---|
| `readlink hd` | `/opt/data/local/comi-hd-repo/comi-hd-final/hd` |
| `readlink -f hd` | `/opt/data/local/comi-hd-repo/scummvm/fork/hd` |
| md5 `0069_guybrushs-animation-coffin_0003.png` ausgeliefert | `a0ba42835021acf1a56f8ffb9f9c3ad7` |
| md5 dieselbe Datei in `hd_candidate44/objects` | `83f4ed7d6831c70e3bb8bfbf36db9abf` |

Danach wurde `mv hd hd_prod.link` und `ln -s hd_candidate44 hd` ausgefuehrt.
`readlink hd` war dann `hd_candidate44`, der md5 derselben Datei unter `hd/objects`
war `83f4ed7d6831c70e3bb8bfbf36db9abf`.

Das Kandidatenpack enthaelt nur `objects` und `objects_layers`. Fuer den
Spielbetrieb wurden die uebrigen Eintraege (Hintergruende, Kostueme, Fonts,
`object_map.json`, `hd.json`) als Symlinks auf das ausgelieferte Pack daneben
gelegt. Objektdateien und Alpha-Ebenen kamen ausschliesslich aus
`hd_candidate44`. Die Symlinks wurden nach den Laeufen wieder entfernt.

## Laeufe

Sechs Raeume, je ein Lauf pro Pack, Display `:96`, Frame `h00000`, Kamera
`camX=0 camY=0`, feste Zeitdifferenz. Alle Kandidatenlaeufe endeten mit
`rc=0`, je 16 HD- und 16 Referenz-Dumps. Raeume aus `hd/object_map.json` und
`hd_state.log`: 15, 20, 21, 22, 69, 82.

## Messwerte je Objekt

Farbabstand ist der Mittelwert der euklidischen RGB-Distanz ueber deckende Pixel
(Alpha >= 128) in beiden Packs. Schluesselfarbe ist der Anteil deckender Pixel
mit RGB-Abstand <= 20 zur erkannten Schluesselfarbe. Weite Gruenregel ist
`G > R + 20` und `G > B + 40`.

| Datei | Raum | Farbabstand | Schluessel vorher | Schluessel nachher | Gruen Textur vorher | Gruen Textur nachher | Gruen Spiel ausgeliefert | Gruen Spiel Kandidat | Geaenderte Spielpixel |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0069_guybrushs-animation-coffin_0003.png` | 69 | 95,9600 | 55,21 % | 0,00 % | 58,91 % | 2,77 % | 3912 | 3912 | 12296 |
| `0082_snow-dia-fuse_0000.png` | 82 | 78,9078 | 32,58 % | 0,00 % | 35,12 % | 0,00 % | 0 | 0 | 0 |
| `0015_town-flyer_0001.png` | 15 | 74,4656 | 0,00 % | 0,00 % | 12,72 % | 0,00 % | 53837 (Vollbild) | 53837 (Vollbild) | nicht messbar |
| `0022_clring-a-guybrush-caber_0000.png` | 22 | 7,5538 | 7,89 % | 0,80 % | 42,03 % | 41,90 % | 45629 | 45629 | 0 |
| `0020_spotlight-north-2_0000.png` | 20 | 69,2372 | 26,63 % | 0,00 % | 31,93 % | 0,00 % | 8646 | 762 | 17125 |
| `0021_barber-int-chair-handle_0000.png` | 21 | 65,7476 | 0,00 % | 0,00 % | 8,61 % | 0,00 % | 95 | 0 | 1131 |

Die Texturen wurden als beschnittener Ausschnitt auf schwarzem Grund gezeigt,
mit naechstem Nachbarn nur vergroessert, keine Bildkante unter 300 px.

## Nicht auffindbar oder ohne Spielunterschied

- `0015_town-flyer_0001.png`: Raum 15 ist 2096 px breit, das Objekt liegt bei
  `pos=(1168,240)`, der Lauf steht bei `camX=0` und zeigt nur 640 px. Das Objekt
  ist im vorhandenen Raumlauf nicht auffindbar. Die Seite zeigt die volle Kamera
  und die Textur. Eine Stichprobe der Speicherstaende 0 bis 33 enthielt keinen
  Raum 15.
- `0082_snow-dia-fuse_0000.png`: Raum 82 ist 640x997 gross. Der Dump zeigt den
  sichtbaren 640x480-Ausschnitt bei `camY=0`, das Objekt beginnt bei y=448. Im
  Ausschnitt wurde kein Unterschied zwischen den Packs gemessen.
- `0022_clring-a-guybrush-caber_0000.png`: Die Ebene in `objects_layers` ist im
  Kandidatenpack byte-gleich mit dem ausgelieferten Pack. Das Spielbild ist
  deshalb pixelgleich, obwohl die Objektdatei abweicht.

## Rueckbau

Nach den Laeufen: `rm hd`, `mv hd_prod.link hd`, danach `readlink hd` wieder
`/opt/data/local/comi-hd-repo/comi-hd-final/hd`, `readlink -f hd` wieder
`/opt/data/local/comi-hd-repo/scummvm/fork/hd`. Die drei geprueften md5 sind
gleich dem Ausgangsstand:

| Datei | md5 nach Rueckbau |
|---|---|
| `0069_guybrushs-animation-coffin_0003.png` | `a0ba42835021acf1a56f8ffb9f9c3ad7` |
| `0082_snow-dia-fuse_0000.png` | `1dc45664c68ead9db08e997a04f8129f` |
| `0015_town-flyer_0001.png` | `666db76fd045b725850b335479009d68` |

## Offen

70 Objektdateien haben einen mittleren Farbabstand ueber 15. Die vollstaendige
Liste mit Zahl steht auf der Seite im Abschnitt "Was noch offen ist" und in
`reports/konform/keyfill-pack/farbe_ueber_15.csv`.

Die Seite wurde mit `reports/konform/keyfill-pack/uebersicht/build_page.py` aus
`hd/objects`, `hd_candidate44/objects` und den Raum-Dumps erzeugt.
