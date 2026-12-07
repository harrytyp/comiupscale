# Befund 55e – Wo landet der Verb-Coin beim Zeichnen?

Stand: 2026-12-07. Lane `comi-b`, Branch `fix/lane-b55e`, Basis `origin/main` `42154e61`.
Fortsetzung von `reports/konform/BEFUND_55d.md`.

## Issue

GitHub #55: Der Verb-Coin erscheint hinter dem Inventar statt davor und ist dadurch nicht
bedienbar; reproduzierbar in Raum 9, laut Melder in allen Raeumen.

## Frage

Wo genau landet der Verb-Coin beim Zeichnen, und welche Stelle setzt ihn unter die
HD-Inventarflaeche beziehungsweise verhindert, dass er ueberhaupt gezeichnet wird?

Teilfragen:
1. Wer ruft `drawVerbBitmap` auf, und in welche Flaeche schreibt es (SD-Screen,
   `_hdVerbSurface`, eigene Surface)?
2. In welcher Reihenfolge laufen im Frame `drawVerbBitmap` -> SD-Frame -> Schritt 2.8
   (`gfx.cpp:5113`)? Wird die Coin-Zeichenflaeche von der HD-Inventarflaeche ueberdeckt,
   oder wird der Coin in dieselbe Flaeche geschrieben und damit mitgeblittet?
3. Warum bleibt `verb` im Messlauf 0, obwohl ein Hotspot mit Verb-Eintrag unter dem Cursor
   liegt?

## Suchliste

- Alle Aufrufer von `drawVerbBitmap` und `drawVerb` (`verbs.cpp`, `gfx.cpp`, `script_v8.cpp`).
- Ziel-Surface je Aufrufer.
- Frame-Reihenfolge um Schritt 2.8 (`gfx.cpp:5113-5121`, Verwerfen `gfx.cpp:5177-5179`).
- Maus-/Prozess-Pfad, der `_verbMouseOver`/`verb` setzt oder den Verb-Zweig abwaehlt.
- Vorhandene Logs `reports/konform/issue55d/` als Gegenprobe.

## Methode

Code-Lesen mit Zeilenbereichen, Gegenprobe an vorhandenen Logs. Nur bei Bedarf ein
Engine-Lauf.

## Beleg-Tabelle

| Frage | Antwort | Beleg (Datei:Zeile / Befehl) |
|---|---|---|
| folgt | folgt | folgt |

## Urteil

folgt (Zeichenreihenfolge-Fehler vs. "Aufruf fehlt"-Fehler).

## Offene Punkte

folgt.
