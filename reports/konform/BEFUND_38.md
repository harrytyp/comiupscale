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

## 6. Nachmessung Lane b38 (2026-12-11, gegen `3866af16`/`e963daa6`)

200/200 geprüfte Cel-PNGs mit IHDR-Farbtyp 6 (Gesamtpaket 25302/25302), Alpha in Byte 3
bei 59.296.976 geprüften Pixeln mit 0 abweichenden Pixeln gegen die Alpha-Ebene des
PIL-Dekoders; Lauf Raum 58 mit 434 Frames (`FRAMESTATE` in `hd_state.log`) und
`grep -c "cel-png" run.log` = 0 bei 621 geladenen Cel-Vorgängen. **Kanaltausch im Loader
ausgeschlossen** – die alte Warnzeile `bpp=4 a=24 r=0 g=8 b=16 (Verschiebung, 0=fehlt)`
meldete die normale RGBA-Anordnung, keinen ARGB-als-RGBA-Fehler mehr.

### Paketlayout (Kriterium 1)

Befehl (Repo-Wurzel):

```
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue38/measure_package_b38.py
```

Ausgabe `reports/konform/issue38/package_layout_b38.txt`: Auswahl reproduzierbar
`sorted(os.listdir("hd/costumes"))[::127][:200]` (erste Datei
`LFLF_0001_AKOS_0001_aframe_0.png`, letzte `LFLF_0091_AKOS_0443_aframe_57.png`), davon
200/200 IHDR-Farbtyp 6 und PIL-Modus RGBA; Byte 3 der dekodierten RGBA-Bytes gegen die
Alpha-Ebene des Dekoders: 59.296.976 Pixel geprüft, 0 Abweichungen. Zusätzlich zählt das
Skript das Gesamtpaket: 25302/25302 Dateien mit IHDR-Farbtyp 6, also keine
24-Bit-Cels im Paket. Der Loader vergleicht denselben Layout-Satz in
`scummvm/fork/engines/scumm/hd_costume_manager.cpp:159-161`
(`bytesPerPixel == 4 && aShift == 24 && rShift == 0 && gShift == 8 && bShift == 16`,
Zielformat `:150` `PixelFormat(4, 8, 8, 8, 8, 0, 8, 16, 24)`); beim Treffer läuft das
zeilenweise `memcpy` `:176-181`, sonst die Konvertierung `:183-190`.

### Lauf Raum 58 (Kriterium 2)

Eigenes Laufverzeichnis `reports/konform/issue38/run_b38_r58/` mit Symlinks auf `game`
und `hd`, 45 s per `timeout` (RC 124), Log:

```
DISPLAY=:99 HD_DUMP_SEQ=1 timeout -k 5 45 \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
  --config=release/linux/scummvm_video.ini --path=game --boot-param=58 comi > run.log 2>&1
```

Nachrechnung am Laufverzeichnis:

```
grep -c "cel-png" run.log            -> 0
grep -c "^FRAMESTATE" hd_state.log   -> 434
grep -c "lade kostuem" hd_state.log  -> 621
```

Beleg, dass überhaupt Cels geladen wurden: 621 Zeilen `hdperf: lade kostuem akos=...`
in `hd_state.log` (AKOS 2 ×291, 296 ×287, 11 ×42, 299 ×1) und je Raum-Frame die
Zählzeile `step2.6 costumes: loaded=6 ... loadFail=0` (15 Zeilen, F=0 bis F=420);
Raum 58 ist geladen (`HD: loaded bg for room 58`). 0× `cel-png` heisst: im Hauptpfad
(`loadPNG` mit `detail`, `hd_costume_manager.cpp:279-281`) war `gleichesFormat` bei
jedem Ladevorgang wahr, es lief `memcpy` (`:176-181`), keine Konvertierung und keine
Abweichungswarnung (`:168`). Ehrlicherweise gilt die Warnzeile nur für den Hauptpfad;
das Batch-Preload übergibt `nullptr` (`:446,462,487`) und warnt nie. Für diesen Pfad
trägt dieselbe `hdCelLoadImage`-Logik (`:159-193`) und die Paketmessung oben: alle
Cel-PNGs sind Farbtyp 6 mit Alpha in Byte 3, der Dekoder liefert also für jeden
Ladevorgang dasselbe RGBA-Layout, das der Trefferzweig unverändert kopiert.

### Urteil und Rest

Kanaltausch-Teil des Issues: mit diesen Zahlen widerlegt, das Issue kann insoweit
geschlossen werden. Offen bleiben die im Issue genannten Symptome Farbsäume um Figuren
und Augenlöcher am doppelten Sprite in Raum 58: sie sind durch keine der drei Zahlen
als Kanalvertauschung belegt und durch diesen Stand nicht behoben (Kandidaten siehe
§5: `removeWhiteFringe`, `hdFillAlphaHoles`, Extraktion). Keine Code-Änderung, keine
Asset-Änderung in dieser Lane.
