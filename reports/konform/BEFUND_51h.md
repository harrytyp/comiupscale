# BEFUND 51h – Raum 13: Warum ist das HD-Fenster an Cel 67/57 heller?

**Status:** gemessen aus den vorhandenen 200 `h`/`r`-Dumps und `run/hd_state.log`
(Lauf f), ohne Engine-Start, ohne Build, ohne Asset-Aenderung. Kein Kandidatenpack,
keine PPM committet. Reproduktion im Lane-Verzeichnis:

```
python3 reports/konform/issue51h/alpha_vs_export.py   # -> alpha_vs_export.json/.csv
python3 reports/konform/issue51h/make_evidence.py     # -> evidence_patch.png
```

## 0. Antwort in einem Satz

**Der Exportinhalt selbst ist zu hell, nicht der Komposit.** Auf den deckenden
Cel-Pixeln schreibt der Komposit das Asset 1:1 (MAD 0,37 Luma, 99,9 % der Pixel
innerhalb ±2, Mittelwert Dump−Cel = −0,41). Der Hintergrund unter dem Cel ist mit
93,8 Luma **dunkel**, nicht hell. Das HD-Cel ist an derselben Stelle im Mittel
**+25,3 Luma heller als das 8-Bit-Original** – das ist genau die Groesse des
beobachteten Sprungs.

## 0b. Die drei Ergebniszahlen an der Sprungstelle (BEFUND_51f/g-Fenster)

Fenster `(608,455)–(736,591)` im 1280x960-Dump – die Flaeche, in der die +25/27
Luma gemessen wurden. „Cel-Inhalt“ = Asset-Luma auf den dort deckenden Pixeln.

| Fall | HD-Fenster-Mittel | Cel-Inhalt-Mittel | Differenz Fenster−Cel | Hintergrund | alpha>0 |
|---|---:|---:|---:|---:|---:|
| Cel 67 | **119,329** | **160,285** | **−40,956** | 93,833 | 83,7 % |
| Cel 57 | **120,881** | **156,306** | **−35,425** | 93,833 | 84,7 % |
| Cel 19 (Kontrolle) | 93,833 | – (Cel liegt nicht auf der Flaeche) | – | 93,833 | 0 % |

Der Dump folgt dem Cel-Inhalt auf den deckenden Pixeln exakt (`MAD 0,37`,
`Dump−Cel +0,38`, `0` Ausreisser >25); der Hintergrund ist mit 93,8 Luma **dunkel**.
Damit ist das Fenster hell, weil der **Exportinhalt** dort deckt und hell ist
(160,3 Luma), nicht weil ein heller Hintergrund durchscheint. Das ganze
Blit-Rechteck (Abschnitt 2) ist dagegen zu ~90 % transparent und deshalb
hintergrunddominiert – das ist die Erklärung fuer den scheinbaren Widerspruch.

## 1. Messaufbau

Zielrechteck je Cel aus der DRAW-Zeile (`hd=(x,y)`, `blit=BxH`):

| Fall | Log-F | Dump | Cel | `hd=` | `8bit=` | `blit=` | Zielrechteck im 1280x960-Dump |
|---|---:|---|---:|---|---|---|---|
| gross | 5 | `h00005.ppm` | 67 | (44,548) | (11,137) | 2516x1288 | (22,274)–(1280,918) = 1258x644 |
| Kontrolle | 6 | `h00006.ppm` | 19 | (568,1884) | (142,471) | 40x32 | (284,942)–(304,958) = 20x16 |
| gross | 9 | `h00009.ppm` | 57 | (32,520) | (8,130) | 2528x1396 | (16,260)–(1280,958) = 1264x698 |

Der HD-Komposit ist 2560x1920 (`gfx.cpp:2222-2235`, `scale=4`); der `h`-Dump ist
davon das **2x2-Boxmittel** auf 1280x960 (`hdWriteCompositeShotScaled(..., step=2)`,
`gfx.cpp:1650-1678`, Aufruf `gfx.cpp:5410`). Deshalb wird das Asset für den
Vergleich in 2x2-Bloecken gemittelt; deckende Bloecke muessen dann exakt das
Dump-Pixel ergeben.

Das Asset wird ueber genau den Lauf-Pfad geladen, den `hd_costume_manager` nimmt:
`run/hd` zeigt auf `/opt/data/local/comi-hd-repo/hd`, Datei
`costumes/LFLF_0013_AKOS_0063_aframe_<cel>.png` (`hd_costume_manager.cpp:70-73`,
`loadCostume` ab `:928`). Die Dateigroessen 2516x1288 / 2528x1396 / 40x32 stimmen
1:1 mit `blit=` aus dem Log – das ist die unskalierte (`scl=255,255`) Blit-Groesse
(`gfx.cpp:4207-4208`).

