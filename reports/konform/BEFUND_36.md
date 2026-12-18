# BEFUND 36 – Text hinter HD-Objekt: Zwischenstand (Beweis-Aufnahme offen)

**Stand:** Branch `issue36-text-objekt` in `/opt/data/worktrees/comi-w3`, Kopf
`667601f9` (= `origin/main` beim Start; der im Auftrag genannte Stand `e0028d16`
ist Vorfahr, `origin/main` ist seitdem u. a. um M3/Bit 52 weitergezogen).
**Rolle coder:** In diesem Lauf wurden **keine** Builds, keine Emulator-/Headless-Laeufe
und keine schweren Messlaeufe ausgefuehrt. Damit sind die beiden geforderten frischen
Laeufe mit Frame-Dumps, SHA256 und verdeckter Textpixel-Zahl **noch nicht erbracht**;
dieser Bericht ist der zulaessige Zwischenstand mit Codefund, Raumpruefung und
Repro-Werkzeug fuer den Builder. Kein Quelltext, kein `hd/`, `config/`, `scripts/`,
`harness/`, `docs/` und kein fremder `reports/sicht/`-Ordner wurden angefasst; der
Font-Pack `reports/konform/issue36/hd_candidate/` bleibt unberuehrt.

## 1. Codefund: zwei Textwege, gegenlaeufige Ebenenlage

Es gibt zwei Wege, auf denen Text in ein Bild kommt. Der Unterschied entscheidet
zwischen „Reihenfolge“ und „Puffer“:

1. **HD-Schrift (Normalfall, `HdFontManager::isEnabled()`):**
   Der Nut-Hook `CharsetRendererNut::drawCharV7` ( `charset.cpp:2146-2175` ) zeichnet
   die 8-Bit-Glyphe **nicht** in den 8-Bit-Puffer, sondern merkt `HdFontChar` mit
   `frame = _hdFrameCount` und zaehlt `_hdFontGlyphs` (`charset.cpp:2151-2164`,
   `_hdFontGlyphs++` `:2161`). Schritt 2.7 (`gfx.cpp:5804-5838`, `drawChar` `:5828`,
   Frame-Filter `:5825`) stempelt die HD-Glyphen **nach** Schritt 2.5 (HD-Objekte),
   2.5b (Blast/Inventar), 2.6 (Kostueme), 2.6b (8-Bit-UI) und 2.6c (Inventarbrett)
   in `_hdComposite`. Damit ist die Reihenfolge fuer **HD-Text gegenueber
   HD-Objekten bereits richtig**; ein HD-Text kann von einem HD-Objekt nicht
   uebermalt werden. Erst danach folgen 2.8/2.8b (`gfx.cpp:5840-5899`, Verb-Overlay
   und Inventar-Symbole) und 2.9 (Cursor) – nur diese spaeteren Schritte koennen
   HD-Text ueberhaupt noch ueberdecken.
2. **8-Bit-Schrift (Fallback, z. B. `hdfontoff=true` in beiden INI-Sektionen,
   `hd_font_manager.cpp:152-158`, oder wenn der Font-Manager aus ist):**
   `CharsetRendererNut::drawCharV7` zeichnet die Originalglyphe in den uebergebenen
   Puffer (`charset.cpp:2175`). Der Aufrufer ist `TextRenderer_v7::drawString(Wrap)`
   in `string_v7.cpp:494, 532, 546`; der Puffer ist
   `_virtscr[kMainVirtScreen].getPixels(0, _screenTop)` – also der **8-Bit-Hauptpuffer**,
   nicht ein separater Textpuffer. Dieser 8-Bit-Puffer geht in Schritt 2 als
   Vordergrund gegen `_hdCleanBackground` in `_hdComposite` ein
   (`gfx.cpp:3157ff`, `hdFg8Map`). Danach ueberschreiben ihn die HD-Schichten:
   - Schritt 2.5 (Raumobjekte) schreibt HD-Objekte zwar zuerst, hat aber einen
     Gegenlauf: 8-Bit-Vordergrund im Objektkasten wird wieder darueber kopiert
     (`gfx.cpp:4176-4204`, Kommentar „Was im Original VOR dem Objekt liegt“).
     Dieser Gegenlauf fehlt in Schritt 2.5b (Blast-/Inventarobjekte,
     `gfx.cpp:4265ff`) und in der deckenden Kostuemkomposition Schritt 2.6
     (`gfx.cpp:4467ff`): dort wird `dstRow[mx] = pix` bei `alpha==255` ohne
     8-Bit-Rueckholung geschrieben.
   - Schritt 2.6b (8-Bit-UI ueber Kostuemen) ueberspringt ohne Layer-Modell die
     Pixel mit `hdAlphaMask` (`gfx.cpp:5533, 5616`), also gerade die vom HD-Objekt
     markierten Textpixel.

