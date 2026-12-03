# BEFUND 37 – Inventar wird mit sichtbarem Fehler gezeichnet, solange es offen ist

**Ergebnis:** Kandidat 1 ist belegt. In Zustaenden, in denen das Inventarbrett sichtbar ist,
die alte Erkennung `inventoryActive` aber nicht greift (Sprungraeume 25/77/82), verwarf
Schritt 2.5 die HD-Textur von Objekt 114 und das Brett kam nur als 8-Bit-Ebene aus Schritt 2.6b
ins HD-Komposit. Der Fix zeichnet das Brett nicht mehr frueh, sondern als HD-Textur in einem
neuen Schritt 2.6c nach Raumobjekten, Kostuemen und 8-Bit-UI. Damit ist es deckend HD und kann
nicht mehr von einem HD-Raumobjekt uebermalt werden.

## 1. Raum aus dem Screenshot

Der Screenshot aus #32 (`inventory glitch`) wurde gegen alle HD-Hintergruende gestellt. Der
sichtbare Streifen unter dem Inventarbrett ist **Raum 9**:

| Kandidat | mittlere Abweichung im Streifen y=1888..1920 |
|---|---|
| `bg_0009.png` (Raum 9, Kanone) | **5,48** |
| `bg_0010.png` | 16,97 |
| `bg_0086.png` (bester Offset) | 18,87 |

Das Brett selbst entspricht im Screenshot bereits der HD-Datei
`0003_inventory-bg-object_0000.png` (Median-Abweichung 2,0 bei Skalierung 2592/2560). Fuer
diesen Screenshot ist Kandidat 2 damit **nicht** belegt: Kein HD-Raumobjekt aus Raum 9 liegt
deckend ueber dem Brett. Beste Treffer bei voller Aufloesung:

```
0009_hook-object            NCC 0,542   (am oberen Rand, ausserhalb des Bretts)
0009_ramrod-object          NCC 0,503
0009_cannon-door-keyhole    NCC 0,294
0009_cannon-treasure-door   NCC 0,199
0003_ramrod-icon-object     NCC 0,910   (regulaere Inventarposition, also ein Symbol)
```

## 2. Reproduktion des belegten Kandidaten (Raum 25)

Ein `--boot-param=25`-Lauf hat das Inventarbrett von Anfang an im 8-Bit-Bild. Objektliste und
Culling aus `hd_state.log`:

```
F=0 step2 invArea: fg=947504/1326080 (71.5%) hdRoom=25 curRoom=25 cleanValid=1 verbDraw=0
F=0 CULL obj=114 fl=3 visible=224576 invActive=0
F=0 step2.5 objects: loaded=0 skipped=0 culled=1
F=0 step2.6b ui-overlay: pixels=67928 (optimized: 8-bit scan)
```

Kein `step2.8 verb-overlay`, kein `RENDER obj=114`, kein `INV-BLAST`: Das sichtbare Brett kam
ausschliesslich aus der 8-Bit-Ebene (Schritt 2.6b). Raum 77 zeigt dieselbe Signatur mit noch
groesserem Zaehler: `CULL obj=114 visible=298816 invActive=0`.

Messung am Stufendump `4_kostueme` (volle Aufloesung, 2560x1920) gegen die HD-Textur
`0003_inventory-bg-object_0000.png`, nur deckende Brettpunkte:

| Stand | mittlere Abweichung | Median | Anteil > 40 |
|---|---|---|---|
| vor dem Fix | 111,3 | 121,0 | 92,1 % |
| nach dem Fix | **0,0** | **0,0** | **0,0 %** |

Der saubere Endframe (1280x960, `h00000.ppm`) liegt nach dem Fix bei mittlerer Abweichung 1,8
und Median 0,2 gegen dieselbe HD-Textur.

## 3. Fix

`scummvm/fork/engines/scumm/gfx.cpp`:

