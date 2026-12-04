# BEFUND: HD-Asset-Pruefung verglich nur die Dateigroesse

Lane: `comi-c`, Branch `fix/lane-c-scan`  
Datei: `scummvm/fork/engines/scumm/hd_asset_manager.cpp`, `scanBackgrounds()`

## Aenderung

An genau einer Stelle in `scanBackgrounds()` wird der reine Groessenvergleich
durch einen Inhaltsvergleich ersetzt. Die Auswahlregel (`bg_<raum>.png` gewinnt)
und der Wortlaut der Warnung bleiben unveraendert.

Vorher:

```cpp
const bool differ = sa && sb && sa->size() != sb->size();
```

Nachher: bei gleicher Groesse werden beide Streams blockweise (64 KiB) Byte fuer
Byte verglichen; erst bei einem Unterschied wird `differ = true`. Ungleiche
Groesse bleibt sofort ein Unterschied.

## Testdateien

Quelle: `hd/backgrounds/0001_logo.png`, auf 640x480 verkleinert und mit
unkomprimierten zlib-Bloecken (`compress_level=0`) gespeichert. Dadurch haengt
die Dateigroesse nur an den Bildmassen, nicht am Bildinhalt. `0001_hotelhof.png`
hat gegenueber `bg_0001.png` genau ein Pixel (0,0) im Rotkanal geaendert.

Erzeugung (Python/PIL, im Lane-Verzeichnis ausgefuehrt):

```python
from PIL import Image
src = "hd/backgrounds/0001_logo.png"
im = Image.open(src).convert("RGBA").resize((640, 480), Image.LANCZOS)
im.save("reports/konform/hdscan/bg_0001.png", compress_level=0)
im2 = im.copy()
px = im2.load()
r, g, b, a = px[0, 0]
px[0, 0] = ((r + 37) % 256, g, b, a)
im2.save("reports/konform/hdscan/0001_hotelhof.png", compress_level=0)
```

Nachweis gleiche Groesse, verschiedener Inhalt:

```
$ stat -c '%s %n' reports/konform/hdscan/bg_0001.png reports/konform/hdscan/0001_hotelhof.png
1229744 reports/konform/hdscan/bg_0001.png
1229744 reports/konform/hdscan/0001_hotelhof.png

$ sha256sum reports/konform/hdscan/bg_0001.png reports/konform/hdscan/0001_hotelhof.png
04f29794751bd0ba5227623e84656d22a820a49e7a7361cced905851e5053e02  reports/konform/hdscan/bg_0001.png
c56ba629145cad977f4fc658c1ab4d77986adee6a0b3a9b00cecb697f83f3e13  reports/konform/hdscan/0001_hotelhof.png
```

## Lauf

Testverzeichnisse (Zwischendateien im Lane-Verzeichnis):

- `work/hdscan/different/backgrounds/` enthaelt `bg_0001.png` und
  `0001_hotelhof.png` (verschiedener Inhalt).
- `work/hdscan/identical/backgrounds/` enthaelt zweimal denselben Inhalt
  (`bg_0001.png` und `0001_hotelhof.png` sind Kopien derselben Datei).

Config-Kopien `work/hdscan/different.ini` und `work/hdscan/identical.ini`
wurden aus `scummvm-test.ini` erzeugt; nur `path` und `hd_path` zeigen auf die
Lane. Die Produktions-INI und `hd/` blieben unberuehrt.

Build:

```
bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-c/scummvm/fork/build-x11
```

Lauf (aus `run/`, Xvfb `:99`):

```
FIFO=/opt/data/tmp/jev_cmd_comi-c.fifo
rm -f $FIFO && mkfifo $FIFO
DISPLAY=:99 JEV_CMD_FIFO=$FIFO HD_EXIT_AFTER=200 \
  /opt/data/worktrees/comi-c/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/worktrees/comi-c/work/hdscan/different.ini \
  --path=game --boot-param=1 comi
```

## Ergebnis Vorher/Nachher

Zaehlung mit `grep -c "two different backgrounds" <log>`:

| Lauf | Zeitpunkt | Treffer |
| --- | --- | --- |
| `different` (2x gleiche Groesse, verschiedener Inhalt) | vor dem Fix (alter Build) | 0 |
| `different` (2x gleiche Groesse, verschiedener Inhalt) | nach dem Fix | 1 |
| `identical` (2x gleicher Inhalt) | nach dem Fix | 0 |

Vorher (`reports/konform/hdscan/log_vorher_different.log`, alter Build, keine
Warnung trotz inhaltlich verschiedener Dateien):

```
WARNING: HDAssetManager: HD mode ENABLED at /opt/data/worktrees/comi-c/work/hdscan/different!
WARNING: HdObjectManager: object_map.json not found at /opt/data/worktrees/comi-c/work/hdscan/different/object_map.json — HD objects disabled!
```

Nachher (`reports/konform/hdscan/log_nachher_different.log`):

```
WARNING: HDAssetManager: room 1 has two different backgrounds (/opt/data/worktrees/comi-c/work/hdscan/different/backgrounds/0001_hotelhof.png, /opt/data/worktrees/comi-c/work/hdscan/different/backgrounds/bg_0001.png); using /opt/data/worktrees/comi-c/work/hdscan/different/backgrounds/bg_0001.png!
```

Gegenprobe (`reports/konform/hdscan/log_nachher_identical.log`, inhaltlich
gleiche Dateien, keine Warnung):

```
WARNING: HDAssetManager: HD mode ENABLED at /opt/data/worktrees/comi-c/work/hdscan/identical!
WARNING: HdObjectManager: object_map.json not found at /opt/data/worktrees/comi-c/work/hdscan/identical/object_map.json — HD objects disabled!
```

## Randbedingungen

- Nur `scanBackgrounds()` geaendert; keine neuen Codedateien.
- `hd/` (Produktionspack) nicht angefasst.
- Die zwei Test-PNGs liegen unter `reports/konform/hdscan/`; die vollstaendigen
  Laufprotokolle ebenso.
