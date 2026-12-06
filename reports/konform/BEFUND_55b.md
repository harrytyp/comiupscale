# Befund 55b – Verb-Coin hinter dem Inventar (Reproduktion und Messung)

Stand: Geruest (Start). Branch `fix/lane-c55b`, Basis `origin/main` = `085006a1`.
Fortsetzung von `reports/konform/BEFUND_55.md` (Lauf 55a, ohne Fix).

## Issue

GitHub #55, gemeldet 2026-12-06 (Build 221): Der Verb-Coin erscheint hinter dem Inventar statt
davor und ist dadurch nicht bedienbar; Raum 9, laut Melder alle Raeume.

## Ausgangslage aus Lauf 55a

Das Inventarbrett liess sich in mehreren Laeufen oeffnen, der Verb-Coin nie: `drawVerb CALL` = 0,
`drawVerbBitmap:` = 0, `step2.8*` = 0, `FRAMESTATE ... verb=0x0` in allen Frames. Ein Fix auf
dieser Grundlage waere geraten, deshalb kein Fix.

Ursache der fehlenden Reproduktion, im Code belegt: Die FIFO-Kommandos `press`/`hold`/`release`
(`scummvm/fork/engines/scumm/scumm.cpp:3702`–`3723`) setzen ueber `_jevHoldState` ausschliesslich
`VAR_LEFTBTN_HOLD` (`input.cpp:557`–`590`). Fuer `VAR_RIGHTBTN_HOLD` gibt es kein Kommando, und
COMI oeffnet den Verb-Coin ueber die **rechte** Maustaste. `input.cpp:486`–`498` zeigt die
Semantik: `1` solange gedrueckt, zusaetzlich `| 0x80`, wenn gehalten und nicht geklickt.

## Auftrag (Lauf 55b)

1. Rechtes Button-Halten im Harness nachruesten (`rhold x y`, `rrelease`), env-gated ueber
   `JEV_CMD_FIFO`.
2. Verb-Coin im Lauf oeffnen, einen Frame messen: liegt er im HD-Komposit ueber oder unter dem
   Inventarbrett (Vergleich mit derselben Stelle der 8-Bit-Referenz).
3. Bei belegter Ursache die enge Aenderung (obere Aktoren/Coin nach Step 2.6c erneut komponieren)
   mit Vorher/Nachher-Zahlen; kein Umbau der Brett-Pipeline.

## Messung

(folgt)

## Codepfad

(folgt)

## Urteil

(folgt)

## Grenzen

(folgt)

## Rohdaten

`reports/konform/issue55b/` (Skripte, Logs, Dumps), Sichtseite `reports/sicht/55/`.
