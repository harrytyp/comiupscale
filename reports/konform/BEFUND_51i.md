# BEFUND 51i – Welcher Export-Schritt macht Cel 67/57 der Kostuems 0063 zu hell?

**Status:** gemessen und reproduziert im Lane-Verzeichnis, ohne Engine/Build. Kein
Produktionsasset (`hd/`) veraendert. Neue Skripte/Daten:
`reports/konform/issue51i/measure_stages.py` (-> `stages.json`, `stages.csv`) und
`reports/konform/issue51i/build_candidate.py` (-> `kandidat/`).
Wiederholen:

```
python3 reports/konform/issue51i/measure_stages.py
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue51i/build_candidate.py
```

Die grossen Zwischen-PNGs (Upscales) sind bewusst nicht committet; die kleinen
SD-Rohbilder (`work/sd_67.png`, `work/sd_67_nomask.png`, analog 57) und die
Manifeste schon. Reproduktion der Stufen:

```
V=/opt/data/local/comi-hd-repo/.venv-upscale/bin/python
M=/opt/data/local/comi-hd-repo/models
for c in 67 57; do
  COMI_MODELS_DIR=$M COMI_UPSCALE_DEVICE=cpu $V scripts/upscale_esrgan.py \
    --input reports/konform/issue51i/work/sd_$c.png \
    --output reports/konform/issue51i/work/up$c.png \
    --manifest reports/konform/issue51i/work/manifest$c.json
  COMI_MODELS_DIR=$M COMI_UPSCALE_DEVICE=cpu $V scripts/upscale_esrgan.py \
    --input reports/konform/issue51i/work/sd_${c}_nomask.png \
    --output reports/konform/issue51i/work/up${c}_nomask.png \
    --manifest reports/konform/issue51i/work/manifest${c}_nomask.json
done
```

## 0. Antwort in einem Satz

**Der RealESRGAN-Upscale-Schritt, ausgefuehrt auf einem SD-Bild ohne erkannte
Alpha-/tRNS-Maske:** der weisse Fuellindex 255 des Roh-Cels wird als Grafik
mitskaliert und bleicht in die duennen Nebelstrukturen; derselbe Lauf liefert wegen
der fehlenden Maske zudem 99,64 % deckenden Hintergrund. Der aktuelle Code
(`read_with_mask` + `inpaint_mask_colour`) verhindert genau das; er reproduziert
aus derselben SD-Extraktion 110 statt 160 Luma. Produktion = 138,46 / 136,47 Luma.

## 1. Die Kette mit Code-Stellen

| Schritt | Datei:Zeile | Was passiert |
|---|---|---|
| SD-Extraktion (Palette) | `scripts/extract_costumes_fixed.py:61-95` | codec 5/16: `room_palette[:768]` direkt; die frische Extraktion trifft das 8-Bit (L 110,4 / 109,3). |
| SD-Alpha | `scripts/extract_costumes_fixed.py:210-231` | Fuellindex 255 und Index 0 werden `alpha=0`; Rohbild hat danach nur Alpha 0/255. |
| Batch | `scripts/batch_upscale_costumes.py:12-13` | `SRC=hd/costumes_sd_backup` -> `DST=hd/costumes`; dieser Ordner fehlt heute. |
| RealESRGAN | `scripts/batch_upscale_costumes.py:42-46` | `realesrgan-ncnn-vulkan -n x4plus_anime_6B` auf dem SD-PNG. Hier entscheidet, ob die Maske erkannt wird. |
| Alpha-Glaettung | `scripts/batch_upscale_costumes.py:65-68`, `scripts/apply_chaikin_alpha.py:44-79,134-179` | Chaikin-Kontur aus der SD-Maske; deckende RGB bleiben unveraendert, transparente RGB werden 0 (`:178-179`). |
| Maskenerkennung (Fix im aktuellen Code) | `scripts/upscale_esrgan.py:131-189` (`read_with_mask`), `:191-220` (`inpaint_mask_colour`), `:273-325` (`upscale_image`), `scripts/mask_detect.py:1-90` | liest tRNS/Alpha; fuellt die Maskenfarbe vor dem Skalieren aus der Nachbarschaft. Fehlt die Maske (Paletten-PNG ohne tRNS, Farbe Weiss), faellt `alpha=255` (`:187-189`) und der Fuellindex wird als Bild skaliert. |

## 2. Zahl je Stufe (Cel 67 / Cel 57)

Luma = `0.299R+0.587G+0.114B`, gemessen auf der **echten SD-Deckflaeche**
(SD-Alpha==255) und – wo die Stufe eigenes Alpha hat – auf deren deckenden Pixeln.
8-Bit-Referenz aus BEFUND_51h an der Sprungflaeche: **113,42 (67) / 112,52 (57)**.

| Stufe | L Cel 67 | L Cel 57 | Alpha 0 / 255 / mid (67) | Hintergrund voll deckend (67) |
|---|---:|---:|---:|---:|
| SD-Rohextraktion (Raum-Palette) | **110,41** | **109,32** | 95,0 % / 5,02 % / 0 % | 0 % |
| RealESRGAN **mit** Maske (aktueller Code) | **109,70** | **108,70** | 95,0 % / 5,02 % / 0 % | 0 % |
| RealESRGAN **ohne** Maske (SD-PNG ohne tRNS, nachgestellt) | **160,08** | **158,10** | 0,4 % / 99,65 % / 0 % | **99,64 %** |
| Produktion `hd/costumes/...` | **138,46** | **136,47** | 91,2 % / 2,10 % / 6,73 % | **0 %** |
| Kandidat (RGB korrigiert, Produktions-Alpha) | **112,06** | **111,20** | 91,2 % / 2,10 % / 6,73 % | 0 % |

