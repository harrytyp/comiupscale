# Befund 55f – Den Verb-Coin wirklich ausloesen (Ausloesekette belegen)

Stand: 2026-12-07. Lane `comi-b`, Branch `fix/lane-b55f`, Basis `origin/main` `89610bd0`.
Fortsetzung von `reports/konform/BEFUND_55e.md` und den Laeufen 55b/55c/55d.

## Issue

GitHub #55: Der Verb-Coin erscheint hinter dem Inventar statt davor und ist dadurch nicht
bedienbar; reproduzierbar in Raum 9, laut Melder in allen Raeumen.

## Frage

Welche Bedingung erzeugt den V8-Verb-Coin (Actor mit `_layer < 0`), und welche Eingabe bzw.
welcher Spielzustand ist noetig, damit er tatsaechlich gezeichnet wird?

Teilfragen:

1. Wer erzeugt den Coin-Actor (Actor-Nummer, `putActor`/`_layer`-Zuweisung, Kostuemnummer)?
   Vollstaendige Kette bis zur Skript-/Engine-Stelle, die `_layer` negativ setzt.
2. Welche Bedingung muss dafuer gelten (Spielmodus, `VAR_*`, `_userState`, Timer, Raum,
   offenes/geschlossenes Inventar)? Konkrete Abfrage, keine Vermutung.
3. Warum erzeugte der 55d-Harness ihn nicht? Vergleich der Harness-Eingaben mit der
   Bedingung aus (2), fehlende Eingabe bzw. fehlender Zustand.

## Bekannter Stand (nicht neu messen)

- Der Coin ist in V8 ein Actor mit `_layer < 0`; `processUpperActors()` zeichnet ihn
  (`actor.cpp:2554-2563`, Aufruf `gfx.cpp:662-670`), `processActors()` schliesst ihn aus
  (`actor.cpp:2362-2363`).
- `_layer` wird nur ueber den Skript-Opcode `SO_ACTOR_DEPTH` gesetzt (`script_v8.cpp:929`,
  `script_v6.cpp:2369`).
- `drawVerbBitmap`/`_hdVerbSurface` ist nicht der Coin-Pfad; `verb=` im FRAMESTATE-Log ist
  nur die Groesse dieser Surface (`gfx.cpp:2056-2059`).

## Suchliste

1. `SO_ACTOR_DEPTH` in `script_v8.cpp`, `script_v6.cpp`; Opcode-Nummer/Desc.
2. Skript, das `_layer` negativ setzt: `VAR_VERB_SCRIPT` (`vars.cpp:438`, COMI = 32),
   `runInputScript()` (`script.cpp:1534-1580`), `checkExecVerbs()` (`verbs.cpp`).
3. Spielskripte: `run/dumps/script-*.dmp` bzw. neuer `dump_scripts=true`-Lauf fuer Skript 32
   und die Verb-/Coin-Skripte; Actor-Nummer, Kostuem, `putActor`, `SO_ACTOR_DEPTH`.
4. Bedingung: rechte/linke Taste (`VAR_RIGHTBTN_HOLD`/`VAR_LEFTBTN_HOLD`), `VAR_*`-Abfragen,
   `_userState`/`_userPut`, Raum, Inventarstatus.
5. 55d-Harness: `reports/konform/issue55d/run_55d.sh` (linke Taste bei offenem Brett,
   rechter Klick nur zum Oeffnen) gegen die gefundene Bedingung.

## Methode

Code-Lesen (Zeilenbereiche) plus, falls die Kette belegt ist, eine Engine-Messung in Raum 9
mit Dump vor/nach dem Coin. Kein Fix. Spielcode nur bei Bedarf env-gated Sonde (Standard aus).

## Befund

(folgt)

## Beleg-Tabelle

(folgt)

## Urteil

(folgt)

## Offene Punkte

(folgt)
