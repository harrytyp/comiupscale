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

Am 2026-12-07 mit `scripts/zip_remote_list.py` direkt gegen die Release-URLs gemessen
(HTTP-Range, nur Zentralverzeichnis; kein Archiv heruntergeladen):

| Paket | Groesse | Eintraege | Fonts |
|---|---:|---:|---:|
| `hd_assets_v1.0.5/hd_assets_part1.zip` | 931.296.693 Byte | 1352 | **0** |
| `hd_assets_v1.0.4/hd_assets_part1.zip` | 537.028.660 Byte | 920 | **5** |

Verteilung der obersten Verzeichnisse (v1.0.5 fuehrendes `hd/` entfernt):

- v1.0.5 part1: `objects` 982, `objects_layers` 234, `backgrounds` 135, `object_map.json` 1.
- v1.0.4 part1: `objects` 600, `objects_layers` 234, `backgrounds` 81, `fonts` 5.

Die fuenf Fonts in v1.0.4 part1 heissen exakt:

    hd/fonts/FONT0.NUT_chars.png
    hd/fonts/FONT1.NUT_chars.png
    hd/fonts/FONT2.NUT_chars.png
    hd/fonts/FONT3.NUT_chars.png
    hd/fonts/FONT4.NUT_chars.png

Der Melderspruch ist damit bestaetigt: v1.0.5 part1 enthaelt keine Fonts, v1.0.4 part1
enthaelt genau die fuenf PNGs. Die frueheren Zahlen des Orchestrators stimmen.

Reproduktion:

    python3 scripts/zip_remote_list.py <release-url> [--filter fonts]

## Aenderungen

- **Neu:** `scripts/zip_remote_list.py` liest per `Range` nur EOCD/ZIP64-Record und
  Zentralverzeichnis und listet die Eintraege; `--filter` schraenkt auf einen Teilstring ein.
- **`scripts/assets_manifest.txt`:** Der unverifizierte Font-Hinweis ist durch den gemessenen
  Stand ersetzt. Die v1.0.4-Zeile ist jetzt ausdruecklich die bewusst einzige Font-Quelle und
  wird nur fuer die fuenf PNGs geladen. URLs, Groessen und Paketzeilen sind unveraendert; es
  wurde keine neue Zeile fuer ein Paket erfunden, das es nicht gibt.
- **`release/windows/INSTALL.txt`:** Die Paketreihenfolge nennt v1.0.5 part1 (ohne Fonts) und
  zusaetzlich v1.0.4 part1 nur wegen der Fonts. Der Entwicklerhinweis zum Python-Upscaler nennt
  `models/RealESRGAN_x4plus_anime_6B.pth` sowie `COMI_MODELS_DIR`/`COMI_MODEL_PATH` und stellt
  klar, dass das kein Installationsschritt fuer Spieler ist.
- **`docs/release-hd-assets-1.0.5.md`:** Die falsche Behauptung, v1.0.5 part1 enthalte Fonts,
  ist korrigiert (Inhalt, Groesse, Font-Quelle).
- Die Installation selbst laedt weiterhin fuer fuenf kleine PNGs das 537-MB-Archiv v1.0.4
  part1. Das ist derzeit die einzige belegte Quelle; die Manifest-Zeile bleibt deshalb.

## Offene Punkte

- **Font-Only-Paket:** Ein eigenes kleines Font-Archiv braucht einen neuen Release-Asset. Das
  ist eine Entscheidung von Kolja und nicht Teil dieses Laufs. Erst dann kann die
  Manifest-Zeile fuer v1.0.4 part1 durch das kleine Paket ersetzt werden.
- **Upscaler-Modell:** Das Modell wird weiterhin nicht automatisch geladen. Es ist ein
  Entwicklerwerkzeug; die Doku nennt jetzt Datei und Umgebungsvariablen, aber Endnutzer
  brauchen es nicht.
- **Kein Voll-Download:** Die Messung nutzte nur Range-Requests; die Archive selbst wurden
  weder geladen noch entpackt oder veraendert.
