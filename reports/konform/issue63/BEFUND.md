# BEFUND Issue #63 – Mort-Szene: weisser Block und dunklere Figur

Rolle: coder. Branch: `fix63-mort`, Basis `origin/main` (`f47a60ed`, Kopf beim Start
nachgezogen von `80c70cb3`). Kein Build, keine Emulation, keine Sichtaufnahme, keine
Asset-Aenderung. Fremde Arbeitsbaum-Aenderungen (`FixFiles.bat`, `opencode.json`, `run/`)
blieben unangetastet.

## Beleg (Sicht 8c54a8d9)

Frischer Lauf vom 2026-12-18 (Branch `sicht63-gate`, Commit `8c54a8d9`): Raum 30 Pin
aufnehmen (`act 7 707`), Folgeszene ist laut Log Raum 72 (`costume HIT: actor=4
costume=0365 cel=5 pos=(1008,972) surf=576x624 blit=576x624`). Gemessenes Paar
`h00032/r00032` (F=97), Korrelation 0,792, Fenster `320,400,640,480`:

- Diff HD gegen 8 Bit: 22,03 % (67.674 von 307.200 Pixel >25), Mittel 48,07.
- Figurbox 288x312 bei (504,486): mittleres RGB HD `(98,41; 49,06; 24,37)` gegen
  8 Bit `(108,65; 58,55; 26,41)` -> HD-Figur ist dunkler.
- Reiner Weissblock im HD-Bild: **7105 Pixel = 7,91 % der Figurbox**, im 8-Bit-Bild
  **0 Pixel**.
- Textur AKOS 0365: Alpha-Mittel 102,16/255, 40,07 % Alpha >= 128, RGB der
  Alpha->0-Pixel `(101,73; 70,43; 55,33)`.
- Vision-Gate: Exit 0, Status `bestanden`, beide Modelle einig `nein` (HD-Figur
  verdeckt/verstuemmelt, 8 Bit korrekt).

## Ursache (Asset-Ursache, kein Codefehler)

Die Ursache ist die HD-Textur selbst:

```
release/linux/hd/costumes/LFLF_0072_AKOS_0365_aframe_0.png ... aframe_11.png
```

(im Haupt-Repo `/opt/data/local/comi-hd-repo/release/linux/hd/costumes/`, erreichbar
ueber `hd -> release/linux/hd`; 12 Dateien, je 576x624 RGBA).
SHA-256 frame 0: `f5f9ce458526c0ad29f233e6d466d052c6dc67796c650112236e8ccc32baf065`,
frame 5: `303df75ab67a453a948c95403e01cd9b1220e05308f3d55faa8c04782c1530ed`.

Direkte, nur lesende Messung der PNGs (PIL, alle 12 Frames):

| Messwert je Frame | Wert |
|---|---|
| Groesse | 576x624 RGBA |
| Alpha-Mittel (ganzes Bild) | 102,08 .. 102,18 |
| Alpha >= 128 | 40,04 .. 40,08 % |
| Alpha = 255 (deckend) | 134.679 .. 134.823 Pixel |
| reiner Weissblock, deckend (RGB >= 250, Alpha > 0) | **28.789 .. 28.816 Pixel** |
| RGB Alpha > 0 (Mittel) | ca. (101,7; 70,4; 55,3) |
| RGB deckend, ohne Weissblock (Mittel) | ca. (71,5; 30,7; 10,1) = dunkles Braun |

Frame 0 traegt 28.811 weisse Pixel in einer zusammenhaengenden Flaeche der BBox
228x201 bei (108,274) (Rest: kleine Glanzsprenkel). Nach Halbierung im h-PPM
(1280x960) ergibt das 114x99 bei (54,138) - exakt die 7105 Pixel bzw. 7,91 % im
Sicht-Beleg. Die uebrigen deckenden Pixel sind ueberwiegend dunkelbraun; damit sind
sowohl der weisse Block als auch die dunklere/verstuemmelte Figur in denselben
12 PNG-Dateien gebacken: der obere Koerper ist dunkles, fleckiges Bild (Mittel
ca. 71/31/10), der untere Bereich ist die opake weisse Flaeche. Die 40,07 %-Zahl
ist die Figur-Silhouette im 576x624-Bild (57 % des PNG sind Alpha 0), keine
Halbtransparenz der Figur: 134.807 Pixel sind Alpha 255.

## Codeweg ausgeschlossen (Datei:Zeile)

- `scummvm/fork/engines/scumm/hd_costume_manager.cpp:70-74` bildet den Pfad
  `LFLF_%04d_AKOS_%04d_aframe_%d.png`; fuer AKOS 0365, Cel 5 ist das
  `costumes/LFLF_0072_AKOS_0365_aframe_5.png` (Pfad korrekt, Datei vorhanden).