Cel 57 analog: Alpha 0 / 255 / mid 95,1 / 4,87 / 0 -> 0,3 / 99,67 / 0 (ohne Maske)
-> Produktion 91,3 / 1,98 / 6,68; Hintergrund voll deckend ohne Maske **99,65 %**.

**Der Fehlerpfad reproduziert die Produktion pixelgenau:** auf den Pixeln, die in
der Produktion deckend sind, liefert der No-Mask-Upscale 138,13 (67) bzw. 136,12 (57)
gegen 138,67 / 136,47 der Produktion, **MAD 0,70 Luma**, mittlere Abweichung
+0,55 / +0,35. Der maskenbewusste Lauf liegt dagegen bei 109,7 / 108,7.

## 3. Was der Schritt konkret falsch macht

1. **RGB:** Das SD-Cel hat als Hintergrund/Fuellflaeche Palettenindex 255 = Weiss.
   Wird die Maske nicht erkannt, skaliert RealESRGAN dieses Weiss als Teil des
   Motivs. Die Nebelstrukturen sind duenn, also mischt der Upscaler Weiss in fast
   alle Deckpixel: +25 bis +28 Luma, Kanal B am staerksten (`+50` im linearen Fit
   gegen das SD-Rohbild). Das ist der beobachtete Sprung.
2. **Alpha:** Ohne Maske setzt `read_with_mask` `alpha=255` fuer das ganze Bild
   (`scripts/upscale_esrgan.py:187-189`). Der No-Mask-Lauf ist deshalb zu 99,64 %
   voll deckend, auch im Hintergrund. Die Produktion hat danach zwar eine
   SD-Kontur-Alpha (91 % Alpha 0), aber **4,0 % der SD-Hintergrundpixel bleiben
   teildeckend** (Alpha 1..254) und tragen dann das weisse RGB als hellen Saum.
   Der Kandidat mit korrigiertem RGB hat dieselbe 4,0-%-Teilabdeckung, aber ohne
   Weiss (RGB dort 0).

## 4. Ausgeschlossene Schritte (gemessen)

- **Palette/Extraktion:** die frische Raum-Paletten-Extraktion ergibt 110,41 / 109,32
  und trifft die 8-Bit-Referenz. Die alte `construct_palette(akpl,rgbs)`-Zuordnung
  und die Dense-AKPL-Zuordnung liefern sogar **dunklere** Bilder (96,7 / 90,9 bzw.
  98,9 / 92,3), nicht +25. Raum 13 hat nur eine APAL, kein EPAL.
- **RealESRGAN selbst (mit Maske):** 109,70 / 108,70, praktisch unveraendert
  (auch `RealESRGAN_x4plus` statt anime: 116,4, nicht 138).
- **apply_chaikin_alpha:** aendert nur Alpha und setzt transparentes RGB auf 0
  (`:178-179`); deckende RGB bleiben bitgleich. Kein Aufhellen.
- **Engine-Komposition:** bereits in BEFUND_51h belegt (MAD 0,37, Dump==Asset).

## 5. Fix

`reports/konform/issue51i/build_candidate.py` erzeugt fuer Cel 67 und 57
`kandidat/LFLF_0013_AKOS_0063_aframe_{67,57}.png`: RGB aus dem **maskenbewussten**
RealESRGAN-Lauf der korrekten SD-Extraktion (Fuellindex vorher aufgefuellt),
Alpha-Kanal **unveraendert aus der Produktion**. Damit ist Vorher/Nachher auf
exakt derselben Deckflaeche messbar:

| Cel | Produktion | Kandidat | Aenderung | 8-Bit-Ref | Kandidat-8Bit |
|---|---:|---:|---:|---:|---:|
| 67 | 138,46 | **112,06** | **-26,40** | 113,42 | -1,36 |
| 57 | 136,47 | **111,20** | **-25,27** | 112,52 | -1,32 |

Das Produktionspack `hd/` wurde nicht beschrieben. Der Kandidat liegt nur unter
`reports/konform/issue51i/kandidat/`.

## 6. Was als Naechstes zu tun ist

1. Kandidatenpack im Engine-Lauf (Raum 13, Cel 67/57) gegen Produktion messen:
   Erwartung: HD-Fenster faellt um ~25 Luma auf das 8-Bit-Niveau; keine weissen
   Hintergrundsaetume mehr.
2. Fuer alle 84 Frames `0063` denselben Weg gehen (maskenbewusster Upscale der
   frischen SD-Extraktion, Produktions-Alpha beibehalten), erst danach ggf. die
   uebrigen grossen Kostueme pruefen. Die 8-Bit-Extraktion ist die Wahrheit.
3. Ursache im Build festnageln: `hd/costumes_sd_backup` fehlt heute im Repo
   (`scripts/batch_upscale_costumes.py:12`); der Produktionslauf muss aus einem
   SD-Bestand ohne tRNS gekommen sein. Kuenftig SD-Extraktion **mit** tRNS/Alpha
   als Upscale-Eingabe erzwingen (der aktuelle `upscale_esrgan.py` kann es).

## 7. Grenzen

- Der exakte Produktions-SD-Bestand (`hd/costumes_sd_backup`) ist nicht mehr
  vorhanden; die frische Extraktion liegt ausserhalb des Repos unter
  `/opt/data/cache/scratch/opencode/costume_raw25/` (Deckung mit dem 8-Bit belegt).
- Der Fehlerpfad wurde reproduzierbar nachgestellt (demselben Rohbild die
  Alpha-/tRNS-Maske entzogen). Er trifft die Produktions-RGB mit MAD 0,70; die
  Produktions-Alpha stammt aus einem separaten Kontur-Schritt und wurde fuer den
  Kandidaten unveraendert uebernommen.