**Cel/Hintergrund-Trennung.** Verglichen werden nur 2x2-Bloecke, die ganz deckend
(alle 4 Quellpixel `alpha==255`) bzw. ganz transparent (`alpha==0`) sind. Gemischte
Bloecke werden separat gezaehlt, aber nicht als Cel-/Hintergrundmittel benutzt.
Hintergrund-Referenz ist derselbe Ort im Nachbarframe, in dem das jeweilige
Kostuem dort vollstaendig transparent ist (Raum 13, Kamera 0/0 statisch,
`dumps/cam.txt`).

## 2. Drei Zahlen – ganzes Blit-Rechteck (Auftragsschritt 1–2)

„HD-Fenster“ = Zielrechteck (Blit) im Dump. „Cel-Inhalt“ = Asset-Luma auf den
ganz deckenden Pixeln.

| Fall | HD-Fenster-Mittel | Cel-Inhalt-Mittel | Differenz Fenster−Cel | Hintergrund (transp.) | alpha>0 | deckend | transparent |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cel 67 | 98,370 | 138,743 | **−40,373** | 96,037 | 9,7 % | 1,5 % | 90,3 % |
| Cel 57 | 99,477 | 137,266 | **−37,789** | 97,371 | 9,6 % | 1,4 % | 90,4 % |
| Cel 19 | 113,068 | 112,424 | +0,643 | 102,129 | 90,3 % | 25,9 % | 9,7 % |

Treue des Komposits auf den deckenden Pixeln:

| Fall | deckende Bloecke | MAD(Dump−Cel) | \|Abw.\|>25 | Anteil \|Abw.\|≤2 | Mittel Dump−Cel | 8-Bit an denselben Celpixeln | Cel−8Bit |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cel 67 | 12.425 | 0,371 | 10 | 99,9 % | −0,410 | 113,420 | **+25,324** |
| Cel 57 | 12.535 | 0,371 | 6 | 99,9 % | −0,412 | 112,522 | **+24,744** |
| Cel 19 | 83 | 0,353 | 0 | 100,0 % | −0,367 | 94,324 | +18,100 |

**Lesart.** Das ganze Blit-Rechteck ist zu ~90 % transparente Flaeche; das
Fenster-Mittel (98,4) liegt deshalb nahe am Hintergrund (96,0), nicht am hellen
Cel-Inhalt (138,7). Der Komposit ist aber **treu**: Dump == Asset auf deckenden
Pixeln (MAD 0,37, 99,9 % ≤2,10 Ausreisser >25). Der Cel-Inhalt ist gegenueber dem
8-Bit-Original an denselben Pixeln **+25,3 (Cel 67) / +24,7 (Cel 57) Luma heller** –
dieselbe Groesse wie der beobachtete Sprung (25,50 / 26,79).

## 3. Die eigentliche Flackerstelle (BEFUND_51f/g-Fenster)

Das Sprungfenster aus BEFUND_51f/g ist `(608,455)–(736,591)` (128x136 im Dump).
Es liegt **vollstaendig im Cel-67/57-Rechteck** und ist dort Cel-dominiert:

| Fall | HD-Fenster | Hintergrund-Ref (Cel-19-Frame) | alpha>0 | deckend | transparent | Cel-Inhalt | Dump−Cel (deckend) | \|Abw.\|>25 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Cel 67 | 119,329 | 93,833 | **83,7 %** | 9,2 % | 16,3 % | 160,285 | +0,381 | 0 |
| Cel 57 | 120,881 | 93,833 | **84,7 %** | 10,9 % | 15,3 % | 156,306 | +0,374 | 0 |
| Cel 19 | 93,833 | (119,329 = Cel-67-Frame) | – | – | – | – | – | – |

Hier ist der Hintergrund **93,8 Luma** (der 8-Bit-Wert an derselben Flaeche ist
94,6, `eightbit.csv`), also dunkel. Das HD-Fenster wird 119,3, weil das Cel dort
zu **83,7 % deckt** und sein deckender Inhalt **160,3 Luma** hat. Der Komposit
gibt diesen Inhalt unveraendert weiter (`Dump−Cel = +0,38`, 0 Ausreisser >25).
Wuerde das Komposit ueber einen *hellen* Hintergrund blenden, muesste der Dump
**heller** als der Cel-Inhalt sein; er ist aber um ~41 Luma **dunkler** (Mischung
aus hellem Cel und dunklem Hintergrund).

