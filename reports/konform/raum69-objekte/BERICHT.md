# Raum 69: die 52 fehlenden HD-Objekte — Bericht (erlaubter Ausgang: 0 erzeugt)

Ergebnis in Zahlen: **0 von 52** Dateien erzeugt. `hd/objects` bleibt bei **982**
(Raum 69: **20**), Abdeckung bleibt bei **790** fehlend (Raum 69: **52**).
Grund je Name: kein 1x-Cel — die OBIM-Bloecke dieser Objekte tragen in
COMI.LA0 **kein Bild** (51 Faelle nur IMHD, 1 Fall genau 1 Frame fuer den
anderen Zustand). Kein Handmalen, kein Ersatzbild (Briefing-Grenzen).

## Baseline (vor dem Lauf festgehalten)

- Die 52 Namen aus `reports/konform/abdeckung/abdeckung.csv`, Raum 69,
  Spalte `fehlende_dateinamen`: `0069_stancrpt-bodies-1_0000.png` bis
  `0069_stans-water-cooler_0000.png`. Keiner lag in `hd/objects` vor.
- `sha256sum hd/objects/*` ueber alle **982** vorhandenen Dateien:
  `hd_objects_sha256_vorher.txt` in diesem Ordner. Nach dem Lauf erneut
  gehasht: **982/982 bitgleich, 0 Abweichungen** (nichts ersetzt/geloescht).

## Extract (step_extract)

- `setup_wizard/pipeline.py:86` (`step_extract`) ruft `scripts/export_all.sh`;
  dessen Schritt 1 ist `nutcracker sputm room decode COMI.LA0`. Das Skript
  bricht hier an seinen Pruefungen ab (Windows-Exe
  `tools/nutcracker-Windows_X64/nutcracker.exe` fehlt,
  `GAME_DIR=$PROJECT_ROOT/comi-hd-final` fehlt, `../nutcracker_src` fehlt).
- Gelaufen ist derselbe Decode ueber das Python-Modul im Repo
  (`tools/nutcracker`, gleicher Codepfad) auf
  `/opt/data/local/comi-hd-final/COMI.LA0`, Exit 0:
  **93 Hintergruende, 982 Objekte, 616 Objekt-Ebenen.**
- Mengenvergleich frische Extraktion gegen `hd/objects`: **identisch**
  (0 nur-frisch, 0 nur-hd). Von den 52 Zielnamen: **0** in der Extraktion.

## Warum 0 Cels (OBIM-Befund, COMI.LA0 Raum 69)

Alle 52 Zielobjekte (DOBJ 1105–1164) existieren im Raum, aber:

- **51** haben einen OBIM mit ausschliesslich `IMHD` (Name, Groesse,
  Position) — **kein** `IMAG`, kein `IMxx`. Das Originalspiel hat fuer diese
  Objekte (Totenkopf-/Leichen-Deko, Stan, sein Schreibtisch) schlicht kein
  Objektbild im Raumblock; sichtbar ist davon nichts Eigenstaendiges.
- **1** (`0069_stancrypt-gate-shadow_0001.png`, OBIM 1151) hat ein `IMAG`
  mit genau **1 Frame** — der liegt als `_0000` bereits in `hd/objects`;
  eine `_0001` gibt es in den Spieldaten nicht.

Gesamtbefund aller Raeume: 1522 OBIMs, **743 mit Bild, 779 ohne** — die
Zaehlebene-B-Luecke von 790 ist in ihrer Mehrheit dieser Typ (Objekt/Zustand
in DOBJ gefuehrt, aber ohne Bild im Spiel). Die 52 Namen kommen in keinem
anderen Raum mit Bild vor (Pruefung ueber alle LFLF).

## Upscale (step_upscale / step_alpha)

- Ausgefuehrt: **0 Dateien** (0 Cels gefunden, nichts zu skalieren).
- `alpha.edge` unveraendert (`filter` in `setup_wizard/config.yaml`).
- Der `filter`-Weg (`step_upscale`) nutzt die Windows-NCnn-EXE
  (`config/upscale/upscale_objects.sh`) — hier nicht vorhanden.
- Der Bleed-Weg (`step_alpha_bleed`) ist per Config aus und wuerde zudem
  eine vorhandene 4x-Alpha-Referenz brauchen
  (`setup_wizard/alpha_bleed.py:155` oeffnet die HD-Datei als Maskenbasis) —
  fuer neue Objekte prinzipiell nicht vorhanden.
- Belegte Fehler in `pipeline.py` (nicht angefasst, da fuer dieses Ergebnis
  ohne Wirkung): Zeile 256 `key_transparent` undefiniert (NameError),
  Zeile 163 `models_dir` undefiniert. Eigener Commit waere noetig gewesen;
  Entscheidung siehe `autopilot/decisions/pending/raum69-objekte.md`.

## Manifest + Abdeckung

- `hd/hd.json`: unveraendert, `pack_manifest.py --pack hd --check` meldet
  **OK** (93 Raeume, 982 Objekte, Skalierung 4) — es gab nichts Neues.
- `python3 reports/konform/abdeckung/abdeckung.py` erneut gelaufen:
  Kopfzahlen unveraendert — 93 Raeume, 28 mit 0 Dateien, 65 mit Luecke,
  **790 fehlend**; Raum 69: erwartet 72, vorhanden 20, fehlend 52.
  `abdeckung.csv`/`ABDECKUNG.md` byte-identisch zum Ausgangsstand.

## Erfolgskriterien (vorher festgelegt) gegen Messung

| Kriterium | Soll | Ist |
|---|---|---|
| `hd/objects` gesamt | 1034 | 982 |
| `0069_*` | 72 | 20 |
| Abdeckung Summe `fehlend` | 738 | 790 |
| Raum 69 `fehlend` / `vorhanden` | 0 / 72 | 52 / 20 |
| 982 Altdateien bitgleich | 0 Abweichungen | **0 Abweichungen (982/982)** |
| Neue Dateien 4x, Alpha nicht konstant, Farben > 1 | alle | 0 neue Dateien; 52 nicht committet, Grund „kein 1x-Cel" (Anzahl: 52) |

Ziel 790 → 738 ist mit den Spieldaten von Raum 69 nicht erreichbar, weil
52 der 72 Raum-69-Objekte im Original kein Bild haben. Die Zahl ist damit
kein Pipeline-Rueckstand, sondern eine Eigenschaft der Zaehldefinition
(Zaehlebene B in `abdeckung.py`).

## Sichtpruefung

- `review.html` in diesem Ordner: alle 52 Namen mit OBIM-Befund (Groesse in
  px, Position, Tags) und `raum69_imhd_positionen.png` (1x-Hintergrund
  Raum 69 mit den 52 IMHD-Kaesten). Neue Objekte in voller Aufloesung:
  **0** (es gibt keine).
- Hinweis: `scripts/asset_review_sheets.py` ist ein Vorher/Nachher-Werkzeug
  fuer Magenta-Fixes (PNG-Blaetter, Filter „>=500 opake Magenta-Pixel"),
  kein HTML-Einstieg — fuer 0 neue Dateien nicht anwendbar.

## Nicht angefasst

`gfx.cpp`, `object.cpp`, `actor.cpp`, `verbs.cpp`, `script.cpp`, `room.cpp`,
`config/object_map.json`, `setup_wizard/pipeline.py`, `config.yaml`,
bestehende Assets. Keine Loeschung, kein Tausch, kein Merge.
