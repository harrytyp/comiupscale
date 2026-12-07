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

## Methode

Nur Code-Lesen mit Zeilenbereichen und Gegenprobe an den vorhandenen Logs aus
`reports/konform/issue55d/` (nur gelesen). Kein neuer Engine-Lauf noetig; die
Frame-Reihenfolge ist im Code eindeutig. Kein Spielcode geaendert.

## Befund

### Der Coin ist in SCUMM V8 kein `drawVerbBitmap`-Bild, sondern ein Upper-Actor

Der Upstream-Kommentar benennt den Sonderweg direkt:

- `scummvm/fork/engines/scumm/actor.cpp:2554-2563`: `processUpperActors()` zeichnet
  Aktoren mit `_layer < 0`; Kommentar: *"Used in Scumm v8, to allow the verb coin to be
  drawn over the inventory chest."*
- `actor.cpp:2362-2363`: genau diese Aktoren werden aus dem normalen `processActors()`-
  Durchlauf ausgeschlossen.
- `gfx.cpp:666-670`: `processUpperActors()` wird nach `drawBlastObjects()` (Inventartruhe)
  und vor `drawBlastTexts()` aufgerufen; Kommentar dort nennt den CoMI-Verb-Coin.

`drawVerbBitmap` ist damit fuer den gemeldeten Coin **nicht** der Zeichenpfad. Die
Behauptung in `gfx.cpp:2279-2282`, COMI V8 benutze `drawVerbBitmap` fuer das Inventar,
wird durch die Messung 55d widerlegt: dort `INVVERB verb=` = 0 (die Trace-Zeile aus
`verbs.cpp:1279-1282` fuer `saveid`-Verben), aber 1355 Zeilen `INVVERB blast` aus
`object.cpp:1881-1882`. Das Inventar laeuft ueber Blast-Objekte, nicht ueber Verben.

### Aufrufer und Ziel von `drawVerbBitmap` (unabhaengig vom Coin)

`drawVerbBitmap` wird nur aus `drawVerb` gerufen:

- `verbs.cpp:1092-1094` (`ScummEngine_v7::drawVerb`, gilt fuer COMI V8) und
  `verbs.cpp:1184-1186` (`ScummEngine::drawVerb`), jeweils nur bei
  `type == kImageVerbType`.
- `drawVerb` wird pro Frame von `redrawVerbs()` (`verbs.cpp:522-541`) fuer alle Slots
  gerufen; der V7/V8-Aufruf steht in `ScummEngine_v7::scummLoop_handleDrawing()`
  (`scumm.cpp:4948-4954`), das im Hauptloop vor `drawDirtyScreenParts()` laeuft
  (`scumm.cpp:4149` bzw. `:4166`). Weitere Aufrufer sind Hover (`verbs.cpp:1038/1043`),
  `killVerb` (`verbs.cpp:1458`) und Save/Load-Pfade (z.B. `scumm.cpp:4425`, `:4497`).

Ziel-Surface in `drawVerbBitmap` (`verbs.cpp:1270-1433`):

- Grosses HD-Objekt (`isLarge`, >90% HD-Canvas): Kopie nach `_hdVerbSurface`
  (`verbs.cpp:1316-1321`) und **frueher `return`** (`verbs.cpp:1337`). Es wird dann
  nichts in den SD-Screen gezeichnet; das Overlay kommt in Schritt 2.8.
- Kleines HD-Objekt (Inventaritem): Rect wird gesetzt, HD-Surface verworfen, dann
  Fallthrough in den normalen SD-Zeichenweg (`verbs.cpp:1340-1365`).
- Kein/kein passendes HD-Objekt oder Fallback: `_gdi->drawBitmap(...)` auf die Virt-Screen
  aus `findVirtScreen(y)` (`verbs.cpp:1369-1370`, `:1417-1419`).

### Frame-Reihenfolge und die ueberdeckende Stelle

Reihenfolge pro Frame:

1. `redrawVerbs()` -> `drawVerb` -> ggf. `drawVerbBitmap` (`scumm.cpp:4149`, `:4953`;
   `verbs.cpp:522-541`, `:1075-1094`).
2. `drawDirtyScreenParts()` (`scumm.cpp:4166`). Darin im V6/V8-Override:
   `drawBlastObjects()` (Inventartruhe) -> `processUpperActors()` (Coin als 8-Bit) ->
   `drawBlastTexts()` (`gfx.cpp:665-672`).