**Vorlaeufige Entscheidung aus dem Code (noch mit Dumps zu belegen):**
Fuer den gemeldeten Fall „8-Bit-Text wird vom HD-Objekt verdeckt“ ist die Ursache
**Reihenfolge**, nicht ein spaeter ersetzter Textpuffer: Der Text wird in den
8-Bit-Hauptpuffer gezeichnet, der in Schritt 2 Vordergrund wird; HD-Objekte
(Schritt 2.5/2.5b) bzw. HD-Kostueme (2.6) liegen nach dieser 8-Bit-Ebene. Ein
separater Text-VirtScreen (`kTextVirtScreen`) wird bei COMI v8 nicht benutzt
(`gfx.cpp:2743`-Umfeld: `No Verb VirtScreen signal used — COMI V8 allocates it
with height 0`; tatsaechlich liegt der Puffer in `string_v7.cpp` am Haupt-VS).
Der 8-Bit-Text wird also nicht in einen spaeter wegkopierten Puffer gemalt; er
wird als 8-Bit-Vordergrund ins Komposit eingetragen und von spaeteren HD-Layern
ueberdeckt. Umgekehrt ist der **HD-Schriftweg** (Schritt 2.7) bereits korrekt
hinter den Objekten; dort waere nur ein spaeterer Schritt 2.8/2.8b oder ein
veralteter Frame-Eintrag (`fi->frame != _hdFrameCount`, `gfx.cpp:5825`) eine
denkbare Ursache.

**Was die fehlenden Dumps entscheiden muessten:** Liegt im 8-Bit-Pfad
(`hdfontoff`, `step2.7 fonts ... drawn=0`) die Textzeile im `r`-Dump vor und
fehlt sie im `h`-Dump, wo sie mit `HD_LAYER_MODEL` bzw. ohne HD-Objekt sichtbar
ist, ist es „Reihenfolge“ (8-Bit-Text unter HD-Objekt/Kostuem). Ist dagegen im
Normallauf `drawn > 0`, aber der Text fehlt an derselben Stelle nur im
`h`-Dump, muss ein Schritt **nach** 2.7 (2.8/2.8b/2.9) oder ein Frame-Stempel die
Uhrsache sein; ein spaeter ersetzter Textpuffer waere nur dann belegt, wenn der
Text nachweislich in `kTextVirtScreen`/Systempuffer gezeichnet und durch
`copyRectToScreen` (`gfx.cpp:6184-6192`) ohne Uebernahme ins Komposit
ueberschrieben wuerde.

## 2. Kandidaten aus #32 und verworfene Raeume (mit Grund)

Der #32-Stand auf `origin/main` (`reports/sicht/32/meta.json`,
`reports/sicht/32d/meta.json`) ordnet die beiden Screenshots so zu:
Screenshot 1 = Raum 9 (Kanone, 8-Bit-Sprites ueber HD), Screenshot 2 = Raum 87
(Schwierigkeitsbildschirm, Schwert als HD-Hintergrund). Die parallele Lane
`issue32-zuordnung` hat im Worktree `/opt/data/worktrees/comi-w2` nur einen
leeren `reports/konform/issue32/`-Ordner und keinen Commit ueber `origin/main`;
eine neuere #32-Zuordnung oder ein Issue-Kommentar mit Raum/Moment liegt nicht
vor. Deshalb wurden die belegten SAY-/Text-Momente aus vorhandenen, bereits
committeten `hd_state.log`-Dateien geprueft (keine neuen Laeufe):

