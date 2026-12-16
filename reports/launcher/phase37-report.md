# COMI Launcher Phase 3.7: Sichtpruefung Versionsbildschirm

Stand 2026-12-16, Branch `launcher-sicht` von `origin/main` (`3abaa6f7`,
Task 3.6 gemergt als `924b37c0`). Auftrag Task 3.7 aus
`docs/LAUNCHER_PLAN.md:334-336`. Kein Push, kein Merge, keine Aenderung an
`launcher/src/**`, den Baseline-Snapshots oder `docs/LAUNCHER_PLAN.md`.

## Dateien

Gesammeltes HTML: `reports/launcher/phase37/index.html` (10.320 Bytes,
218 Zeilen) mit relativem Bilderordner `bilder/` und Dumps in `dumps/`.

### Bilder (5 PNGs, alle mit Signatur `89 50 4e 47 0d 0a 1a 0a`)

| Datei | Masse | Bytes |
| --- | --- | --- |
| `reports/launcher/phase37/bilder/versions-success-640x400.png` | 640x400 | 1.024.556 |
| `reports/launcher/phase37/bilder/versions-success-1280x800.png` | 1280x800 | 4.097.191 |
| `reports/launcher/phase37/bilder/versions-disabled-640x400.png` | 640x400 | 1.024.556 |
| `reports/launcher/phase37/bilder/engine-success-640x400.png` | 640x400 | 1.024.556 |
| `reports/launcher/phase37/bilder/engine-success-1280x800.png` | 1280x800 | 4.097.191 |

Beide Groessen (640x400 und 1280x800) waren fuer beide Seiten direkt
renderbar, kein Ausweichformat noetig. Bestehende Bilder und Snapshots wurden
nicht veraendert oder geloescht.

### Belege, Skripte und Tests

| Datei | Bytes / Inhalt |
| --- | --- |
| `reports/launcher/phase37/dumps/versions-success.txt` | 9.074 Bytes, Baumdump 63 Elemente |
| `reports/launcher/phase37/dumps/versions-disabled.txt` | 9.059 Bytes, Sperrgrund 1.0.6 |
| `reports/launcher/phase37/dumps/engine-success.txt` | 6.458 Bytes, Baumdump 51 Elemente |
| `reports/launcher/phase37/dumps/engine-disabled.txt` | 6.446 Bytes, Sperrgrund v0.0.70 |
| `reports/launcher/phase37/delta.txt` | 540 Bytes, 9 Zeilen aus `delta_packages` |
| `scripts/make_launcher_sicht.py` | erzeugt `index.html` aus Dumps und `delta.txt` |
| `tests/test_launcher_sicht.py` | 6 unittest-Faelle |
| `launcher/tests/versions_sicht.rs` | Belegtest fuer `delta_packages` mit `--nocapture` |

Aufrufe:

```text
./launcher/cargo.sh run -- --headless --page versions --state success --size 640x400 --out reports/launcher/phase37/bilder/versions-success-640x400.png
./launcher/cargo.sh run -- --headless --page versions --state success --size 1280x800 --out reports/launcher/phase37/bilder/versions-success-1280x800.png
./launcher/cargo.sh run -- --headless --page versions --state disabled --size 640x400 --out reports/launcher/phase37/bilder/versions-disabled-640x400.png
./launcher/cargo.sh run -- --headless --page engine --state success --size 640x400 --out reports/launcher/phase37/bilder/engine-success-640x400.png
./launcher/cargo.sh run -- --headless --page engine --state success --size 1280x800 --out reports/launcher/phase37/bilder/engine-success-1280x800.png
./launcher/cargo.sh test --test versions_sicht -- --nocapture
python3 scripts/make_launcher_sicht.py
python3 tests/test_launcher_sicht.py
```

## Inhaltliche Zahlen

- HD-Tabelle: 9 Versionen 1.0.3 bis 1.0.11, je mit Datum, Groesse in Bytes,
  Bausteinen, Status und Delta-Zelle. `installiert` und `gewählt` bei 1.0.11.
  1.0.6 ist mit `nicht auswählbar: unvollständige Assets` markiert.
- Engine-Tabelle: 5 Builds v0.0.75 bis v0.0.50, je mit Datum, Notes-URL,
  Plattformen und Status. v0.0.70 ist als `nicht auswählbar: kein Asset fuer
  linux` markiert.
- Delta-Liste aus `delta_packages` (Ziel = Zeilenversion, installiert 1.0.10,
  keine Marker): 1.0.11 = `hd_assets_v1.0.11.zip` und
  `hd_patch_v1.0.11.zip` (update); 1.0.10 = keine (up-to-date); 1.0.3 bis
  1.0.5 und 1.0.7 bis 1.0.9 = volles Rezept Base und Patch (downgrade);
  1.0.6 = `version 1.0.6 is not selectable: incomplete assets` (error).
- HTML: 2 Abschnitte, 14 Datenzeilen (9 HD, 5 Engine), 5 Bilder, 9 Delta-Zellen.

## Tests und Build

| Pruefung | Ergebnis |
| --- | --- |
| `./launcher/cargo.sh check` | rc=0 |
| `./launcher/cargo.sh test --bin comi-hd-launcher` | 91 passed, 0 failed |
| `./launcher/cargo.sh test --test smoke` | 4 passed, 0 failed |
| `./launcher/cargo.sh test --test snapshots` | 1 passed, 0 failed |
| `./launcher/cargo.sh test --test engine_versions` | 3 passed, 0 failed |
| `./launcher/cargo.sh test --test version_catalog` | 4 passed, 0 failed |
| `./launcher/cargo.sh test --test versions_sicht` | 1 passed, 0 failed |
| `python3 tests/test_launcher_sicht.py` | 6 Tests, OK, rc=0 |
| Score-Lauf (`score_projects.py`) | COMI 14 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien |

Die Score-Zahlen bleiben unveraendert bei 14 / 982 / 0.

## Offene Punkte

- Demo-Logtext im Versionsscreen widerspricht dem echten Delta: Der Demo-Logtext
  in `launcher/src/screens.rs:189` nennt nur den Patch
  (`Delta: nur hd_patch_v1.0.11.zip fehlt (4,6 MB)`), waehrend
  `delta_packages()` mit dem Demo-Rezept (`catalog.rs:1384-1420`) fuer Ziel
  1.0.11 von installiert 1.0.10 zwei Pakete liefert, naemlich
  `hd_assets_v1.0.11.zip` und `hd_patch_v1.0.11.zip`. Das ist eine Abweichung
  der Demo-Daten, kein Fehler des Screens; nicht angefasst.
- Der Engine-Demo-Screen setzt in `launcher/src/screens.rs:905-910` fuer
  `installiert` und `gewählt` beide Male `v0.0.75`. Der Auftragstext nennt
  `v0.0.74` als installiert. Die HTML-Tabelle gibt den echten Baumdump wieder
  (`v0.0.75` installiert und gewählt); `launcher/src/**` blieb unveraendert.
- `v0.0.50` hat im Demo-Katalog (`engine_versions.rs`, `demo_catalog`) ein
  Linux-Asset und ist im Dump auswaehlbar. Der Auftragstext verlangt die Markierung
  `kein Asset fuer linux` auch fuer `v0.0.50`; tatsaechlich fehlt das
  Linux-Asset nur bei `v0.0.70`. Die Tabelle folgt dem Dump.

## Naechster Schritt

Naechster Schritt ist Task 5.1 (Update-Pruefung und Release-Metadaten).
