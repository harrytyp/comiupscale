# BEFUND 38 – Kostüm-Cel-PNGs und die gemeldete Kanalverschiebung

**Ergebnis:** In den Kostüm-Cel-PNGs ist keine Kanalverschiebung vorhanden. Die Zeile
`hdperf: cel-png quelle bpp=4 a=24 r=0 g=8 b=16 (Verschiebung, 0=fehlt)` war eine
unbedingte Diagnoseausgabe und hat die **erwartete** RGBA-Anordnung als "Verschiebung"
bezeichnet. Der Dekoder liefert RGBA, der Ziel-Puffer ist RGBA und der Blitter liest RGBA.
Ein echter Kanal-Fehler saß an einer anderen, von derselben Logzeilen-Familie genannten
Stelle: bei der Umwandlung 24-bittiger Hintergründe (`Converting 24-bit PNG to 32-bit
RGBA`) standen ABGR-Metadaten auf R,G,B,A-Bytes.

## 1. Messung der Cel-PNGs (ohne Spiel, Datei gegen Engine)

Alle Kostüm-PNGs im ausgelieferten HD-Paket:

```
scummvm/fork/hd/costumes/*.png   25302 Dateien   PNG-Farbtyp 6 (RGBA) = 25302
```

Der PNG-Dekoder erzeugt für Farbtyp 6 `createFormatRGBA32()`
(`scummvm/fork/image/png.cpp:65-69`, `graphics/pixelformat.h:207-216`). Auf Little-Endian
sind das `r=0 g=8 b=16 a=24`; das ist exakt die Anordnung, die die Warnung meldete und
die `HdCostumeManager` als Ziel verwendet (`hd_costume_manager.cpp:160-161`). Die
Speicherbytes sind R,G,B,A, also R im niederwertigsten Byte – dieselbe Reihenfolge, die
der Blitter ausliest (`gfx.cpp:3798` Alpha aus Byte 3, `gfx.cpp:3860-3862` R/G/B aus den
niedrigen drei Bytes).

Zum Gegenbeweis wurden die von der Engine dekodierten Flächen vor der Nachbearbeitung
mit den Dateibytes verglichen (FNV-1a über alle Zeilen, je `w*4` Bytes). Alle acht
Stichproben sind byteidentisch, inklusive erstem opaken Pixel:

| Datei | Engine-Hash | Datei-Hash | gleich | erstes opakes Pixel |
|---|---|---|---|---|
| LFLF_0001_AKOS_0002_aframe_22.png | 6c16d485 | 6c16d485 | ja | 0x02000000 |
| LFLF_0001_AKOS_0002_aframe_34.png | add48e94 | add48e94 | ja | 0x02000001 |
| LFLF_0001_AKOS_0002_aframe_37.png | 57110079 | 57110079 | ja | 0x02000001 |
| LFLF_0001_AKOS_0002_aframe_38.png | a0accba8 | a0accba8 | ja | 0x02010001 |
| LFLF_0001_AKOS_0002_aframe_41.png | 76dae5c9 | 76dae5c9 | ja | 0x02000001 |
| LFLF_0001_AKOS_0002_aframe_35.png | 1a6402d9 | 1a6402d9 | ja | 0x02000000 |
| LFLF_0001_AKOS_0002_aframe_39.png | b4d65dbd | b4d65dbd | ja | 0x02010001 |
| LFLF_0001_AKOS_0002_aframe_42.png | 8297a67a | 8297a67a | ja | 0x02000000 |

Rohdaten: `reports/konform/issue38/cel_pixelvergleich.csv`,
`reports/konform/issue38/before_room58.log` (Messhaken temporär, vor dem Fix).

Die neun Zeilen `Converting 24-bit PNG to 32-bit RGBA` im gemeldeten Windows-Log kommen
nicht von Kostümen, sondern von Hintergründen: im Paket liegen 80 von 134 Hintergrund-PNGs
als Farbtyp 2 (RGB) vor, alle 25302 Kostüm-PNGs dagegen als Farbtyp 6 (RGBA).

## 2. Gefundener echter Fehler: Format-Metadaten der 24-Bit-Hintergründe

`HDAssetManager::loadBackground` schrieb die konvertierten Pixel als `R,G,B,255`, deklarierte
die Fläche aber mit `PixelFormat(4,8,8,8,8, 24,16,8,0)`, also R im höchsten und Alpha im
niedrigsten Byte (auf Little-Endian ABGR-Metadaten auf RGBA-Bytes). Der Formatwert geht u.a.
in `scumm.cpp:1072` an `initSize` des Backends. Die Bytes selbst wurden von den vorhandenen
Konsumenten roh gelesen, deshalb blieb der Fehler bislang ohne sichtbare Kanalvertauschung;
die Metadaten waren trotzdem falsch.

Vor dem Fix (altes Literal) / nach dem Fix (`createFormatRGBA32()`, gemessen mit dem
ScummVM-Header):

```
alt  r=24 g=16 b=8 a=0
neu  r=0  g=8  b=16 a=24
```

## 3. Änderungen

1. `scummvm/fork/engines/scumm/hd_costume_manager.cpp:163-175`
   Die Warnung wird nur noch bei einer **echten** Abweichung von der Zielanordnung
   `a=24 r=0 g=8 b=16` ausgegeben. Die normale RGBA-Anordnung erzeugt keine
   "Verschiebung"-Warnung mehr. Die Byte-Konvertierung selbst bleibt unverändert.
2. `scummvm/fork/engines/scumm/hd_asset_manager.cpp:150-152`
   `dstFmt` der 24-Bit-Umwandlung von `(r=24,g=16,b=8,a=0)` auf
   `Graphics::PixelFormat::createFormatRGBA32()` geändert, passend zu den geschriebenen
   Bytes R,G,B,A.

Keine Assets wurden geändert.

## 4. Zahlen vorher/nachher (Raum 58, gleicher Aufruf, 20 s)

Aufruf jeweils:
`scummvm --config=release/linux/scummvm_video.ini --path=game --boot-param=58 comi`,
Arbeitsverzeichnis mit `game`/`hd`-Symlinks; beide Läufe enden per `timeout` (RC 124).

| Messwert | vorher | nachher |
|---|---|---|
| `cel-png ... (Verschiebung ...)` | 1 | 0 |
| `Converting 24-bit PNG` (bg_0000) | 1 | 1 (Pfad unverändert) |
| Cel-Hash Engine == Datei | 8/8 | 8/8 (Kostüm-Code unverändert) |
| 24-Bit-Hintergrund-Metadaten | r=24 g=16 b=8 a=0 | r=0 g=8 b=16 a=24 |
| Raum 58 geladen | ja | ja |

Logs: `reports/konform/issue38/before_room58.log`,
`reports/konform/issue38/after_room58.log`,
`reports/konform/issue38/pixelformat_24bit.txt`.

## 5. Offen

Die im Issue genannten sichtbaren Symptome (Farbsäume/Halos, Auglöcher bei einem
duplizierten Sprite in Raum 58) sind mit diesem Befund **nicht** als Kanalvertauschung
belegt und durch diesen Fix nicht behoben. Kandidaten dafür sind die
Alpha-Nachbearbeitung (`removeWhiteFringe`, `hdFillAlphaHoles`) und die
Kostüm-Extraktion; das ist eine eigene Messung und wurde hier nicht verändert.
