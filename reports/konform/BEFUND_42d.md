# BEFUND_42d – Issue #42: Vorschau-/Spielstand-Seite im Buchmenü

Stand: 2026-12-05, Lane `comi-b`, Branch `fix/lane-b42c` (von `origin/main` = `95268762`).
Kein Fix angewandt. Die Vorschau-Seite selbst wurde **nicht reproduziert**; was
gemessen wurde und was nicht, steht unten getrennt.

## 1. Repro-Status

- Repro-Weg 1 (`--boot-param=92`, FIFO): Buchmenü (Optionen-Seite) erscheint,
  aber ein synthetischer `gclick` auf den ersten Table-of-Contents-Eintrag
  (`476,164`, Zeile „Save Game“) verlässt die Optionen-Seite nicht.
  `findObject(476,164) = 0`; die Einträge 1379–1382 sind untouchable
  Hintergrundobjekte, die der Buch-Skriptpfad selbst auswertet.
- Repro-Weg 2 (`--boot-param=9` + F1 per XTest, dann FIFO-Klick):
  F1 öffnet Raum 92 korrekt (obj=1373…1400, Einträge y=152/192/232/272).
  Der Klick `476,164` ändert die Seite trotzdem nicht.
  Aufnahme: 19 Frame-Paare (`r00000..r00018`), alle 8-Bit-Frames bleiben die
  Optionen-Seite (`NCC` gegen den erwarteten Melder-Screenshot `3b3b8f82`
  0.77–0.80; gegen den kaputten Screenshot `fe777177` −0.19).
- Damit ist die **Vorschau-Seite mit den Spielstand-Thumbnails in dieser Lane
  nicht aufgenommen**. Ein Raumkontext-Fehler im Sinne des Melders ist damit
  nicht ausgeschlossen; die reine `boot-param=92`-Aufnahme ist es aber auch
  nicht (F1-Lauf über Raum 9 verhält sich gleich).

Bilder/Logs: `reports/konform/issue42/issue42d/` (u.a. `corrupted_fe777177.img`,
`expected_3b3b8f82.img`, `corrupted_menu_640.png`, `expected_menu_640.png`,
`run_f1.log`, `messung42d.txt`). Die heruntergeladenen Melder-Anhänge sind
`fe777177` (kaputt) und `3b3b8f82` (erwartetes Buchmenü).

## 2. Betroffenes Rechteck

**Nicht gemessen.** Es liegt kein Frame der Vorschau-Seite aus dieser Lane vor.
Deshalb kann kein Vorschau-Rechteck gegen die 8-Bit-Referenz angegeben werden.

Was gemessen ist: Der kaputte Screenshot ist **keine** bloß gestörte
Optionen-/Buchseite des aktuellen Builds. Auf 640x480 (Graustufen, LANCZOS):

| Vergleich | NCC | Grad-NCC | MAD |
|---|---:|---:|---:|
| kaputt `fe777177` vs erwartet `3b3b8f82` | **−0.1819** | **−0.0086** | 76.50 |
| kaputt vs Hintergrund `0092_saveload` | −0.2429 | – | 81.36 |
| kaputt vs 8-Bit-Frame `r00018` | −0.1862 | – | 77.74 |
| erwartet vs 8-Bit-Frame `r00018` | 0.7720 | – | 11.98 |

Die negativen NCC-Werte und der praktisch verschwindende Gradienten-NCC zeigen:
Der kaputte Screenshot ist ein **anderer Seitenzustand** mit anderer Helligkeits-
und Kantenstruktur (Mittelwert RGB 128/66/31 gegen 192/132/45 beim erwarteten
Menü), nicht die gemessene Optionen-Seite mit einer einzelnen kaputten Ebene.

## 3. Messzahlen pro Ebene

**Nicht gemessen.** Ohne Frame der Vorschau-Seite gibt es keine Stufendumps.

| Ebene | Mittel/Median-Abweichung | Pixel > 40 | Rechteck |
|---|---:|---:|---|
| background | nicht gemessen | nicht gemessen | – |
| objects | nicht gemessen | nicht gemessen | – |
| costumes | nicht gemessen | nicht gemessen | – |
| blast | nicht gemessen | nicht gemessen | – |
| font | nicht gemessen | nicht gemessen | – |
| cursor | nicht gemessen | nicht gemessen | – |

## 4. Kandidaten (Codebezug, keine Blind-Reverts)

- **`2b546b8a` fix(#50)** – ändert `loadState`
  (`scummvm/fork/engines/scumm/saveload.cpp:862-869`: `_fullRedraw = true`,
  `_hdForceRoomRefresh = true`), `scummvm/fork/engines/scumm/gfx.cpp:2864`
  (Flag-Prüfung im HD-Raumwechselblock) und `scumm.h:645`.
  Die Vorschau-Zeichnung selbst liegt in `stampScreenShot`
  (`saveload.cpp:350-428`) und `fetchInternalSaveStateThumbnail`
  (`saveload.cpp:457-500`). Diese Pfade werden von #50 **nicht berührt**;
  `loadState` wird beim Öffnen der Vorschau-Seite nicht aufgerufen.
  → berührt `saveload.cpp`, aber nicht den Vorschau-Zeichenpfad.
- **`bae99c3f` fix(#49)** – ändert ausschließlich `hdDrawCursorInto`
  (`scummvm/fork/engines/scumm/gfx.cpp:1372-1650`, Cursorfläche/Alpha-Skalierung).
  Kann nur ein cursor-großes Rechteck überdecken, nicht die ganze im Screenshot
  sichtbare Seite. → berührt den Vorschau-Seiten-Pfad nicht.
- **Font-Guard aus #36** (`0951fb89`, gemergt als `8a1a6418`) – verwirft
  vollständig deckende Font-Sheets in
  `scummvm/fork/engines/scumm/hd_font_manager.cpp:113-136` und fällt auf den
  8-Bit-Font zurück. Betrifft Text, nicht die Thumbnail-Bilder.
  → berührt `hd_*` (Font), aber nicht die Vorschau-Zeichnung.

**Ergebnis Kandidaten:** keiner der drei Kandidaten erklärt aus dem Code die
Vorschau-Seite. `2b546b8a` ist der einzige mit `saveload.cpp`-Berührung, aber
nur im Lade-, nicht im Vorschau-Pfad.

## 5. Urteil

Die Vorschau-Seite ließ sich per FIFO nicht öffnen; damit ist die kaputte Ebene
in dieser Lane **nicht gemessen**, und der erste kaputte Stand ist **nicht
bestimmt**. Aus dem Code berührt keiner der drei genannten Kandidaten den
`stampScreenShot`/Thumbnail-Pfad; ein Fix wäre geraten und ist daher unterblieben.
Nächster notwendiger Schritt: die Seite reproduzierbar öffnen (Klick-/
Tastaturpfad im Buch-Skript oder ein Harness-Befehl für den Seitenwechsel),
dann Stufendumps mit derselben Frame-Nummer vor/nach dem Kandidaten.
