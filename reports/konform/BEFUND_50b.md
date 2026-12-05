# BEFUND 50b – Sichtbeleg Raumwechsel-Ladevorgang (Raum 25 -> Raum 16)

**Urteil in einem Satz:** Der geladene Frame ist im HD-Bild schon **vor** dem Fix so
korrekt wie die saubere Raum-16-Referenz (HD gegen 44b-Referenz mittlere RGB-Differenz
0,0135 vorher / 0,0000 nachher, 8-Bit-Vergleich 27,55 / 27,55 bei 34,30 % Pixeln >25);
der Fix aendert in diesem **Raumwechsel**-Szenario sichtbar nichts, weil dort der
HD-Raumwechselblock schon ueber `_currentRoom != prevRoom` lief und nicht ueber das
neue `_hdForceRoomRefresh`.

## 1. Szenario und Spielstand

- Spielstand `saves-issue44/comi.s13`, sha256
  `8e58de236d975f84d6cbc51f7c24e897500def792e9b19abb307f9e782ac28f6`.
- In Raum 25 booten (`--boot-param=25`), dann per FIFO bei `F=50` `load 13` nach
  Raum 16. Beide Laeufe zeigen `F=51 ROOM CHANGE: entering room 16`.
- Laufzeit bis `HD_EXIT_AFTER=400`, 134 HD/8-Bit-Paare je Lauf, davon 117 nach dem
  Load (Shots 17..133, Spielbilder 52..400).
- Ausgewertetes Paar: Spielbild `F=181` = Shot 60 (klar nach dem Load; dieselbe
  Spielzeit in beiden Laeufen). Zusaetzlich als Vor-Load-Zeile `F=49` (Raum 25).

Fuer Aufnahmen musste gegenueber dem nackten `HD_DUMP_SEQ=1` zusaetzlich
`HD_CAPTURE_ROOM=0 HD_CAPTURE_INV=1` gesetzt werden. Ohne diese beiden Variablen
schaltet `room.cpp` die Aufnahme nicht scharf und der Lauf schreibt 0 Bilder
(`HD_DUMP_SEQ ist gesetzt, aber keine einzige Aufnahme geschrieben ... Aufnahme
scharf=0`, in `run_before/run.log`). `HD_CAPTURE_ROOM=0` scharfschaltet fuer jeden
Raum und laesst damit Vor- und Nach-Load-Bilder in einem Lauf zu.

## 2. Builds

| Lauf | Commit | Bedeutung | Build |
|---|---|---|---|
| VORHER | `1df4dc77` | Eltern-Commit des Fixes | `LINK scummvm`, rc=0 |
| NACHHER | `e26ae446` | `origin/main`, Fix enthalten | `LINK scummvm`, rc=0 |

Beide ueber den Wrapper in dasselbe Build-Verzeichnis
`scummvm/fork/build-x11` gebaut (ccache). `gfx.o` und `saveload.o` wurden in beiden
Laeufen neu uebersetzt. Quelle VORHER enthaelt `_hdForceRoomRefresh` 0-mal, NACHHER
2-mal (`git show <commit>:.../saveload.cpp`). Belege: `build_before.log`,
`build_after.log`.

Relevante Stellen auf `origin/main`:
- `scummvm/fork/engines/scumm/saveload.cpp:868-869` setzt `_fullRedraw` und
  `_hdForceRoomRefresh` beim Laden.
- `scummvm/fork/engines/scumm/scumm.h:645` fuehrt `_hdForceRoomRefresh`.
- `scummvm/fork/engines/scumm/gfx.cpp:2864-2866` betritt den HD-Raumwechselblock
  bei `_currentRoom != prevRoom` **oder** `_hdForceRoomRefresh`.

## 3. Zahlen (Schwelle wie `sicht.sh`: d = Summe |RGB-Differenz|, Pixel zaehlt bei d > 25)

`messung.csv`:

| Build | Phase | Frame | Shot | mittlere RGB-Diff HD/SD | Anteil >25 | dunkel HD (Luma<40) | dunkel SD | HD-Diff zur sauberen 44b-Referenz |
|---|---|---|---:|---:|---:|---:|---:|---:|
| VORHER | vor Load, Raum 25 | 49 | 16 | 243,1574 | 0,9893 | 0,0341 | 0,1105 | – |
| VORHER | nach Load, Raum 16 | 181 | 60 | 27,5514 | 0,3430 | 0,2834 | 0,2466 | 0,0135 |
| NACHHER | vor Load, Raum 25 | 49 | 16 | 243,1574 | 0,9893 | 0,0341 | 0,1105 | – |
| NACHHER | nach Load, Raum 16 | 181 | 60 | 27,5533 | 0,3430 | 0,2834 | 0,2466 | 0,0000 |

