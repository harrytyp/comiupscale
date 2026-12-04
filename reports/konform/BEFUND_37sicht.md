# BEFUND 37 Sicht – Paar aus einem Lauf, Grenze offen benannt

## Ergebnis

Das Sichtpaar `reports/sicht/37/{8bit,hd,diff}.png` stammt jetzt aus **einem** Lauf in Raum 9.
Bestes Paar: `h00091.ppm`/`r00091.ppm` mit Korrelation **0,942**, mittlere Differenz **15,42**
und **155374** abweichenden Pixeln (`messung.txt`). Das alte Paar mit Korrelation 0,144 ist
ueberholt.

Die Brettflaeche ist in diesem Lauf **nicht offen** messbar. Das FIFO-Kommando `inv`
protokolliert `JEV HARNESS: INVENTORY 1 invScript=0 room=9`, danach folgt kein
`RENDER obj=114`. Right-Click, Taste i und `HD_JUMP_ROOM=9` oeffnen das Brett ebenfalls nicht.
Deckung gegen `0003_inventory-bg-object_0000.png`: HD **0,0065**, 8-Bit **0,0066** (jeweils
Anteil der Brettpunkte mit max. Kanaldifferenz < 16). Das ist der geschlossene Zustand.

Damit ist die Grenze benannt, nicht schoengerechnet: Der offene Zustand aus #32 ist in Raum 9
ohne den Spielstand des Melders nicht erreichbar (bereits in `BEFUND_37.md` Abschnitt 6
dokumentiert). Ein Paar >= 0,8 ist erreicht, aber ohne offenes Inventar.

## Lauf

```
cd reports/konform/issue37/tmp/run
DISPLAY=:99 JEV_CMD_FIFO=../cmd.fifo HD_CAPTURE_ROOM=9 HD_JUMP_ROOM=9 \
  HD_DUMP_SEQ=1 HD_CAPTURE_INV=1 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=6 \
  HD_FIXED_DELTA=20 HD_EXIT_AFTER_SHOTS=80 HD_STATE_LOG=1 HD_TRACE_ARM=1 \
  scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini --path=game comi
```

Gewaehltes Paar als PPM im Bericht: `reports/sicht/37/basis_h00091.ppm` und
`reports/sicht/37/basis_r00091.ppm`; der volle Lauf liegt unter
`reports/konform/issue37/tmp/hd_seq_boot9_20261204-194738/` (80 h-/r-PPM).
Paarwahl wie `sicht.sh`: `reports/sicht/37/paarwahl.py <sequenzordner> <zielordner>`.
Die frueheren Dumps liegen unveraendert in `reports/konform/issue37/tmp/hd_seq_*`; nichts
geloescht, Produktionspack `hd/` nicht angefasst.
