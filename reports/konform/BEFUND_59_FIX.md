# Befund Issue #59 – Fix Platzierungsversatz HD-Kostuem AKOS 0171 (Raum 30)

Stand: 2026-12-18, Branch `alligator59-anker`, Ausgangsstand `4b6592db` (`origin/main`).
Rolle coder: kein Build, keine Emulation, kein Sichtlauf; `hd/` unveraendert.

## Ergebnis

Der Versatz kommt aus der Skalierung des HD-Kostuempfads, nicht aus den
AKOS-Zuordnungsdaten: Das Kostuem `0171` nutzt den Codec `CDAT_RLE` (5). Der
8-Bit-Zeichner `paintCelCDATRLE` zeichnet diesen Codec **ohne Akteurskalierung**
(`bdd.scale_x = bdd.scale_y = 255`, Position roh `actorX + xmoveCur` /
`actorY + ymoveCur`, `akos.cpp:736-784`). Der HD-Pfad wandte dagegen die
Akteurskalierung `sclX/sclY = 212` auf Anker **und** Blitgroesse an
(`gfx.cpp:4904-4905`, `4934-4935`, `4957-4958`). Dadurch sass das HD-Kostuem
um `(10, 86)` px in `hd.png` (= `(5, 43)` in 8-Bit-Koordinaten) zu tief/rechts
und war zusaetzlich um `212/255` verkleinert.

Ein-Datei-Fix in `scummvm/fork/engines/scumm/gfx.cpp`: Fuer die AKOS-Codecs
`CDAT_RLE` (5) und `RUN_MAJMIN` (16), die in 8 Bit unskaliert zeichnen
(`akos.cpp:736-784` bzw. `akos.cpp:843-864`), setzt der HD-Pfad `sclX = sclY = 255`.
Damit gilt der bisherige Skalierungspfad fuer gestauchte/gestreckte BYLE-Kostueme
unveraendert weiter; 8-Bit-Vordergrund und Schritt 2 bleiben unangetastet.

## Nachrechnung Anker

Eingangswerte aus den 8-Bit-AKOS-Daten `LFLF_0030_AKOS_0171` (Rohressource
`COMI.LA*`/Dump, Header `AKHD`: `version=1`, `flags=0x8003`, `choreCount=64`,
`celsCount=18`, `celCompressionCodec=5 = CDAT_RLE`, `layerCount=16`;
Codec gelesen wie `akos.cpp:283-290`):

- Cel 1: `width=157`, `height=261` (`akos.cpp:402-403`, `AKCI`-Eintrag 1).
  HD-Zelle `LFLF_0030_AKOS_0171_aframe_1.png` ist `628x1044` =
  `4 * (157x261)`, also exakt 4x der 8-Bit-Celgroesse (HD-Faktor `scale=4`,
  `gfx.cpp:2782`, `2787-2790`; Raum 30: `640x480` -> HD nativ `2560x1920`,
  `hd.png` = halbiert `1280x960` = 2x 8-Bit).
- DrawMany-Eintrag fuer Cel 1 (`AKSQ`-Bloecke bei 140/148/156):
  `cel=1`, `xMoveCur=-27` (`0xFFE5`), `yMoveCur=-254` (`0xFF02`), gelesen wie
  `akos.cpp:447-469`; `entries[ei].drawX/drawY = a->_hdRelX/_hdRelY = (-27,-254)`
  (`akos.cpp:467-469`, uebernommen in `gfx.cpp:4616-4617`).
- Aktor 1 im Zungenzug-Frame: `pos=(228,343)`, `elev=0`, `_scalex=_scaley=212`,
  `xstart=0`, `sdLeft=0`, `sdTop=0`, facing right (`_hdFacingRight=1`).

8-Bit-Sollanker (`akos.cpp:772-777`, unskaliert fuer CDAT):

```
celLinks = actorPos.x - sdLeft + xMoveCur = 228 + (-27)      = 201
celOben  = actorPos.y - elev - sdTop + yMoveCur = 343 + (-254) =  89
```

In `hd.png`-Koordinaten (2x 8 Bit) Soll = `(402, 178)`; nativ (`*4`) = `(804, 356)`.
SIFT-Gegenprobe an `hd.png`/`8bit.png` gegen die Textur: 8-Bit-Referenz
Ursprung `(402.27, 178.09)` mit Skala `0.4993` (unskaliert), HD bisher
`(412.28, 264.09)` mit Skala `0.4153` (= `212/255 * 0.5`).

Istwert vor dem Fix aus `entries[ei].drawX/drawY` in `gfx.cpp:4904-4905`,
`4934-4935` (`sclX=sclY=212`):