- **Schritt 2.5** (Zeile ~2908): Objekt 114 wird nicht mehr frueh geblittet. Ist mehr als ein
  Viertel seiner Flaeche im 8-Bit-Bild sichtbar, werden HD-Surface und Position gemerkt
  (`hdInvBoardSurf`, `hdInvBoardX/Y`, `hdInvBoardDeferred`). Sonst bleibt es unsichtbar.
  Das Brett steht in Bildschirmkoordinaten; der generische Objektpfad haette die Kamera
  abgezogen (Raum 25: `hdX=-1376`), deshalb wird es ohne Blast-Position bei `(0,0)` gesetzt.
- **Schritt 2.6c** (Zeile ~4221): Nach Schritt 2.6b (Raumobjekte, Kostueme, 8-Bit-UI) und vor
  Schrift/Inventarsymbolen wird die HD-Textur deckend (`alpha >= 128`) komponiert. Logzeile:
  `step2.6c inv-board: deferred=1 pos=(0,0) surf=2560x1888 drawn=4137910`.
- Schritt 2.8b zeichnet danach unveraendert die HD-Inventarsymbole; Schritt 2.7 die HD-Schrift.

Nur `gfx.cpp` wurde geaendert. Keine Asset-Datei, kein Produktionspack.

## 4. Sichtpruefung

```
bash /opt/data/projects/comi-hd/autopilot/sicht.sh 37 9 14 350,90
```

Ergebnis: `reports/sicht/37/{8bit,hd,diff}.png`, `meta.json`, `index.html`. Zusaetzlich liegt
das Bild mit offenem Inventar unter `reports/sicht/37/inventar_offen.png` (Raum 25, HD-Brett
nach dem Fix) und `inventar_vorher.png` (gleicher Zustand vor dem Fix).

Die automatische Korrelation der Sichtpruefung ist im headless Xvfb unzuverlaessig
(0,144): Der 8-Bit-Lauf oeffnet ein 640x480-Fenster, der HD-Lauf ein 1600x1200-Fenster; ohne
Fenstermanager werden die Bilder unterschiedlich skaliert. Die belastbaren Vorher/Nachher-Zahlen
sind die Stufendumps aus Abschnitt 2. `ausrichtung.txt` steht deshalb auf `unsicher`.

## 5. Reproduktion

```
cd /opt/data/projects/comi-hd/work/issue37/run_clean_after
DISPLAY=:98 HD_CAPTURE_ROOM=25 HD_CAPTURE_INV=1 HD_DUMP_SEQ=1 \
  HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1 HD_FIXED_DELTA=20 HD_EXIT_AFTER=20 \
  /opt/data/local/comi-hd-repo/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=25 comi
```

Die Vorher-Stufendumps liegen unter
`/opt/data/projects/comi-hd/work/issue37/run_room25_before/`,
die Nachher-Dumps unter `/opt/data/projects/comi-hd/work/issue37/run_room25_after/`
und der saubere Endframe unter `/opt/data/projects/comi-hd/work/issue37/run_clean_after/`.

## 6. Offen

- Der exakte Screenshot-Zustand aus #32 (Raum 9, Inventar mit Gegenstaenden) liess sich ohne
  den Spielstand des Melders nicht oeffnen. Das Brett in diesem Screenshot ist bereits HD; die
  grosse Restabweichung dort sind Inventarsymbole, nicht ein Raumobjekt ueber dem Brett.
- Nicht nachgemessen: Raeume, in denen das Brett waehrend einer Oeffnungsanimation weniger als
  ein Viertel seiner Flaeche zeigt. Dort bleibt fuer einzelne Bilder der 8-Bit-Weg aktiv.
- Der Fix aendert das Bild nur, wenn das Inventar sichtbar ist. Bei geschlossenem Inventar
  bleibt `hdInvBoardDeferred=false`; Gegenprobe Raum 9 und Raum 47 ohne Inventar unveraendert.