3. `ScummEngine::drawDirtyScreenParts()` -> `renderHDComposite()` (`gfx.cpp:566-614`).
   Die HD-Komposition baut neu auf:
   - Step 2.6: HD-Kostueme, inkl. `_layer < 0` (keine Ausnahme; Sortierschluessel
     `y - layer*2000`, `gfx.cpp:4084/4103/4120`, Sortierung `:4155-4164`,
     Zeichnen `:4169-4170`).
   - Step 2.6b: 8-Bit-UI erneut ueber die HD-Kostueme (`gfx.cpp:4894-5012`).
   - Step 2.6c: **HD-Inventarbrett deckend** ueber das Komposit (`gfx.cpp:5014-5045`).
   - Step 2.6d: Inventaritems erneut ueber das Brett (`gfx.cpp:5046-5071`).
   - Step 2.8/2.8b: `_hdVerbSurface` bzw. kleine HD-Verb-Items (`gfx.cpp:5113-5170`).
4. `gfx.cpp:5177-5179`: `_hdVerbSurface` wird am Frame-Ende verworfen.

Damit ist die ueberdeckende Stelle **Step 2.6c**, `gfx.cpp:5020-5041`: Das Brett wird
nach Step 2.6 (HD-Coin als Kostuem) und nach Step 2.6b (Coin als 8-Bit-Anteil) deckend in
`_hdComposite` geschrieben. Der Coin wird also nicht in dieselbe Flaeche wie das Brett
gezeichnet und mitgeblittet, sondern sein HD-/8-Bit-Beitrag liegt bereits im Komposit und
wird von der spaeteren Brett-Schleife ueberschrieben.

Gegenprobe: Waere der Coin ein `drawVerbBitmap`-Bild mit HD-Asset, laege er in 2.8
(`_hdVerbSurface`) bzw. 2.8b (kleine Items) **nach** dem Brett und waere nicht verdeckt.
Die gemeldete Verdeckung passt daher nur auf den 8-Bit-/Kostuem-Anteil, nicht auf den
`_hdVerbSurface`-Pfad.

### Warum `verb` im Messlauf 0 bleibt

Die FRAMESTATE-Zeile loggt **keine Verb-ID**, sondern die Groesse von `_hdVerbSurface`:

- `gfx.cpp:2056-2059`: `verb=%dx%d` mit `_hdVerbSurface.w`, `_hdVerbSurface.h`.

`verb=0x0` heisst daher nur: Es wurde keine grosse HD-Verb-Textur nach `_hdVerbSurface`
gestellt. Es ist keine Aussage darueber, ob unter dem Cursor ein Objekt mit
Antwort-Verben liegt.

Zusaetzlich sind die Hotspot-Eintraege 6/7/8 aus `hotspots_summary.txt` Antwort-Verben
der Objekt-Ressource, keine aktiven `VerbSlot`s. `findVerbAtPos()` durchsucht nur
`_verbs[]` mit `curmode == 1`, `verbid != 0`, `saveid == 0` und Rect-Treffer
(`verbs.cpp:1049-1069`). Nur solche Slots fuehren ueber `checkExecVerbs()`
(`verbs.cpp:704-712`) in den Verb-Zweig. Ein Objekt-Hotspot mit OBCD-Antwort 6/7/8
erzeugt keinen aktiven `VerbSlot` und damit keinen `drawVerb`/`drawVerbBitmap`-Aufruf.

Eine konkrete Maus-/Prozess-Bedingung, die einen **echten** Coin unterdrueckt, wurde
nicht gefunden: Der Coin ist gar nicht Teil dieses Messpfads. Die Messung konnte den
Coin daher strukturell nicht sehen.

## Beleg-Tabelle

