# Befund Issue #30 – Inventar oeffnet sich waehrend der Aufnahme

Stand: erster Teilbefund (Vorab-Commit), kontrollierter Lauf (c) folgt.

## Wichtige Korrektur an der bisherigen Messung

Die Zahl `inv=0` aus dem vorigen Lauf ist **kein Beleg fuer ein geschlossenes
Inventar**. Das Feld `inv` in `FRAMESTATE` wird in
`scummvm/fork/engines/scumm/gfx.cpp:1796-1799` aus
`_hdVerbSurface.w > 0` gebildet, also aus der Breite der HD-Verbflaeche, nicht
aus dem Inventarzustand:

```cpp
fprintf(hdStateFile, "FRAMESTATE t=%u mx=%d my=%d userPut=%d inv=%d verb=%dx%d\n",
        g_system->getMillis(),
        _mouse.x, _mouse.y, (int)_userPut, _hdVerbSurface.w > 0 ? 1 : 0,
        _hdVerbSurface.w, _hdVerbSurface.h);
```

Der tatsaechliche Inventarschalter ist `_hdInventoryOpen`
(`scummvm/fork/engines/scumm/scumm.h:703`), gesetzt in
`scummvm/fork/engines/scumm/gfx.cpp:3138` (Inventarobjekt 114 sichtbar) und
`scummvm/fork/engines/scumm/gfx.cpp:4478` (Inventarbrett komponiert).

## Belege aus den vorhandenen Rohdaten (nicht geloescht)

- `reports/konform/issue30/run_a/hd_state.log`: 576 Zeilen `FRAMESTATE`,
  davon 0 mit `inv=1` – aber das ist die Verbflaeche.
- In derselben Datei steht der echte Inventarzustand:
  - 17x `step2.6c inv-board` (Quelle `gfx.cpp:4478`), erstmals Zeile 633
    (`F=90`).
  - 28x `INVOBJ` (Quelle `gfx.cpp:3137-3141`), erstmals Zeile 731 (`F=113`).
- `run_a.sh` setzt **kein** `HD_SCROLL_TEST`; der Lauf benutzte
  `HD_LOAD_SLOT=99` (schlug fehl, Raum 87) und danach den FIFO-Befehl
  `room 44`. Laut `run_a/hd_state.log` folgen die Raumwechsel
  `F=79 room 44`, `F=87 room 14`, und ab `F=90` wird das Inventarbrett
  komponiert.

Damit ist die bisherige Aussage "(a) Raumwechsel oeffnet das Inventar nicht,
weil inv=0" nicht haltbar. Ob der kontrollierte Kamera-Lauf (c) das Inventar
oeffnet, wird im naechsten Schritt ohne Frame-Dumps gemessen.

## Offen

- Kontrollierter Lauf Raum 44 mit `HD_SCROLL_TEST=1`, `HD_EXIT_AFTER=120`,
  ohne `HD_DUMP_SEQ`/`HD_DUMP_STEPS`; Zaehlung des echten
  `_hdInventoryOpen`.
- Codepfad von `HD_SCROLL_TEST` (nur Kamera, kein Maus-/Klick-/Tastenpfad).
