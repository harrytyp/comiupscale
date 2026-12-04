# BEFUND 46d – Sichtpaar Raum 25: Ladepfad liefert kein gueltiges Szenenpaar

**Ergebnis:** Raum 25 wird ueber Slot 0 erreicht und die HD-Ebene steht auf
`room=25 hdRoom=25`. Ein gueltiges Sichtpaar 8-Bit vs. HD aus EINEM Frame entsteht
im Ladepfad aber nicht: der Slot-0-Stand kommt mit offenem Inventar zurueck,
`HD_CAPTURE_INV=1` nimmt dann das Inventarbrett als HD-Komposit auf, waehrend die
8-Bit-Referenz die Raumflaeche dahinter zeigt. Das Paar `h00007/r00007` hat
Korrelation **0,002** und ist damit unbrauchbar. Die ehrliche Antwort auf die
Issue-Frage ist deshalb: **mit diesem Paar laesst sich nicht sagen, ob die
Banjo-Szene im 8-Bit-Bild anders oder ebenso kaputt aussieht wie in HD** – die
beiden Bilder zeigen nicht denselben sichtbaren Inhalt.

## 1. Wege und Ergebnis

1. **Vorhandenes Skript** (`sicht.sh 46 25 40`): `rc=124 h=0 r=0`, Timeout ohne
   Dumps. Kein Paar.
2. **Belegter Ladepfad** (`run_captureinv.sh`: `HD_DUMP_SEQ=1
   HD_CAPTURE_ROOM=25 HD_CAPTURE_INV=1`, Slot 0 per FIFO): `rc=0`, **49 h + 49 r**.
   Raum 25 ist erreicht und die HD-Ebene ist geladen, aber alle Aufnahmen
   entstehen bei `inv=1`.

## 2. Belege aus dem Lauf

- `reports/konform/issue46d/run_captureinv/run.log:134`
  `JEV HARNESS: LOAD slot=0 -> No error!`
- `run.log:139` `HD: loaded bg for room 25 (5120x1920) scale=4 (room 1280x480)`
- `hd_state.log:816` `room=25 hdRoom=25 bg=1 objMgr=1/1 ...`
- `hd_state.log:819` `fg=944064/1326080 (71.2%) hdRoom=25 curRoom=25`
- `run.log:161/282/403` `capture room=25 armed=1 inv=1 capInv=1 hdCur=25 ... shots=3/23/43`
  – das Inventar ist bei jeder Aufnahme offen.
- Dumps: 49 Paare `h00000..h00048` / `r00000..r00048`; vorherige Inhalte liegen
  unter `reports/konform/issue46c/archive/hd_seq_20261204-46c/` (verschoben, nicht
  geloescht), die Lauf-Dumps unter `reports/konform/issue46d/archive/`.

## 3. Messung des Paares `h00007/r00007`

Nachrechnen:
`/opt/data/local/comi-hd-repo/venv/bin/python reports/sicht/46/messung.py`

```
basis=h00007.ppm/r00007.ppm
cam_offset_x=0
korrelation=0.002
mittlere_rgb_differenz=77.198
anteil_pixel_gt40=0.9430
hd_mittel_rgb=121.9/76.1/45.9
8bit_mittel_rgb=108.4/112.1/90.2
bildgroesse=592x960
```

Der HD-Komposit ist das Inventarbrett (Mittel R121,9/G76,1/B45,9, passend zur
Fensterprobe aus `BEFUND_46b.md`: R130,4/G85,8/B49,2). Die 8-Bit-Referenz ist die
Raumflaeche (R108,4/G112,1/B90,2). Das sind zwei verschiedene sichtbare Bilder,
kein Kamera-/Momentschiefstand.

Provenienz/Nachpruefung: die Originaldumps des Paares liegen unter
`reports/konform/issue46d/archive/hd_seq_run1_used/{h00007,r00007}.ppm`
(Mittel R108,2/G112,0/B90,1 fuer `r00007`), die Lauf-Ausgaben des zweiten
Versuchs unter `hd_seq_run2/`. Die Zahlen oben sind auch ohne die PPM direkt aus
den committeten `reports/sicht/46/8bit.png` und `hd.png` nachgerechnet: Mittelwerte
identisch, Korrelation auf dem L-Kanal 0,0019.

## 4. Warum das Inventar nicht zubekommen war

- `inv close` ueber den FIFO (`run_invclose/hd_state.log:846`):
  `JEV HARNESS: INVENTORY 0 invScript=0 room=25`, aber die Aufnahme-Trace bleibt
  `inv=1` (`run_invclose/run.log:524/645 ... shots=0`), Lauf endet `rc=1` ohne Paar.
- `HD_LOAD_SLOT=0` + `HD_JUMP_ROOM=25` + `HD_HIDE_UI=1`: ebenfalls
  `run.log:291 capture room=25 ... inv=1 capInv=0 shots=0`, `rc=1`.
  `_userPut=0` schaltet das Brett nicht ab, weil es aus dem geladenen Zustand
  gezeichnet wird.

Der Gate aus 46c ist damit nicht geloest: `HD_CAPTURE_INV=1` umgeht ihn nur und
liefert Bilder des offenen Inventars. Das ist ein eigener Fehler, nicht Teil
dieses Auftrags; Code wurde nicht geaendert.

## 5. Urteil

- Der Ladepfad erreicht Raum 25 und laedt die HD-Ebene korrekt
  (`room=25 hdRoom=25`, `fg=71,2 %`).
- Ein **gueltiges** Sichtpaar der Banjo-Szene entsteht dabei nicht. Das
  vorgeschriebene Ersatzpaar aus demselben Index ist Inventarbrett gegen
  Raumflaeche (Korrelation 0,002).
- Zur Issue-Frage „sieht die Banjo-Szene im 8-Bit-Bild anders/ebenso kaputt aus
  wie in HD?“ gibt dieses Paar **keine Antwort**; dafuer muss zuerst das offene
  Inventar im Ladepfad beseitigt werden.

## 6. Dateien

```
Sichtordner         reports/sicht/46/{8bit.png,hd.png,8bit_nativ.png,messung.txt,messung.py,meta.json,index.html}
Befund              reports/konform/BEFUND_46d.md
Lauf-Skripte        reports/konform/issue46d/run_captureinv.sh
                    reports/konform/issue46d/run_invclose.sh
                    reports/konform/issue46d/run_scrolltest.sh
                    reports/konform/issue46d/run_load_jump_hideui.sh
Lauf-Logs           reports/konform/issue46d/run_captureinv/{run.log,hd_state.log}
                    reports/konform/issue46d/run_invclose/{run.log,hd_state.log}
                    reports/konform/issue46d/run_load_jump_hideui/{run.log,hd_state.log}
Dump-Archive        reports/konform/issue46c/archive/hd_seq_20261204-46c/ (vorher)
                    reports/konform/issue46d/archive/ (Laeufe, nicht in git)
```
