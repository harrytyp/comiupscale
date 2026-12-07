# hd_assets_v1.0.7 (07.12.2026)

Ein Archiv fuer alles ausser den Kostuemen: `hd_assets_part1.zip`, 922.376.621 Byte,
SHA-256 `0e06571d0c10249e7fa5765952b7658c7febec2e56aa4e25807f677a3df57a4c`.

| Punkt | Ergebnis |
|-------|----------|
| Objektebenen | 144 von 234 waren eine reine 4x-Kopie der 1x-Leinwand, jetzt durch das Modell |
| Alpha | 53.686 Pixel abweichend zur alten Fassung, Formfehler 0, Sicherung unter `/opt/data/backups/layers-20261207` |
| Schluesselfarbe | Paletteneintraege der Maskenfarben sind vor dem Upscale transparent (#44) |
| Inhalt | backgrounds, objects, objects_layers, fonts, object_map.json |
| Kostueme | unveraendert aus v1.0.4, Teile 2 bis 4 |
| Installation | `scripts/install.sh --holen`, der Wizard im express-Modus ruft dasselbe |

Nachholbar: 24 weitere Ebenen liegen zwischen 0,99 und 1,00 Uebereinstimmung, die 705 Kostümframes
aus der weichen Messung sind nach harter Messung nur 131 echte Kopien und wurden nicht getauscht.
Der Piratenkopf in Raum 16 ist Hintergrundgrafik, kein Kostuem (`scripts/find_scaled_textures.py`).

# Stand der Auslieferung (20.10.2026)

Geprueft mit `bash scripts/verify_release.sh`, Ergebnis: **bestanden**.

| Punkt | Ergebnis |
|-------|----------|
| Linux-Engine | `ScummVM 2026.2.1gitdirty (Oct 20 2026 10:51:05)` |
| Windows-Binary | `scummvm.exe`, 20.10.2026 10:29, juenger als die Quellen |
| HD-Assets | 26662 Dateien, Pruefsummen stimmen |
| Texture-Packs | jede Datei genau einmal, fehlt 0, doppelt 0, fremd 0 |
| Raumvergleich | 93 Raeume, Mittel 0,54 %, schlechtester 8,8 %, keiner ueber 10 % |

## Behoben in dieser Runde

1. **Kamerafenster senkrecht**: `_screenTop` statt `camera._cur.y` (Fenstermitte).
2. **8-Bit-Leseposition**: das Virtuellbild ist immer bildschirmbreit, `xstart` ist kein
   Quellversatz. Vorher wurden gescrollte Raeume an der falschen Stelle gelesen.
3. **Figuren unter grossen Kostuemen**: durchsichtige Kostuemflaechen holten den Hintergrund
   zurueck und loeschten die 8-Bit-Figur darunter (Raum 89).
4. **Objektsichtbarkeit**: das HD-Objekt wird mit dem 8-Bit-Bild abgeglichen. Passt es nicht
   zusammen, ist es im Original verdeckt und wird nicht gezeichnet (Raeume 25 und 41). Das
   ersetzt die alte Differenzheuristik, die stehende Objekte faelschlich ausgeblendet hat.
5. **Raumwechsel**: Raeume werden ueber Spielstand und `startScene` geladen, damit Raumskript
   und Oberflaechensperre laufen wie im Spiel.

## Reproduzierbarkeit

- `scripts/build_release_assets.sh` — Pipeline, Nacharbeiten, Packs neu bauen und pruefen,
  Pruefsummen. Ein Aufruf, Abbruch beim ersten Fehler.
- Gewichte der Hochskalierung mit SHA-256 festgeschrieben (`docs/ASSETS.md`).
- `docs/asset-manifest.txt` — Pfad, Groesse, SHA-256 aller 26662 Dateien, `--check` vergleicht.
- `scripts/install_build.sh` — uebernimmt beide Engines, alte Fassung bleibt als `.prev`.
- `scripts/install.sh`, `scripts/package_release.sh` — Installation und Pakete (Linux 22,3 MB,
  Windows 13,1 MB).
- `docs/VERIFY.md`, `docs/MODDING.md`, `scripts/validate_hd_mod.py` — Pruefung und eigene
  Upscales.

## Offen

Aus `docs/STATUS.md` (Stand 26.05.2026) stehen noch Punkte, die der Raumvergleich **nicht**
abdeckt, weil er nur Inhalt gegen Inhalt stellt:

- **HD-Videos (MP4)**: ffmpeg-Pipe, faellt auf 8-Bit zurueck
- **Schwert-Cursor im Schwierigkeitsdialog** (Raum 87): Bedienelement, kein Raumobjekt
- **Kostuem-Unterauswahl**: alle Kostueme auf sub=1
- **HD-Schriften**: global abgeschaltet
- **Flimmern** und **Zoom-Effekt im Schwierigkeitsdialog**

Diese fuenf sind die naechste Arbeitsliste. Der Objekt-Culling-Punkt aus dieser Liste ist mit
dem Sichtbarkeitsabgleich erledigt.

### Raum 87: Titel wird gezeichnet, obwohl das Original keinen zeigt

Der Ausschnitt (`harness/crop_pair.py 87 4_kostueme 200 110 340 200 2`) zeigt in der
HD-Fassung den Spieltitel ueber der Holzvertaefelung, im 8-Bit-Bild steht dort nur Holz.

Quelle laut Protokoll: `costume HIT: actor=32 costume=0016 cel=5` und `actor=31 costume=0016
cel=79`. Die Ueberlagerung kommt also nicht aus der UI-Schicht (`step2.6b ui-overlay:
pixels=0`), sondern aus der Kostümebene mit Kostüm 0016. Entweder ist der Cel-Index dort
veraltet (`_hdCurrentCel` gegen `a->_frame`), oder der Akteur ist im Original unsichtbar und
wird trotzdem gezeichnet.

Naechster Schritt: `_hdCurrentCel` und `a->_frame` je Bild vergleichen und die Abweichung
protokollieren; danach die Cel-Auswahl korrigieren.

Ausserdem: kein Neuaufbau von null in dieser Sitzung (Kette vollstaendig, aber nicht
durchgefahren), Windows-Binary nicht gestartet, Raeume 87 und 81 mit 4,6 Prozent nicht am Bild
angesehen.

## Stand nach der Raum-fuer-Raum-Reihe

Tor: **bestanden**. 92 von 92 messbaren Raeumen, Mittel 0,31 Prozent starke
Abweichungen, kein Raum ueber 10 Prozent. Raum 81 ist ausgenommen und in
docs/rooms-excluded.txt begruendet.

Gemessen wird jetzt Raum fuer Raum mit festem Aufnahmezeitpunkt (Bild 60, nach dem
Sprung bei Bild 45), atomarer Bildausgabe und sofortigem Eintrag in die Ergebnisdatei;
bereits Gemessenes wird uebersprungen, Raeume ohne Aufnahme werden wiederholt.

Behobene Fehler dieser Reihe: Kamerafenster senkrecht, 8-Bit-Leseposition bei
gescrollten Raeumen, Figuren unter grossen Kostuemen, Objektsichtbarkeit ueber
Texturabgleich, Raumwechsel ueber Spielstand, HD-Schrift aus veralteten Puffern.

Offen: Raum 40 (gescriptete Schiffsschlacht, Spielzustand bei der Aufnahme variiert
zwischen 1,3 und 8,8 Prozent), Raum 81 (nicht anspringbar), Kostuem-Unterauswahl,
HD-Schriften als Ganzes, Flimmern, HD-Videos ohne Ausgangsmaterial.

## Raum 40: kein Zeichenfehler, bewegte Szene

Der rohe Vergleich schwankt zwischen 1,3 und 8,8 Prozent. Ursache ist die gescriptete
Schiffsschlacht: die Schiffe stehen im Aufnahmebild jedes Mal anders. Der Versatzsucher
(harness/shift_probe.py) findet in beiden geprueften Laeufen den besten Versatz bei
dx=0 dy=0 mit 0,8 und 2,7 Helligkeitsstufen (0,3 und 1,1 Prozent). Es fehlt also kein
Inhalt; die Kennzahl des rohen Vergleichs misst den Moment, nicht die Darstellung.

## Aufnahme-Pruefstand, Stand nach der Sichtpruefung

Verlaesslich:
- fester Zeitschritt (HD_FIXED_DELTA=20): zwei verschiedene Builds liefern dasselbe Bild
- Raumspur: room.cpp schreibt den geladenen Raum nach work/dumps/hd_room.txt (41 und 82 geprueft)
- Bildfolge: HD_DUMP_SEQ legt Paare ab, daraus laesst sich ein MP4 montieren
- Das Kennzeichen _hdInventoryOpen wird jetzt je Bild zurueckgesetzt; vorher blieb es nach
  dem ersten Oeffnen gesetzt und schaltete die Bildfolge dauerhaft ab

Geprueft: Raum 41 = Schiff auf offener See, Segel intakt. Raum 82 = Eis-/Schneeszene
(Seilbahnrad, Schienen), keine Segel.

Offen: die loechrigen Segel aus der Sichtpruefung sind in keiner der geprueften Szenen.
Es fehlt die Angabe, in welcher Szene sie auftreten. Alpha-Loecher sind gemessen
(160/500 Kostueme, 64/500 Objekte) und werden geschlossen, aendern aber das Bild von
Raum 41 nicht.
