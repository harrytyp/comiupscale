# Auftrag: Issue #55 - Verb coin verdeckt durch das Inventar (Lauf 55a)

Lane: `/opt/data/worktrees/comi-c`, Branch `fix/lane-c55a` (von `origin/main` 79e7259e).
ScummVM-Fork mit HD-Remake von COMI.
Ein Ziel: Belegen, in welcher Reihenfolge Verb-Coin und Inventar im HD-Pfad gezeichnet
werden, und die Z-Ordnung so korrigieren, dass der Verb-Coin vor dem Inventar liegt.

## Issue (GitHub #55, 2026-12-06)

Verb coin is hidden behind the inventory. The verb coin interface appears behind the
inventory instead of in front of it, so it can't be used. Tested with build 221, Room 9,
apparently all rooms.

## Messung

Raum 9, Inventar offen (`inv`-Kommando der FIFO), dann Verb-Coin oeffnen (`rclick`).
Trace der Zeichenreihenfolge: `INVBOARD`-Traces, `gfx.cpp` ~3429/3818/3950/5015,
Costume-/Overlay-Pfad. Pro Frame zaehlen, ob Verb-Coin-Compose oder Inventar-Compose
zuerst laeuft; Pixelbeleg im Bereich des Inventarbretts (Verb-Coin-Pixel vs. Brett).

## Ursache

Codestelle nennen, die das Inventar ueber den Verb-Coin komponiert (Datei:Zeile),
und wodurch der Verb-Coin verdeckt wird. `actor.cpp:2554` beschreibt den 8-Bit-Weg
("to allow the verb coin to be drawn over the inventory").

## Fix

Nur mit belegter Ursache: Guard oder Reihenfolge-Aenderung, keine Umbauten.
Vorher/Nachher mit derselben Messung, beschriftetes NEAREST-Zoom-Bild
VORHER/NACHHER nach `reports/konform/issue55/`.

## Ergebnis

Befund `reports/konform/BEFUND_55.md`, Logs/Bilder `reports/konform/issue55/`.
Keine Assets tauschen, nichts loeschen, Produktionspack nicht anfassen.
Keine Zahl in die Commit-Nachricht, die ein Nachpruefer nicht nachrechnen kann.
