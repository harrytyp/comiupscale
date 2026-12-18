# BEFUND DOKU BILDFOLGE – Werkzeuge dokumentiert, OFFENE-FEHLER nachgezogen

Stand 18.12.2026, Lane `doku-bildfolge` von `origin/main` (`2566b916`), Rolle coder.
Nur `docs/DEBUG-FEATURES.md`, `docs/OFFENE-FEHLER.md` und dieser Bericht geaendert.
Kein Build, kein `cargo`, keine Emulation, keine Messung; Score-Zahlen unveraendert:
12 offene Issues / 982 HD-Objekte / 0 fehlende State-Dateien.

## Aenderungen

### `docs/DEBUG-FEATURES.md`

- Zeile 200: neue Tabellenzeile `harness/bildfolge.py` mit Aufruf
  `python3 harness/bildfolge.py <ordner> [--csv <pfad>] [--json <pfad>] [--max-versatz N]`
  und Zweck (Flimmer-Mass je Bild, bester Versatz je horizontalem Streifen; Quelle
  `harness/bildfolge.py:1-33`, `:296-305`).
- Zeile 201: neue Tabellenzeile `harness/seq_metrics.py` mit Aufruf
  `python3 harness/seq_metrics.py <run-ordner>`, Zweck als duenner Wrapper um
  `bildfolge.werte_aus` und Ausgabe `<run-ordner>/seq_metrics.csv` sowie
  `seq_metrics.json` (`harness/seq_metrics.py:1-27`).
- Keine bestehende Tabellenzeile umgeschrieben; die Zeilen stehen nach
  `harness/shift_probe.py` (Zeile 199) und vor `harness/crop_pair.py` (Zeile 202).
- Zeilen 206-214: kurzer Absatz zu gemeinsamer Rechnung (`seq_metrics.py:14-27`),
  CSV-Spalten (`bildfolge.py:55-59`, `:221-233`), JSON-Frame-Liste/Zusammenfassung
  (`:235-292`), den bekannten Pfaden (`reports/konform/BEFUND_BILDFOLGE_ZUSAMMEN.md:1-56`)
  und der Grenze: Rechnung auf vorhandenen h/r-Bildfolgen; ob die zu messenden Raeume
  mit 30+ Bildern vorliegen, ist eine separate Messung.

### `docs/OFFENE-FEHLER.md`

- Abschnitt `## Was am Pruefstand fehlt` (Zeile 60) umformuliert: Werkzeuge existieren
  seit Merge `b520f8a2` (Commit `23f8747e`), naemlich `harness/bildfolge.py:1-33`
  (`:296-305`) und `harness/seq_metrics.py:1-27`, belegt in
  `reports/konform/BEFUND_BILDFOLGE_ZUSAMMEN.md:1-56` (Zeilen 62-66).
- `harness/room_by_room.py` bleibt als Einzelbild-Vergleich je Raum genannt (Zeile 67),
  ohne Aussage, dass Bildfolge/Flimmer-Mass/Ebenen-Vergleich fehlen.
- Zeilen 69-70: offen ist allein die Messung selbst auf vorhandenen Bildfolgen,
  insbesondere ob die Raeume mit mindestens 30 Bildern vorliegen.

## Abgleich mit Code und BEFUND

- Aufruf `bildfolge.py <ordner> [--csv] [--json] [--max-versatz]`: `harness/bildfolge.py:296-305`.
- Ordnerwahl `<ordner>` oder `<ordner>/seq`: `harness/bildfolge.py:62-69`.
- Flimmerdefinition Luma-Schwelle 25, 8-Bit unveraendert: `harness/bildfolge.py:14-19`,
  `:49`, `:200-208`.
- Streifenversatz bis zu 16 Streifen, Median, `versatz_uneinheitlich`:
  `harness/bildfolge.py:21-29`, `:50-53`, `:109-133`, `:210-219`.
- CSV-Spaltenfolge `idx,frame,flimmer_px,flimmer_share,versatz_dx,versatz_dy,
  versatz_uneinheitlich,strip_dx,strip_dx_std,md5_h,md5_r`: `harness/bildfolge.py:55-59`.
- JSON `frames`/`summary`: `harness/bildfolge.py:235-292`.
- Wrapper: `harness/seq_metrics.py:15` importiert `MAX_VERSATZ, werte_aus`;
  `:18-27` schreibt `<run-ordner>/seq_metrics.csv` und `seq_metrics.json`,
  akzeptiert Unterordner `seq` ueber `finde_ordner` (`bildfolge.py:62-69`).
- Beleg-Bericht zitiert: `reports/konform/BEFUND_BILDFOLGE_ZUSAMMEN.md` Zeilen 1-56
  (gemeinsame Rechnung, Wrapper, Pfade, Schema, verbleibende Grenze).

## Nicht angefasst

`harness/`, `docs/LAUNCHER.md`, `docs/LAUNCHER_PLAN.md`, `launcher/`, `scripts/`,
`scummvm/`, `hd/`, bestehende Konform-Berichte. Fremde Arbeitsbaum-Aenderungen
(`opencode.json`, `run/`, `scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat`) wurden
stehen gelassen und nicht gestaged.

## Builder-Pruefung

- `git diff -- docs/DEBUG-FEATURES.md docs/OFFENE-FEHLER.md` und
  `git show --stat` auf genau die drei erlaubten Dateien pruefen.
- Zitatabgleich der Zeilenangaben in `harness/bildfolge.py`, `harness/seq_metrics.py`
  und `reports/konform/BEFUND_BILDFOLGE_ZUSAMMEN.md` (nur Doku, kein Lauf noetig).
- Keine offenen Saetze im Abschnitt `docs/OFFENE-FEHLER.md:60-71`, die Bildfolge,
  Flimmer-Mass oder Ebenen-Vergleich als fehlend bezeichnen.
