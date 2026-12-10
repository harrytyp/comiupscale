# Befund #65e – HD-Komposit vor GUI/8-Bit statt Sperre (Reihenfolge-Hypothese)

Lane `/opt/data/worktrees/comi-c`, Branch `fix/lane-c65e`
(Basis `origin/main` `7789b09f`, Gatter aus `6dda1b39` enthalten).
Dieser Befund wird frueh angelegt (Schritt 1) und nach der Messung
um Ergebnis/Zahlen ergaenzt. Kein Push, kein Merge.

## Schritt 1 – Reihenfolge in `drawDirtyScreenParts` (Beleg, Zeilennummern vor der Aenderung)

Datei `scummvm/fork/engines/scumm/gfx.cpp`, Funktion
`ScummEngine::drawDirtyScreenParts()` ab `:566`:

- `:581` `updateDirtyScreen(kVerbVirtScreen)` – 8-Bit-Anteil Verb
- `:584` `updateDirtyScreen(kTextVirtScreen)` – 8-Bit-Anteil Text
- `:587-593` Spielbereich: bei Kamerabewegung
  `drawStripToScreen(vs, 0, vs->w, 0, vs->h)` (`:589`), sonst
  `updateDirtyScreen(kMainVirtScreen)` (`:592`)
- `:599` HD-Gatter (Fix `6dda1b39`):
  `if (_hdScale > 1 && _hdBackgroundSurface.getPixels() && !_mainMenuIsActive && !_comiQuitMenuIsOpen)`
- `:617` `renderHDComposite()` – danach Cursor-Neuzeichnen `:620-623`

8-Bit-Praesentationspfad: `updateDirtyScreen` (`:693`) ruft
`drawStripToScreen` (`:754`), die am Ende mit
`_system->copyRectToScreen(src, pitch, x, y, width, height)` (`:933`)
in den System-/Praesentationspuffer schreibt.

HD-Kompositpfad: `renderHDComposite()` (`:2053`) baut `_hdComposite`
(Schritt 1 HD-Hintergrund `:2425ff`, Schritt 2 8-Bit-Vordergrund aus dem
Main-VirtScreen gegen die saubere Vorlage `:2649ff`, d.h. die GUI liegt
bereits als VirtScreen-Inhalt im Komposit) und kopiert den ganzen Buffer
mit `_system->copyRectToScreen(_hdComposite.getPixels(), ...)`
(`:5561`) ueber den 8-Bit-Anteil. Fallback ohne Komposit: System ist
per `initSize(bg.w, bg.h)` auf HD-Aufloesung gestellt
(`scummvm/fork/engines/scumm/scumm.cpp:1061`), die 8-Bit-Streifen werden
aber unskaliert (640x480-Koordinaten) in diesen 2560x1920-Puffer kopiert
(`:933`) – das ist der in `BEFUND_65d.md` gemessene eingefrorene Frame:
Prompt wird logisch betreten, aber nicht skaliert praesentiert
(Promptfarbe 2 px statt 20008 px im Archiv).

Umgekehrt (Archiv `archive/sicht65-vor-fix/hd.png`, vor dem Gatter):
Prompt sichtbar (20008 px), aber HD-Objekte (Schritt 2.5 `:2936`ff /
2.6 `:3993`ff im Komposit, nach Schritt 2) liegen ueber der
Menueflaeche – das gemeldete Symptom.

## Schritt 2 – Geplanter Umbau

Env-gated `HD_COMPOSITE_FIRST=1`: `renderHDComposite()` **vor**
`:581-593` (Verb/Text/Main-Strips) ausfuehren und dabei das
Menue/Prompt-Gatter (`:599`) fuer diesen Pfad entfernen, damit der
Frame im Menue/Prompt weiter komponiert/skaliert praesentiert wird.
Ohne Env bleibt der bisherige Pfad unveraendert (inkl. Gatter).

Ergebnis/Zahlen/Urteil: folgt nach Bau + Messung
(`run_rapid65.py hd 288`, Erfolgskriterium Promptfarbe >15000 px bei
Menueflaeche >300000 px, plus Gegenprobe Kanone ueber Menueflaeche).