| Frage | Antwort | Beleg (Datei:Zeile / Befehl) |
|---|---|---|
| Was ist der V8-Verb-Coin? | Actor mit `_layer < 0`, gezeichnet von `processUpperActors()` nach der Inventartruhe | `actor.cpp:2554-2563`, `actor.cpp:2362-2363`, `gfx.cpp:666-670` |
| Wer ruft `drawVerbBitmap`? | Nur `drawVerb` bei `kImageVerbType`; pro Frame ueber `redrawVerbs()` aus `scummLoop_handleDrawing()` | `verbs.cpp:1092-1094`, `verbs.cpp:1184-1186`, `verbs.cpp:522-541`, `scumm.cpp:4948-4954` |
| Wohin schreibt `drawVerbBitmap`? | Gross: `_hdVerbSurface` + Return; klein: Fallthrough in SD-Virt-Screen; sonst `_gdi->drawBitmap` auf `findVirtScreen(y)` | `verbs.cpp:1316-1321`, `:1337`, `:1340-1365`, `:1369-1419` |
| Reihenfolge im Frame | `drawVerbBitmap`/`redrawVerbs` -> `drawDirtyScreenParts` (Upper-Actor) -> `renderHDComposite` (2.6, 2.6b, 2.6c, 2.6d, 2.8) | `scumm.cpp:4149`, `:4166`; `gfx.cpp:650-676`, `:614`, `:4894-5170` |
| Was verdeckt den Coin? | Step 2.6c schreibt das HD-Brett deckend ueber das Komposit, nach Step 2.6/2.6b und vor 2.8/2.8b | `gfx.cpp:5014-5045`, `gfx.cpp:4894-5012`, `gfx.cpp:5113-5170` |
| Warum `verb=0`? | `verb` ist `_hdVerbSurface.w/h`, nicht die Verb-ID; ohne grosse Verb-Textur bleibt es `0x0` | `gfx.cpp:2056-2059` |
| Warum kein `drawVerbBitmap` trotz Hotspot-Verben? | Objekt-Antwortverben 6/7/8 sind keine aktiven `VerbSlot`s; `findVerbAtPos` prueft nur aktive Slots | `verbs.cpp:1049-1069`, `:704-712`; Objektspur `object.cpp:1881-1882` |
| Ist `drawVerbBitmap` der Inventarpfad? | Nein: `INVVERB verb=` = 0, dagegen 1355 `INVVERB blast`-Zeilen | `grep -ac 'INVVERB verb=' reports/konform/issue55d/vorher_hd_state.log` = 0; `grep -ac 'INVVERB blast' ...` = 1355 |
| Wurde der Coin in 55d gezeichnet? | Nein; `drawVerb CALL`=0, `drawVerbBitmap CALL`=0, `step2.8`=0. Das ist aber kein Nachweis ueber die Coin-Reihenfolge, weil der Coin-Actor nicht getriggert wurde | `grep -ac 'drawVerb CALL' ...` = 0; `grep -ac 'drawVerbBitmap CALL' ...` = 0; `grep -ac 'step2.8 verb-overlay' ...` = 0 |

## Urteil

**#55 ist ein Zeichenreihenfolge-Fehler, kein generelles "Aufruf fehlt".**

Der Coin wird als V8-Upper-Actor bzw. als dessen 8-Bit-Anteil gezeichnet und danach von
Step 2.6c (`gfx.cpp:5020-5041`) mit dem HD-Inventarbrett deckend ueberschrieben. Die
Reihenfolge 2.6/2.6b -> 2.6c spiegelt die 8-Bit-Reihenfolge `drawBlastObjects()` ->
`processUpperActors()` (`gfx.cpp:665-670`) nicht: Das Brett wird im HD-Komposit nach den
Upper-Actors gezeichnet.

Der 55d-Messlauf zeigt dagegen einen "Aufruf fehlt"-Zustand fuer den **Verb-System-Pfad**
(`drawVerb`/`drawVerbBitmap` = 0), weil dort kein aktiver `VerbSlot` getriggert wurde und
`verb` nur die `_hdVerbSurface`-Groesse war. Das ist ein Messartefakt, nicht die Ursache
von #55.

## Offene Punkte

- Die Identifikation "Coin = Actor mit `_layer < 0`" stuetzt sich auf die Upstream-
  Kommentare `actor.cpp:2554` und `gfx.cpp:666-669`; ein direkter `_layer`-Wert des
  Coin-Actors wurde in 55d nicht geloggt (kein Layer-Trace, kein neuer Lauf).
- Warum der Harness in 55d den Coin trotz gehaltener linker Taste nicht erzeugte, ist
  nicht abschliessend geklaert. Belegt ist nur: Es lief kein `drawVerb`/`drawVerbBitmap`,
  und der Logwert `verb` war nicht die Verb-ID. Ein neuer Lauf zur Coin-Ausloesung war
  im Zeitbudget nicht noetig fuer die Reihenfolge-Antwort.
- Nicht gemessen: Pixel-Vorher/Nachher am Coin selbst. Ein Fix (z.B. Upper-Actor-Kostueme
  nach 2.6c/2.6d erneut komponieren) wurde deshalb nicht umgesetzt.