Raum 25 hat im HD-Bild erwartungsgemaess eine ganz andere Kunst (daher 243 vor dem
Load); nach dem Load springt der Vergleich auf den normalen HD-vs-8-Bit-Stilwert
27,55. Dieser Rest ist in VORHER und NACHHER identisch.

Zusaetzlich ueber **alle 117 Nach-Load-Shots** direkt VORHER-HD gegen NACHHER-HD:
mittlere RGB-Differenz im Mittel 0,0019 (Maximum 0,0266), Anteil Pixel >25 im Mittel
0,0000124; nur 12 der 117 Shots haben ueberhaupt ein Pixel ueber der Schwelle
(Cursor/Timing). Vor und nach dem Fix steht also dasselbe Bild.

## 4. Befund: die behauptete Alt-Raum-Luecke war hier nicht sichtbar

Der Fix ist im Log aktiv, aber der Raumwechsel-Pfad brauchte ihn nicht: Beim Load
aendert sich `_currentRoom` von 25 auf 16, deshalb war `_currentRoom != prevRoom`
schon vorher wahr und `gfx.cpp:2864` lief ohne das neue Flag. Alte HD-Objekte/Masken
aus Raum 25 blieben nicht stehen. Beleg: der VORHER-Frame (Shot 60) stimmt mit der
sauberen Raum-16-HD-Referenz aus Issue 44b (`issue44b/HD_frame00060.ppm`, gleicher
Spielstand, direkt in Raum 16 geladen) bis auf mittlere RGB-Differenz 0,0135 ueberein;
NACHHER ist punktgleich (0,0000). Der Fix-Zusatz `_hdForceRoomRefresh` greift
erkennbar nur im in `BEFUND_50.md` gemessenen **gleichen Raum** (dort `ROOM CHANGE`
1 -> 2, `ROOM OBJ` 6 -> 12).

## 5. Grenze der Aussage / benannte Luecke

- **Kein Fehlerbild reproduziert:** Es gab in diesem Szenario keinen schwarzen
  Fehlerbereich. Die geforderte Dunkel-Pixel-Zahl "im Bereich, der im Fehlerfall
  schwarz war" ist deshalb nicht als Teilflaeche messbar; angegeben ist der Anteil
  ueber das ganze Bild (HD 0,2834 gegen SD 0,2466, in VORHER und NACHHER gleich).
  HD-only-dunkle Pixel (Luma<40 im HD, >=40 im SD) sind 0,0496 und ueber das ganze
  Bild verteilt, kein zusammenhaengender schwarzer Block.
- Ein Spielstand, ein Raumziel (16), ein ausgewertetes Frame-Paar (F=181), plus
  Konsistenz ueber 117 Nach-Load-Shots. Andere Spielstaende/Raeume nicht gemessen.
- Der gleiche-Raum-Ladepfad ist hier nicht erneut gemessen; dafuer gilt
  `reports/konform/BEFUND_50.md`.
- Kein Code und kein Asset geaendert, Produktionspack `hd/` nicht angefasst.

## 6. Ablage und Nachrechnen

```
Befund      reports/konform/BEFUND_50b.md
Bilder      reports/konform/issue50b/VORHER_hd.png, VORHER_8bit.png
            reports/konform/issue50b/NACHHER_hd.png, NACHHER_8bit.png
Zahlen      reports/konform/issue50b/messung.csv
Skripte     reports/konform/issue50b/run_once.sh, measure.py
Laeufe      reports/konform/issue50b/run_before/, run_after/ (Dumps, nicht im Commit)
Logs        reports/konform/issue50b/{build_before,build_after,run_before,run_after}.log
            reports/konform/issue50b/frames_{before,after}.txt
            reports/konform/issue50b/hd_state_{before,after}_excerpt.log
```

Nachrechnen der Tabelle (Bilder in `run_before/` bzw. `run_after/`):
`cd reports/konform/issue50b && python3 measure.py`