| Raum / Moment (Quelle im Repo) | Text und Lage | HD-Objekt(e) in der Naehe | Entscheidung |
|---|---|---|---|
| 87, Titel-SAY F=0 (`reports/konform/issue36/run87_c36h/hd_state_raum87.log`) | 6 Zeilen x=370, y=110/135/200/225/250/275; Zeile 1/2 schneiden die Box y=88..152 von Objekt 1366 (pos 112,88, 360x64) | `1366 easyhard-choice-object` (state=0 im Log), `1364/1365` ohne State-/HD-Dateien in `hd/object_map.json`; Log: `step2.5 objects: loaded=0 skipped=0 culled=6` | **Kandidat aus #32, aber im Boot-Zustand nicht belegt:** Objekt 1366 wird bei `state & 0xF == 0` als Nicht-FLOBJ uebersprungen (`gfx.cpp:3695-3707`); 1364/1365 haben keine HD-Texturen. Erst ein Zustand mit state=1 (Auswahl/Hover) oder ein Zeuge-Frame kann hier verdecken. |
| 77, SAY F=0/1 „oberes Ende der Klippe“ (`reports/konform/issue36/run77_final/hd_state_raum77.log`) | x=90/107, y=40/314, oberes Band; sichtbare Textbbox HD ungefaehr (182,94)-(457,135) | Raumobjekte 1253/1254/1255 bei y=888/272/872; geladen/gezeichnet nur FLOBJs 105/115/116 | **verworfen:** kein HD-Raumobjekt im Textband; `RENDER` nur 105/115/116. |
| 9, Hover F=99 „Gitter“ (`reports/konform/issue48/issue48b/hd_hd_state.log`) | x=320, y=440 (unteres Band) | alle ROOM OBJ enden y<=408 (hoechstes 288: y=336..408) | **verworfen fuer HD-Raumobjekt:** keine Ueberschneidung. |
| 16, Dialog F=57 (`reports/konform/issue44b/hd_state_raum16_load13.log`) | x=5, y=330/354 links unten | naechstes Raumobjekt 441 bei x=424..496, y=336..384; `gross-chicken-object` | **verworfen fuer HD-Raumobjekt:** Text x=5..~220 ueberschneidet 441 nicht. |
| 14, Hover F=126 „Elaine“ (`reports/konform/issue41w/klickversuch_hd_state.log`) | x=320, y=440 | Objekt 376 (Elaine-Statue) x=584..808, y=264..904 | **verworfen:** keine Ueberschneidung. |
| 72, Hover F=0 „Poster“ (`reports/konform/issue63/hd_state_room72.log`) | x=320, y=440 | Objekt 1194 x=448..488, y=272..320; uebrige Objekte enden y<=392 | **verworfen:** keine Ueberschneidung. |

**Konsequenz:** Aus den vorhandenen Belegen ist **kein** bereits gemessener
Raum/Moment belegt, in dem ein **Raumobjekt** aus `hd/objects` den Text
ueberdeckt. Die einzige dokumentierte geometrische Ueberschneidung aus #32 ist
Raum 87 (Titelzeilen gegen Objekt 1366). Dort ist im Boot-Frame aber state=0 und
`loaded=0`; der Builder muss gezielt den Moment ausloesen, in dem 1366 (oder
1364/1365, falls die HD-Dateien im jeweiligen Pack existieren) sichtbar wird,
oder alternativ einen Raum mit Blast-Objekt (Schritt 2.5b, ohne Rueckholung) bzw.
einer deckenden HD-Kostuemflaeche ueber der Textzeile suchen. Die Tabelle nennt
dafuer die verworfene Raeume mit Grund.

## 3. Was der Builder ausfuehren muss

Werkzeuge in `reports/konform/issue36/repro/`:
- `repro_issue36.sh`: startet je einen frischen Lauf mit `HD_DUMP_SEQ=1`,
  `HD_DUMP_DIR` im Run-Ordner, `HD_STATE_LOG=1`, `HD_TRACE_DRAW=1`, `HD_TRACE_ARM=1`,
  `HD_SPY=1`, `HD_FIXED_DELTA=20`; einmal `mit_8bit` (`hdfontoff=true` in beiden
  INI-Sektionen, temporaere INI-Kopie im Run-Ordner) und einmal `hd_font` (Default).
  Mit `SUPPRESS_OBJ=<objnr>` entsteht zusaetzlich ein Lauf `mit_8bit_ohne_obj`:
  das Skript legt im Run-Ordner eine temporaere `hd`-Verzeichniskopie mit
  `object_map.json` und `"suppress": true` nur fuer diese Nummer an; `hd/`,
  `config/` und das Produktionspack bleiben unberuehrt. Alternativ kann der
  „ohne Objekt“-Vergleich ueber einen Frame/Spielstand ohne das Objekt entstehen
  (dann reichen zwei Laeufe).
