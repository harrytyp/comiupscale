# Befund Abdeckung: Zaehlebene B um "OBIM ohne Bild" bereinigt (luecken 790 -> 0)

Basis: Branch `abdeckung-b` von `origin/main` (`54ee387c`), Lane
`/opt/data/worktrees/comi-b`. Umsetzung der Entscheidung
`autopilot/decisions/pending/raum69-objekte.md:8` ("Ja/Nein: bereinigen"):
`abdeckung.py` prueft jeden konstruierten Zaehlebene-B-Namen auf eine
1x-Bildquelle in den Spieldaten und zaehlt nur Namen **mit** Quelle als
`fehlend`. Namen ohne Quelle werden getrennt ausgewiesen; es wurde keine
Datei in `hd/` erzeugt, geaendert oder geloescht.

## Aenderung (Datei:Zeile)

- `reports/konform/abdeckung/abdeckung.py:52` `bildquelle_stems()`: frischer
  Decode ueber `tools/nutcracker` (`open_game_resource`, `get_rooms`,
  `read_room_settings`, `read_objects(version 8)`, `room_id` aus dem
  LFLF-Eintrag) — derselbe Pfad wie `scripts/extract_all_raw.py:87` und die
  raum69-Untersuchung. Der Decode schreibt nichts.
- `reports/konform/abdeckung/abdeckung.py:87` Aufruf im selben Lauf und
  Vergleich der Stems mit `hd/objects` (`:88-89`).
- `reports/konform/abdeckung/abdeckung.py:123-126` Aufteilung der
  konstruierten Namen: mit 1x-Quelle -> `missing_b` (`fehlend`), ohne Quelle
  -> `ohne_bildquelle`.
- `reports/konform/abdeckung/abdeckung.py:169-174` Ausgabe
  `Fehlende Dateien insgesamt` und `Namen ohne Bildquelle` getrennt.
- `reports/konform/abdeckung/abdeckung.py:192-200` CSV-Schema erweitert:
  Index 6 `fehlend` bleibt fuer den Score, neu `ohne_bildquelle` (Index 9)
  und `namen_ohne_bildquelle` (Index 10).
- `reports/konform/abdeckung/ABDECKUNG.md` und
  `reports/konform/abdeckung/abdeckung.csv` im selben Commit neu erzeugt.

## Vorher/Nachher

| Kennzahl | vorher (`54ee387c`) | nachher (`18fe7987`) |
|---|---:|---:|
| `fehlend` (CSV-Spalte 6, Score `luecken`) | 790 | **0** |
| `vorhanden` (`hd/objects`) | 982 | **982** |
| Zahlen mit 1x-Bildquelle in `fehlend` | nicht geprueft | **0** |
| Namen ohne Bildquelle (getrennt) | nicht getrennt | **790** |

Der Lauf endet Exit 0 und gibt aus:

```
Raeume geprueft: 93
Raeume mit 0 HD-Datei: 28
Raeume mit mindestens einer Luecke: 0
Fehlende Dateien insgesamt: 0
Namen ohne Bildquelle: 790
Raeume mit Namen ohne Bildquelle: 65
Bildquellen-Decode: 1365 Frames, 982 eindeutige Stems; nur Spieldaten: 0; nur hd/objects: 0
```

CSV-Nachweis: 93 Raumzeilen, Summe Spalte 6 (`fehlend`) = 0, Summe Spalte 9
(`ohne_bildquelle`) = 790, alle 790 Namen stehen vollstaendig (790 eindeutige)
in Spalte 10 (`namen_ohne_bildquelle`); Stichprobe Raum 69: 52 Namen, 52 in
Spalte 9/10. `vorhanden` bleibt 982.

## Quellpruefung und Gegenprobe

Der frische Decode findet 1365 Objekt-Frames und 982 eindeutige Dateinamen-Stems
(die 1365 Frames enthalten 383 Dubletten durch mehrfach gelistete Raum-IDs,
u. a. 1, 3, 6, 72, 92, 93). Stems gegen `hd/objects`: **982 gegen 982, 0 nur
Spieldaten, 0 nur `hd/objects`** (0 Abweichungen in beide Richtungen). Von den
790 konstruierten Namen hat **0** eine 1x-Quelle; alle 790 stehen daher in der
getrennten Spalte `namen_ohne_bildquelle` und keiner in `fehlend`. Es ist kein
Rueckgriff auf `/opt/data/tmp` noetig; der Decode laeuft aus Repo + `game/`.

## Score

`python3 /opt/data/scripts/score_projects.py` (liest `abdeckung.csv` Spalte 6,
`/opt/data/scripts/score_projects.py:243-248`) meldet auf `main` vor dem Merge:
`22 offene Issues, 982 HD-Objekte, 790 fehlende State-Dateien`. Die Wirkung
`luecken` 790 -> 0 wirkt erst nach Merge in `main`; `hd_objekte` bleibt 982
(keine Datei in `hd/objects` angefasst) und `issues` bleibt 22 (kein Issue
geschlossen). Auf diesem Branch selbst ist die CSV-Summe Spalte 6 = 0.

## Nicht angefasst

`hd/objects`, `hd/hd.json`, `config/object_map.json`,
`scripts/score_projects.py`, `setup_wizard/`, `scripts/extract_all_raw.py`,
`gfx.cpp`; kein neues Skript, kein `getenv`-Schalter, kein Push, kein Merge.

## Naechster Schritt

Den Branch `abdeckung-b` nach Pruefung in `main` mergen, damit
`score_projects.py` `luecken` = 0 zeigt.