- `hd_costume_manager.cpp:1001-1005` laedt diese Datei ueber `loadPNG`;
  `:150-181` uebernimmt RGBA im gleichen Format byteweise. `:268-270` ruft
  `removeWhiteFringe` (`hd_fringe.h:53-136`), das nur Alpha=0 auf fast-weisse
  Pixel direkt neben Alpha<32 setzt - es erzeugt kein Weiss und kann deckende
  Innenflaechen (der Block hat Alpha 255) nicht abdunkeln. Die weissen Pixel
  stehen bereits in der Datei, vor jedem Laden.
- `scummvm/fork/engines/scumm/gfx.cpp:5120-5121` liest das Quellpixel;
  `:5179-5187` schreibt Alpha=255-Pixel unveraendert (`dstRow[ox] = pix`);
  `:5190-5207` blendet nur Teilalpha (1..254) gegen den Untergrund. Fuer die
  deckende Figur/den Block gibt es weder Paletten- noch Abdunklungspfad; die
  Bildwerte stammen unveraendert aus dem PNG.

Damit ist keine Code-Ursache gegeben. Folglich kein `HD_63_FIX`, keine Quelltext-
Aenderung, kein neuer `getenv`. `getenv`-Zahl vorher/nachher:
`scummvm/fork/engines/scumm/gfx.cpp` = **21** (unveraendert); `scummvm/fork`
Quellen (`*.cpp/*.h/*.c`) = **164** (unveraendert).

## Vorschlag (Assets unangetastet)

Das Produktionspack nicht ueberschreiben und nichts loeschen. Fuer AKOS 0365 liegt
aus 63e bereits ein getrenntes Kandidatenpack auf `main`:
`hd_candidate63/costumes/LFLF_0072_AKOS_0365_aframe_0..11.png` (8-Bit-Cel-0-Crop
x4 als Notloesung, Alpha byte-identisch, Block-Weiss auf 0; siehe
`reports/konform/BEFUND_63e.md`). Saubere Loesung: echte HD-Neuzeichnung fuer
AKOS 0365 besorgen. Ein spaeterer Einspiel-Lauf (andere Lane/Build) muesste das
Kandidatenpack in ein eigenes HD-Root legen, ein frisches Sichtpaar `63` Raum 30
(Folgeszene Raum 72, Fenster `320,400,640,480`) erzeugen und Weissblock <= 1 Pixel
sowie Vision-Gate Exit 0 erwarten. In diesem Auftrag wurden weder `hd/` noch
`hd_candidate63/` noch `reports/sicht/63/` angefasst.

## Pruefzeilen fuer die Build-Lane

Kein Build ist fuer diesen Commit noetig (nur Bericht/Skript, kein Quelltext).

1. `git diff --stat origin/main...fix63-mort -- scummvm/`
   Erwartung: leer (0 Dateien; kein Codefix, kein `HD_63_FIX`).
2. `grep -c 'getenv' scummvm/fork/engines/scumm/gfx.cpp`
   Erwartung: `21` (unveraendert), kein neuer Schalter.
3. Textur-Gegenprobe (nur lesend, braucht kein Build):
   `/opt/data/local/comi-hd-repo/venv/bin/python3 reports/konform/issue63/check_texture63.py`
   Erwartung: 24 `PASS`-Zeilen, `ERGEBNIS: OK`, Exit 0; frame0-Zeile
   `576x624 alpha_mean=102.16 alpha_ge128=40.07% white=28811 opaque=134807`.
4. Optionsweise Sicht-Pruefung erst nach spaeterem Asset-Einspiel: frischer Lauf
   `sicht.sh 63 30`, Paar aus der Raum-72-Folgeszene, Fenster `320,400,640,480`,
   Weissblock <= 1 Pixel (vorher 7105/7,91 %), Vision-Gate Exit 0 `bestanden`.

## Grenzen

- Sicht-Beleg ist ein Frame-Paar (F=97) aus 8c54a8d9; die Textur-Messung deckt
  alle 12 AKOS-0365-Frames ab.
- Weissbegriff hart (alle Kanaele >= 250); kleine Glanzsprenkel (60-85 Pixel)
  zaehlen mit.
- Kein Build und keine eigene Sichtaufnahme in dieser Rolle; das Ergebnis ist
  eine Asset-Diagnose, kein neues Sichteingangsbild.

## Score

```
# Score, Stand 2026-12-18T18:45:59Z

PSP: matched 5 von 5 Port-Frames gegen 9 Referenzframes, 0 davon leer, 3 verschiedene Bildinhalte
     Zusatz (Metrik v2): SSIM 0.9922, FLIP 0.0536, Kantenanteil 0.0642 bei 7787 Maskenpixeln

COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien

Ziel: PSP matched steigt, COMI issues und luecken sinken, hd_objekte steigt.
```