- `measure_issue36_text_cover.py`: liest PPMs, druckt Groesse, SHA256, Textpixel
  in der Textflaeche (1280x960-Koordinaten), Textpixel in der 8-Bit-Referenz,
  HD-mit/ohne-Objekt-Differenz und die Zahl der Textpixel, die ohne Objekt
  Textfarbe tragen und mit Objekt nicht mehr.

Aufruf (Beispiel Raum 87, Titelband; Binary vorher bauen und setzen):

```
cd $LANE
SCUMMVM_BIN=$LANE/scummvm/fork/build-x11/scummvm \
  ROOM=87 FRAMES=90 SUPPRESS_OBJ=1366 \
  FIFO_CMDS='4000:gmove 320 225;6000:gclick 320 225' \
  bash reports/konform/issue36/repro/repro_issue36.sh

python3 reports/konform/issue36/repro/measure_issue36_text_cover.py \
  --hd-mit reports/konform/issue36/repro/run_mit_8bit_ohne_obj/dumps/h00010.ppm \
  --hd-ohne reports/konform/issue36/repro/run_mit_8bit/dumps/h00010.ppm \
  --eightbit reports/konform/issue36/repro/run_mit_8bit/dumps/r00010.ppm \
  --box 740,180,1200,640 --text-color 255,211,83 --tol 45
```

(Maus/Klick laufen ueber `JEV_CMD_FIFO`/`FIFO_CMDS`, nicht ueber ein nicht mehr vorhandenes `HD_MOUSE_AT`. Box und Frame-Nummer sind nach dem tatsaechlich getroffenen Moment zu waehlen;
die Zeilen `JEV SAY`, `ROOM OBJ`, `DRAW raumobj`/`DRAW objekt`, `CULL`, `RENDER`,
`step2.7 fonts`, `FRAMESTATE` stehen im jeweiligen `hd_state.log`.)

**Abnahme-Belege, die der Builder in den Commit legen muss:**
1. Zwei frische Laeufe (oder ein Lauf mit zwei benannten Frames) im Lane-Worktree,
   Exit 0, Dumps unter `reports/konform/issue36/repro/` (mindestens Textzeile im
   8-Bit-Pfad gezeichnet und im HD-Bild verdeckt + Vergleich ohne das Objekt;
   Frames mit Nummern und SHA256).
2. Objektname und HD-Texturpfad aus dem `hd_state.log` zitiert; im Zweifel
   `DRAW raumobj`/`DRAW objekt`/`OBJTRACE`/`hdperf: lade objekt`-Zeile kopieren.
3. Zahl der verdeckten Textpixel in der Textflaeche (1280x960) fuer mit/ohne Objekt.
4. Entscheidung „Reihenfolge“ oder „Puffer“ mit dem Code-Ort, der sie stuetzt
   (Vorzug: Codefund oben; Dumps muessen den 8-Bit-Pfad belegen).
5. Falls der Fall den Layer-Schalter betrifft: **`HD_EBENEN_FIX` existiert in
   diesem Kopf nicht mehr** (M3, `docs/MASKEN-MODELL.md`, `reports/konform/BEFUND_M3.md`
   und `BEFUND_TEXT_BIT52.md`: ersetzt durch `HD_LAYER_MODEL`/`HD_DEBUG` Bit 52,
   Default aus). Dann zusaetzlich ein Lauf mit `HD_LAYER_MODEL=1` (oder
   `HD_DEBUG=0x10000000000000`) gegen einen ohne und die Textpixel-Zahl beider
   berichten; die vorhandene Negativmessung in
   `reports/konform/BEFUND_TEXT_BIT52.md` (Raum 19/9, A/B 0 px) ist kein Ersatz
   fuer den hier verlangten Frame-Dump.

## 4. Nicht angefasst / offene Punkte

- Kein Fix in `scummvm/`, kein neuer `getenv`-Schalter, kein Build, kein Merge,
  kein Push, kein Tag, keine Assets, nichts geloescht.
- Offen: der eigentliche Beweis-Frame (Raum/Moment, in dem ein sichtbares
  HD-Objekt den 8-Bit-Text ueberdeckt) und die verdeckte Textpixel-Zahl; die
  obige Entscheidung „Reihenfolge“ ist aus dem Code begruendet, aber noch nicht
  durch die geforderten frischen Dumps belegt.
