# Befund Issue #40b – Fonts und Upscaler-Modelle im Installationspfad

Lane `comi-c`, Branch `fix/lane-c40b`, Basis `origin/main` `2ef55eb7`.

## Frage

Der Melder sagt, `hd_assets_v1.0.5/hd_assets_part1.zip` enthalte keine Fonts, obwohl das Repo
sie dort nennt, und empfiehlt stattdessen v1.0.5 part1 plus part2..4 aus v1.0.4. Zusaetzlich
meldet harrytyp, dass der Python-Upscaler `models/RealESRGAN_x4plus_anime_6B.pth` braucht und
nichts diese Datei herunterlaedt.

Zu klaeren ist deshalb:

1. Wie viele Eintraege und wie viele Fonts stecken wirklich in v1.0.5 part1 und in v1.0.4 part1?
2. Welche Verzeichnisse dominieren die Pakete (Groessenverhaeltnis)?
3. Welche Stellen in Manifest und Install-Doku behaupten etwas anderes und muessen korrigiert
   werden?

## Messplan

Die Archive werden **nicht heruntergeladen**. Ein neues Skript
`scripts/zip_remote_list.py` liest per HTTP-Range nur das ZIP-Zentralverzeichnis und listet die
Eintraege auf; optional mit `--filter`. Gemessen werden fuer beide URLs:

- Dateigroesse laut HTTP,
- Anzahl aller Eintraege,
- Anzahl und Namen der Font-Eintraege (`--filter fonts`),
- Verteilung der obersten Verzeichnisse.

Erst danach werden `scripts/assets_manifest.txt` und die Install-Doku an den gemessenen Stand
angepasst. Offen bleibt ein echtes Font-Only-Paket; das braucht einen neuen Release-Asset und
ist eine Entscheidung von Kolja, nicht dieses Laufs.

## Messung

_noch nicht gemessen – folgt im zweiten Commit._