```
hdCX = (228 + (-27)*212/255) * 4 = (228 - 22) * 4 = 206 * 4 = 824 -> hd.png 412
hdCY = (343 + (-254)*212/255) * 4 = (343 - 211) * 4 = 132 * 4 = 528 -> hd.png 264
blitW = 628*212/255 = 522 nativ (hd.png 261; Soll 314)
blitH = 1044*212/255 = 867 nativ (hd.png 433.5; Soll 522)
```

Ist gegen Soll: `(+10, +86)` px in `hd.png` (BEFUND rundete horizontal auf 11;
nachgerechnet `412-402=10`), entsprechend `(+5, +43)` px in 8-Bit-Koordinaten.

Sollanker nach dem Fix (`sclX=sclY=255`):

```
hdCX = (228 + (-27)) * 4 = 201 * 4 = 804 -> hd.png 402
hdCY = (343 + (-254)) * 4 =  89 * 4 = 356 -> hd.png 178
blitW = 628 (hd.png 314), blitH = 1044 (hd.png 522)
```

Verbleibender Versatz rechnerisch: `(0, 0)` px in beiden Achsen; gegen die
SIFT-Messung `(0.27, 0.09)` px in `hd.png` = `(0.14, 0.05)` px in
8-Bit-Koordinaten, also `<= 2 px` in beiden Achsen. Blitgroesse stimmt nun
exakt mit der 8-Bit-Celgroesse `157x261` ueberein.

## Diff (eine Quelldatei)

```diff
diff --git a/scummvm/fork/engines/scumm/gfx.cpp b/scummvm/fork/engines/scumm/gfx.cpp
@@
 static void clear8Col(byte *dst, int dstPitch, int height, uint8 bitDepth);
+
+enum {
+	kHdAkosCodecCdatRle = 5,
+	kHdAkosCodecRunMajMin = 16
+};
+
+static int hdAkosCostumeCodec(ScummEngine *vm, int costume) {
+	if (!vm || costume <= 0)
+		return 0;
+	const byte *akos = vm->getResourceAddress(rtCostume, costume);
+	if (!akos)
+		return 0;
+	const byte *akhd = vm->findResourceData(MKTAG('A','K','H','D'), akos);
+	if (!akhd)
+		return 0;
+	return READ_LE_UINT16(akhd + 8);
+}
+
 struct StripTable {
@@
             int sclX = MAX(1, (int)a->_scalex);
             int sclY = MAX(1, (int)a->_scaley);
+			const int akosCodec = hdAkosCostumeCodec(this, a->_costume);
+			if (akosCodec == kHdAkosCodecCdatRle || akosCodec == kHdAkosCodecRunMajMin) {
+				sclX = 255;
+				sclY = 255;
+			}
             bool mirror = !a->_hdFacingRight;
```

Pruefwerte: `git diff --check` rc 0;
`grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` = 21 (unveraendert).

## Was der Builder pruefen muss / naechster Schritt

- Build mit dem Lane-Wrapper (Rolle coder hat nicht gebaut); Compile-Fehler
  waeren nur in `gfx.cpp` (neue statische Helferfunktion + Codec-Abfrage) moeglich.
- Sichtpruefung in Folge-Build-Lane: Raum 30, Fenster `464,176,240,448`,
  frische Aufnahme mit Zungenzug-Befehlsdatei (`act 7 711`):
  `SICHT_OUT="$PWD/reports/sicht/59-anker" SICHT_CMD_FILE=<datei mit "act 7 711"> bash /opt/data/projects/comi-hd/autopilot/sicht.sh 59 30`
  danach Vision-Gate:
  `/opt/data/local/comi-hd-repo/venv/bin/python3 harness/vision_gate.py gate --issue 59 --raum 30 --fenster 464,176,240,448`
  und `ergebnis.json`/`montage.png` nach `reports/sicht/59-anker/vision_gate/` uebernehmen.
  Erwartung: HD-Kostuem 0171 sitzt deckungsgleich auf dem 8-Bit-Cel, der zweite
  Alligatorkopf verschwindet.

## Offene Frage

Keine: Der Versatz ist kein Zuordnungsdatensatz-Problem, sondern die fehlende
Codec-Ausnahme (`CDAT_RLE=5` skaliert in 8 Bit nicht). Code-Anker in `gfx.cpp`
genuegt; `hd_costume_manager.cpp`-Daten bleiben unveraendert.

## Score

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
(Stand 2026-12-18T20:47:12Z):

`COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
