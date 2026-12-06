# Auftrag: Issue #55 – Verb-Coin liegt hinter dem Inventar (Lauf 55b)

Lane: `/opt/data/worktrees/comi-c`, Branch `fix/lane-c55b` (neu von `origin/main` = `085006a1`).
ScummVM-Fork mit HD-Remake von COMI. Du bist einer von mehreren Agenten: nur im Lane-Verzeichnis
arbeiten, auf dem Lane-Branch committen, nicht pushen, nicht mergen, kein Issue-Kommentar.

## Issue (GitHub #55, Melder 2026-12-06, Build 221)

"Verb coin is hidden behind the inventory. The verb coin interface appears behind the inventory
instead of in front of it, so it can't be used. Room 9, apparently all rooms."

## Ausgangslage (gemessen, nicht wiederholen)

`reports/konform/BEFUND_55.md` (auf main, Lauf 55a): Das Inventarbrett liess sich in mehreren
Laeufen oeffnen, der **Verb-Coin nie** – `drawVerb CALL` = 0, `drawVerbBitmap:` = 0, `step2.8*` = 0,
`FRAMESTATE ... verb=0x0` in allen Frames. Ein Fix auf dieser Grundlage waere geraten, deshalb
kein Fix.

Ursache der fehlenden Reproduktion, im Code belegt: Die FIFO-Kommandos `press`/`hold`/`release`
(`scumm.cpp:3702`–`3723`) setzen ueber `_jevHoldState` ausschliesslich `VAR_LEFTBTN_HOLD`
(`input.cpp:557`–`590`). Fuer `VAR_RIGHTBTN_HOLD` gibt es kein Kommando, und COMI oeffnet den
Verb-Coin ueber die **rechte** Maustaste. `input.cpp:486`–`498` zeigt die Semantik: `1` solange
gedrueckt, zusaetzlich `| 0x80`, wenn gehalten und nicht geklickt.

## Ein Ziel

Rechtes Button-Halten im Harness nachruesten, damit der Verb-Coin im Lauf wirklich erscheint, und
dann **einen** Frame messen: liegt der Verb-Coin im HD-Komposit ueber oder unter dem Inventarbrett?

## Vorgehen

1. Minute 0–6: Branch anlegen, `reports/konform/issue55b/` anlegen, `reports/konform/BEFUND_55b.md`
   mit dieser Ausgangslage, Briefing-Kopie dazu, **Geruest-Commit**. Damit ist die Arbeit gesichert.
2. Harness (klein, env-gated, kein Spielverhalten ausserhalb des Harness): zwei Kommandos analog zu
   `press`/`release`, die `_rightBtnPressed` unten halten und `VAR_RIGHTBTN_HOLD` auf `1 | 0x80`
   setzen (Muster: `scumm.cpp:3702` ff. und `input.cpp:557` ff.). Namen frei, z. B. `rhold x y` und
   `rrelease`. Nur wirksam, wenn `JEV_CMD_FIFO` gesetzt ist.
   Build: `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-c/scummvm/fork/build-x11`
3. Lauf wie 55a run6: Slot 99, Raum 9, `HD_STATE_LOG=1 HD_TRACE_INVBOARD=1 HD_TRACE_INVVERBS=1
   HD_TRACE_INVKEY=1 HD_TRACE_DRAW=1 HD_CAPTURE_INV=1 HD_CAPTURE_ROOM=9 HD_CAPTURE_FRAME=1`.
   Inventar per `rclick` (nicht `inv`, solange `VAR_INVENTORY_SCRIPT == 0`: Logzeile
   `JEV HARNESS: INVENTORY 1 invScript=0`), dann `rhold <x> <y>` auf einen Hotspot (`findobj x y`
   zeigt vorher, was dort liegt), 8–15 Frames halten, optional `rrelease`, `dump`.
4. Messung in `/opt/data/local/comi-hd-repo/venv/bin/python` (PIL/numpy): Coin-Rechteck im
   HD-Komposit gegen dieselbe Stelle der 8-Bit-Referenz im selben Frame; zusaetzlich zaehlen, wie
   oft `drawVerb CALL`, `step2.8 verb-overlay` und `processUpperActors`/Verb-Actor-Zeilen im Log
   vorkommen. Jede Zahl mit dem Befehl, der sie erzeugt.
5. Urteil: 8-Bit zeichnet den Coin ueber das Brett (`actor.cpp:2554`–`2556`, `processUpperActors`
   nach `drawBlastObjects`), das HD-Komposit kopiert die 8-Bit-UI in Step 2.6b (`gfx.cpp:~5008`)
   und legt das HD-Brett in 2.6c danach deckend darueber. Wenn der Coin im 8-Bit sichtbar und im
   HD verdeckt ist, ist das die Ursache; dann die enge Aenderung (Coin/obere Aktoren nach 2.6c
   erneut komponieren) mit Vorher/Nachher-Zahlen. Kein Umbau der Brett-Pipeline.
6. Sichtseite `reports/sicht/55/`: `8bit.png`, `hd.png`, `diff.png`, `meta.json` nach Muster von
   `reports/sicht/53/meta.json` (issue, title, room, stand, findings, **genau eine** Frage mit drei
   Optionen), dann
   `venv/bin/python /opt/data/projects/comi-hd/autopilot/sicht_html.py reports/sicht/55`.
7. Befund fertigstellen: Messung, Codepfad mit Datei:Zeile, Urteil, Grenzen. Ein negatives Ergebnis
   ("Coin laesst sich weiter nicht oeffnen, letzte Logzeile X") ist ein vollwertiges Ergebnis.

## Ergebnis

`reports/konform/BEFUND_55b.md`, `reports/konform/issue55b/` (Skripte, Logs, Dumps),
`reports/sicht/55/` mit `index.html`. Commits: Geruest nach spaetestens 6 Minuten, Messung danach.
Wenn die Messung nach 20 Minuten nicht steht: Geruest behalten und im Befund schreiben, woran es lag.

## Randbedingungen

- Nur ein ScummVM gleichzeitig: vorher `pgrep -x scummvm` muss leer sein, `DISPLAY=:99 xdpyinfo`
  muss antworten. Stummer Ausstieg (rc=0 ohne Ausgabe) heisst fast immer: kein Display.
- Nichts loeschen; alte Dumps/Logs nach `archive_<ts>/` verschieben.
- Produktionspack `/opt/data/local/comi-hd-repo/hd/` und `release/linux/saves` nicht anfassen,
  `/opt/data/local/comi-hd-repo` nicht bearbeiten, keine Assets tauschen.
- Zwischendateien nur im Lane-Verzeichnis, nie in `/tmp`.
- `scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat` ist fremd geaendert: nicht committen, nicht
  zuruecksetzen.
- Commit mit `git -c user.name=harrytyp -c user.email=125975248+harrytyp@users.noreply.github.com`.
- Keine Zahl in Commit-Nachricht oder Befund, die nicht mit dem genannten Befehl nachrechenbar ist.
  Stichprobe unter 3 Aufnahmen als "nicht gemessen" kennzeichnen.
- Zeitbudget 25 Minuten, ein Ziel, frueher Commit.
