# text-bit52-36: #36 mit Bit 52 neu belegt — schliessen?
Raum19 h00050 (Frame 151/t=755): Dialogband A/B-Diff an/aus = 0 px, Text in beiden sichtbar; step2.7 F150 chars/glyphs/drawn 30/30/30 beidseitig.
Raum9 offen h00004: Brett ausserhalb Symbole+Cursor 0 px beidseitig, diff_share 0,148084 gleich; A/B offen h4-h17 = 0.
Hover Slot1 (Heliumballons): A/B Textband 0, step2.7 13/13/13 beidseitig, Text im aus-Bild sichtbar.
Preset aus>=1365px NICHT erreicht (aus=0); E2 exakt als hdfontoff-Kontrolle reproduziert: 1365 px, BBox x10-238/y673-899, y>=85% 745.
diff_share Raum19 gesamt an 0,195074 vs aus 0,194996 (+96 px), Band gleich 0,203252; regress Exit 0 (33 Baseline, 38 jetzt).
Kein Code: getenv gfx.cpp 21=21, hdDbgBit-Summe 28. Bericht: reports/konform/BEFUND_TEXT_BIT52.md, Paare in reports/sicht/text-bit52/.
Grenze: Verb-Satzzeile (UI 40) nicht ausgeuebt (verb=0x0); der Text laeuft ueber Schritt 2.7 (SCHRIFT 60) in beiden Stellungen.
Frage: #36 als „Text nicht mehr hinter HD-Objekten (in beiden Stellungen belegt)“ schliessen? Ja/Nein (Sicht: an/aus-HTMLs)
