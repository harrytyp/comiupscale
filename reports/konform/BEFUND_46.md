# BEFUND 46 – Raum 25 (Banjo): Normalweg im Zeitbudget nicht erreichbar

**Ergebnis:** Die im Auftrag geforderte Entscheidung (Sprung-Artefakt oder falsch
zusammengesetzte Szene) ist mit einem Normalweg-Frame **nicht belegt**. Der Normalweg war
im 25-Minuten-Budget nicht erreichbar. Belegt ist aber die strukturelle Ursache des
gescheiterten Wegs: **Raum 25 ist kein begehbarer Nachbarraum, sondern eine reine
Cutscene-Buehne ohne eigene Objekte/Tueren.** Der Raum wird ausschliesslich ueber seine
5 Raumskripte (IDs 213..217) bespielt; ein Fussweg ueber eine Raumgrenze existiert nicht.

Damit ist die im Issue formulierte Messung "von einem Nachbarraum zu Fuss hineingehen" fuer
Raum 25 gegenstandslos. Der naechste konkrete Schritt ist ein Spielstand in Raum 22
(`clring-a`) mit dem Banjo-Objekt 619/590, aus dem die Cutscene SCRP 213..217 startet.

## 1. Messverfahren gegen den Issue-Frame validiert

Die beiden vorhandenen Bilder `reports/konform/issue46/room25-{8bit,hd}.png` (je 1280x960)
sind der Sprungframe. Die Messung des Issues auf der linken Haelfte (`x=0..639`, volle Hoehe)
ist mit `reports/konform/issue46a/measure_issue46a.py` exakt reproduzierbar:

| Kanal | 8-Bit-Mittel | HD-Mittel | Korrelation |
|---|---:|---:|---:|
| R | 106,8 | 163,3 | -0,015 |
| G | 111,8 | 183,6 | 0,201 |
| B | 88,9 | 145,4 | 0,331 |

Das entspricht den Issue-Zahlen 106/111/88 gegen 163/183/145 und -0,01/0,20/0,33. Das
Messverfahren ist damit fuer den Sprungframe abgesichert; es fehlt nur der Normalweg-Frame.

## 2. Warum "von Nachbarraum zu Fuss" nicht geht

`reports/konform/issue46a/room25_scripts_disasm.txt` (Auszug der Raumressourcen aus
`COMI.LA0`, Nutcracker) zeigt fuer Raum 25:

```
ROOM 25 tags: RMHD CYCL PALS IMAG BOXD BOXM SCAL
LFLF 25 tags: ROOM RMSC SCRP SCRP SCRP SCRP SCRP SOUN... AKOS...
SCRP: 5 Skripte, IDs 213, 214, 215, 216, 217
OBIM: 0 (keine Raumobjekte, also auch keine Tuer)
```

Raum 25 hat Hintergrund (`IMAG`), Walk-Boxen (`BOXD/BOXM`), Skripte und am LFLF die
Banjo-Kostueme (`AKOS`). Es gibt **kein OBIM-Objekt** in Raum 25. Die Skripte setzen die Banjo-Akteure und rufen am Ende
`o6_loadRoom` (`loadRoom 22`) auf; die Szene wird also von aussen per Skript betreten und
wieder verlassen. Ein begehbarer Uebergang von Raum 22/23/24 nach 25 ist im Raum selbst
nicht vorhanden.

## 3. Ladbare Spielstaende: kein Stand vor der Cutscene

Getestet mit `probe_saves.sh` (FIFO `load N`, jeweils `dump`), Logs unter
`reports/konform/issue46a/probe_saves_logs/`. Beobachtete Raeume je Slot
(`save_slots_rooms.txt`): 87, 25, 87, 6, 9, 88, 87, 11, 5, 14.

- Slot 1 (`hd-harness`) ist der einzige ladbare Stand **in** Raum 25. Sein EGO steht auf
  `x=664, y=327` – genau die Bildmitte des Issue-Frames (Kamera x=344 plus ca. 320). Er ist
  damit selbst ein Sprung-/Harness-Stand und kein Normalweg-Zeuge.
- Keiner der ladbaren SCVM-Slots (0,1,2,3,4,5,40,60,99) liegt in Raum 22, 23 oder 24, also
  kein Stand kurz vor dem Banjo-Trigger.
- Die SG09-Dateien (`comi.s06`..`comi.s39`) sind Original-COMI-Spielstaende. Der Lane-Build
  erwartet SCVM-Header; ein Laden dieser Staende wurde nicht als Normalweg belegt und nicht
  als Befund verwendet.

## 4. Versuch mit dem Raum-25-Spielstand (nicht ausgewertet)

`HD_LOAD_SLOT=1` mit `HD_CAPTURE_ROOM=25` endete ohne Aufnahme:

```
WARNING: hd_trace: HD_LOAD_SLOT=1 -> 0 (room 87)!
WARNING: HD_DUMP_SEQ ist gesetzt, aber keine einzige Aufnahme geschrieben
         (Raum 87, Aufnahme scharf=0). Messung abgebrochen statt stiller Leermessung.!
```

Log: `reports/konform/issue46a/natural_loadslot1/run.log`. Der Stand wurde nicht in Raum 25
angewendet; der Lauf wurde nicht als Framequelle verwendet.

## 5. Urteil und naechster Schritt

- **Nicht entschieden** im Sinne des Auftrags: Es gibt keinen Normalweg-Frame in diesem
  Budget, also keine Zahl, die "Szene in Ordnung" oder "Szene weiterhin kaputt" belegt.
- **Belegt** ist: Raum 25 ist eine skriptgesteuerte Cutscene-Buehne ohne Raumobjekte und
  ohne Tuer; der verlangte Fussweg von einem Nachbarraum existiert nicht.
- **Naechster konkreter Schritt:** Spielstand in Raum 22 (`clring-a`) mit dem Banjo
  (Objekt 619 `clring-a-gb-banjo-object` / 590 `clring-vanhelgens-banjo`) erzeugen oder
  spielen, dort das Banjo benutzen und die daraus startende Cutscene (SCRP 213..217) mit
  Kamera x=344 aufnehmen. Erst dieser Frame entscheidet Sprung-Artefakt gegen
  Scene-Aufbau. Ohne diesen Stand bleibt die Annahme aus dem Issue eine Hypothese.

## 6. Dateien

```
Befund              reports/konform/BEFUND_46.md
Messung/Skript      reports/konform/issue46a/measure_issue46a.py
Messwerte Springf.  reports/konform/issue46a/messung_jumpframe.txt
Raumskripte         reports/konform/issue46a/room25_scripts_disasm.txt  (OBIM 0, SCRP 213..217)
Slot-Probe          reports/konform/issue46a/probe_saves.sh
Slot-Logs           reports/konform/issue46a/probe_saves_logs/
Slot->Raum          reports/konform/issue46a/save_slots_rooms.txt
Load-Versuch        reports/konform/issue46a/natural_loadslot1/run.log
Issue-Bilder        reports/konform/issue46/room25-{8bit,hd}.png  (Sprungframe)
```