Belegbild `evidence_patch.png`: links `h00005` (Cel 67, Flaeche hell), Mitte
`h00006` (Cel 19, Flaeche = Hintergrund), rechts das Cel-67-Asset an derselben
Flaeche (transparente Pixel schwarz).

## 4. Code-Stelle, die den Cel im Komposit zeichnet

Der Cel wird in **Schritt 2.6** gezeichnet; die entscheidenden Zeilen belegen, dass
das Asset nur kopiert/geblendet und der Hintergrund bei `alpha==0` wiederhergestellt
wird – **keine Aufhellung**:

- `gfx.cpp:3835` `// Step 2.6: Overlay HD costume textures on top of composite`
- `gfx.cpp:4054` `_hdCostumeManager->loadCostume(a->_costume, cel, ...)`
- `gfx.cpp:4207-4210` `blitW/blitH = surf.w/h * scl/255`, `hdX0 = mirror ? hdCX-blitW : hdCX`
- `gfx.cpp:4445-4455` `if (alpha == 255) { ... dstRow[ox] = pix; }` (Zeile **4453**) → deckender Cel wird **1:1** geschrieben
- `gfx.cpp:4456-4475` `else if (alpha > 0)` → Teilalpha wird mit dem vorhandenen Ziel **geblendet**
- `gfx.cpp:4477-...` `// alpha == 0` → **HD-Hintergrund wiederhergestellt**, transparente Asset-Pixel werden nicht gezeichnet

Datei/Frame-Auswahl: `hd_costume_manager.cpp:70-73` (`aframe_%d.png`),
`hd_costume_manager.cpp:928` (`loadCostume`). Dass das Asset deckende, helle Pixel
liefert, sieht man an `Cel−8Bit = +25,3/+24,7` (Abschnitt 2); der Komposit kann
diesen Wert nur durchreichen, weil er bei `alpha==255` blind `pix` schreibt.

## 5. Urteil

**„Exportinhalt zu hell“** – und zwar der Export der grossen Cels (67/57), nicht
Alpha/Blending ueber einen hellen Hintergrund:

- Der Komposit ist treu (`MAD 0,37`, `99,9 % ≤2`, `Dump−Cel −0,41`).
- Der Hintergrund an der Flackerstelle ist mit 93,8 Luma dunkel; Blenden darueber
  kann nicht aufhellen.
- Das exportierte Cel ist an denselben Pixeln **+25,3/+24,7 Luma heller als das
  8-Bit-Original**, und seine deckende Flaeche an der Sprungstelle hat 160,3 Luma.
- Kontrolle Cel 19: Komposit ebenfalls treu (`MAD 0,35`, `100 % ≤2`); Cel 19 liegt
  mit Blit `(284,942) 20x16` gar nicht auf der Sprungflaeche, dort bleibt der
  Hintergrund (93,8 / 8-Bit 94,6) stehen. Der Sprung entsteht nur, weil Cel 67/57
  die Flaeche decken.

**Naechster zu fixender Schritt (nicht in diesem Lauf gefixt):** der **offline
PNG-Export** von Kostuem `0063` fuer die grossen Cels (mind. 67, 57): Alpha-Silhouette
und deckende RGB muessen dem 8-Bit-Original entsprechen (Hintergrund-/Weissbereiche
duerfen nicht deckend und nicht +25 Luma hell werden). Die Engine-Komposition
(`gfx.cpp` Schritt 2.6) ist nach dieser Messung korrekt und sollte **nicht** der
Fix-Ort sein.

## 6. Grenzen / Abweichungen

- Nur die vorhandenen 200 `h`/`r`-Dumps und `hd_state.log` benutzt; keine Engine,
  kein Build.
- Das ganze Blit-Rechteck ist zu ~90 % transparent; die Aussage „Fenster“
  unterscheidet daher ausdruecklich zwischen **Blit-Rechteck** (Abschnitt 2,
  hintergrunddominiert) und **Sprungflaeche** (Abschnitt 3, cel-dominiert). Der
  beobachtete +25-Sprung sitzt in Abschnitt 3.
- Die 8-Bit-Gegenprobe in Abschnitt 2 ist pixelweise auf die deckenden Celpixel
  abgebildet (`x8 = 8bit_x + i/2`, `y8 = 8bit_y + j/2`). Cel 19 liegt am unteren
  Bildrand (8-Bit-Rechteck nur 10x8), daher ist sein `+18,1` nur eingeschraenkt
  belastbar; als Kontrolle dient primaer die Sprungflaeche in Abschnitt 3.
