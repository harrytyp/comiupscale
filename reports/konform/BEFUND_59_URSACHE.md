# Befund Issue #59 – Ursache des doppelten Alligatorkopfs in Raum 30

Stand: 2026-12-18, Branch `alligator59-ursache2`, Ausgangsstand `07264e67`.
Kein Build, kein Sichtlauf, `hd/` unveraendert.

## Ergebnis in drei Pflichtzahlen

1. **Betroffene HD-Textur, Zahl der Alligatorkoepfe: 1.**
   - `hd/costumes/LFLF_0030_AKOS_0171_aframe_1.png` (628x1044, RGBA):
     ein Alligatorkopf mit Augen, Zaehnen und Zunge im rechten oberen
     Ausschnitt `(230,0)-(628,260)`, daneben Guybrush. In der Textur
     stecken **nicht** zwei Koepfe. Kopie des Ausschnitts:
     `reports/konform/issue59_0171_alligator_kopf.png` (398x260).
   - Gegenprobe Hintergrund `hd/backgrounds/0030_voodoo-i.png` (identisch
     `hd/backgrounds/bg_0030.png`): **1** Alligatorkopf, Ausschnitt
     `(1050,380)-(1450,650)` in `reports/konform/issue59_hintergrund_0030_kopf.png`.
   - Gegenprobe Zunge `hd/objects/0030_voodoo-alligator-tongue_0000.png`
     (96x160) / `hd/objects_layers/0030_voodoo-alligator-tongue_0000.png`:
     enthaelt nur Zunge/Mundrand, keinen zweiten Kopf.
   Der doppelte Kopf im HD-Frame `reports/sicht/59/hd.png` ist lagegleich
   mit der Kostuemtextur 0171 (SIFT-Aehnlichkeit: 19/22 Inliers,
   Skala 2,412, Zuordnung `hd.png`->Textur); das Paar `h00024/r00024`
   liegt als `reports/konform/issue59_doppelkopf_hd.png` (240x448,
   Fenster `464,176,240,448`) bei.

2. **Eintraege in Raum 30, die diese Textur oder den Alligator nutzen: 3.**
   - Objekt `710` `voodoo-alligator-object`, `pos=(232,88)`, `sz=(120x224)`.
     `dumps/.../OBIM_0710` ist 96 Byte gross (kein `IMAG`-Bild); im HD-Bild
     wird es nicht als eigene Textur gezeichnet (`step2.5 SKIP: obj=712`,
     Zustand `710` fehlt in der Laufzeit-`hd/object_map.json`).
   - Objekt `711` `voodoo-alligator-tongue`, `pos=(264,120)`, `sz=(24x40)`,
     HD-Textur `0030_voodoo-alligator-tongue_0000.png`, `w=96 h=160`.
   - Actor `1` (Guybrush) traegt in der Zungenzug-Zwischensequenz die
     Raum-30-Kostuemtextur `AKOS_0171` (`LFLF_0030_AKOS_0171_aframe_1.png`);
     genau darin sitzt der Alligatorkopf im selben Sprite wie Guybrush.
     Keine doppelte Objekt-ID, kein zweiter Objekteintrag auf dieselbe
     Textur.

3. **Zeichenpfad: 2 Ebenen/Aufrufe je Frame, aber nur 1 HD-Objekt/Kostuem-Pfad.**
   - 8-Bit-Vordergrund (Guybrush + Alligatorkopf des 8-Bit-Cels) wird in
     Schritt 2 als 8-Bit-Foreground ueber das HD-Bild komponiert:
     `scummvm/fork/engines/scumm/gfx.cpp:2946` (Kommentar/Block),
     Schreibstelle `gfx.cpp:3287-3302`.
   - Dieselbe Figur/Position zeichnet Schritt 2.6 als HD-Kostuem:
     `gfx.cpp:4697` `drawCostumeEntries`, Laden `gfx.cpp:4729`,
     HD-Blit-Schleife `gfx.cpp:5064`. `drawCostumeEntries` wird in zwei
     Durchgaengen aufgerufen (`gfx.cpp:5438` false, `gfx.cpp:5801` true);
     fuer Actor 1 existiert nur ein Eintrag in einem der Durchgaenge.
   - Raumobjekte zeichnet `scummvm/fork/engines/scumm/object.cpp:624`
     `drawRoomObjects` -> `object.cpp:672` `drawObject` (jeweils einmal je
     Frame); `711` wird zusaetzlich in Schritt 2.5 als HD-Objekt geblittet
     (`gfx.cpp:3770-4105`, Blit `gfx.cpp:4102`).
   - Der HD-Kostuemframe 0171 landet gegenüber dem 8-Bit-Cel versetzt:
     Abbildung `hd.png`->Texturzelle ergibt Texelursprung etwa `(413,264)`,
     die 8-Bit-Referenz `8bit.png`->Textur ergibt `(402,178)`; das sind
     rund 11 px horizontal und 86 px vertikal Unterschied (in
     `hd.png`-Koordinaten 1280x960). Dadurch liegt der HD-Kopf unterhalb
     des Acht-Bit-Kopfes als zweiter Kopf sichtbar.

## Ursache

**Ursache: Zuordnung** – nicht die Textur (0171 enthaelt genau einen
Alligatorkopf; Hintergrund und Zunge ebenfalls je einen) und nicht eine
doppelte Objekt-ID. Die HD-Zuordnung/Platzierung des Raum-30-Kostuems
`0171` (falscher Anker/`drawY` gegenüber dem 8-Bit-Cel) setzt die
HD-Kostuemfassung dieses einen Kopfes um ca. +11/+86 px versetzt auf
denselben Frame, in dem Schritt 2 den 8-Bit-Kopf bereits als
Vordergrund stehen laesst. Damit zeichnen zwei Ebenen (Step 2 8-Bit und
Step 2.6 HD-Kostuem) denselben Kopf an zwei Stellen.

## Offene Stelle (Zeitbudget)

Die genaue Herkunft des Versatzes im Kostuemanker (Vergleich
`entries[ei].drawX/drawY` gegen `_hdRelX/_hdRelY`/AKOS-Kopf fuer
`LFLF_0030_AKOS_0171_aframe_1.png` in `gfx.cpp:5062-5064` bzw.
`hd_costume_manager.cpp:1001`) ist nicht abschliessend aufgeloest.
Kein Ein-Datei-Fix committet, weil der Ankerwert aus den 8-Bit-AKOS-Daten
noch nicht gegen die HD-Zellgroesse nachgerechnet ist; kein Asset
angefasst.
