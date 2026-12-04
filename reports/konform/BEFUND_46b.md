# BEFUND 46b – Raum 25 im normalen Spielweg: erreichbar, aber ohne HD-Ebene

**Ergebnis:** Der normale Ladevorgang erreicht Raum 25 (Slot 0, „Autosave“), und die
Banjo-Akteure inklusive Kostuem **0146** sind im Raumzustand vorhanden. Die HD-Ebene
schaltet aber nicht auf Raum 25 um: `hdRoom` bleibt **87**, der Vordergrundanteil steht
durchgehend auf **100,0 %**, und `HD_DUMP_SEQ` schreibt deshalb **kein einziges**
h/r-Paar. Ein Belastbarer Normalframe der Banjo-Szene (HD gegen 8-Bit) existiert damit
nicht; die Sprungframe-Zahlen aus 46a bleiben der einzige HD-Beleg. Das ist kein
„nicht erreichbar“ im Spielzustand, sondern ein **nicht gerenderter HD-Raum im Load-Pfad**.

## 1. Korrektur an 46a: Slot 0 ist der Raum-25-Stand, nicht Slot 1

`reports/konform/issue46a/save_slots_rooms.txt` listet eine **Raumfolge**, keine
Slot-Zuordnung. Im 46a-Probe-Lauf wurden die Slots in dieser Reihenfolge geladen:
0, 1, 2, 3, 4, 5, 40, 60, 99 (`probe_saves_logs/run.log` Zeilen 214, 256, 429, 478,
543, 631, 682, 856, 882); die Raumwechsel folgen in derselben Reihenfolge:
25, 87, 6, 9, 88, 87, 11, 5, 14 (`probe_saves_logs/hd_state.log` Zeilen 624, 737, 1206,
1402, 1848, 2056, 2522, 2638, 2926).

Damit gilt: **Slot 0 -> Raum 25**, Slot 1 -> Raum 87. BEFUND 46 hatte Slot 1 als
Raum-25-Stand bezeichnet; das war die Raumfolge, nicht der Slot.

## 2. Lauf

- Build im Lane-Verzeichnis:
  `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/worktrees/comi-c/scummvm/fork/build-x11`
  (`pgrep -a scummvm` leer, `DISPLAY=:99 xdpyinfo` ok).
- Kein `--boot-param`, kein `HD_JUMP_ROOM`. Geladen wurde ueber denselben FIFO-Weg wie
  `issue46a/probe_saves.sh` (`load 0`), danach `HD_DUMP_SEQ=1`, `HD_CAPTURE_ROOM=25`,
  `HD_EXIT_AFTER=200` (`run_normalweg.sh`).
- Kontrolllauf mit dem vorhandenen `HD_AUTO_SHOTS`-Pfad (`run_autoshots.sh`), ebenfalls
  Slot 0 per FIFO, 320 Frames, Inventar-Schliessen ueber den Engine-Schalter.

## 3. Messung

**Normalweg-Lauf** (`run/run.log`, `run/hd_state.log`):

| Groesse | Wert | Beleg |
|---|---|---|
| Load | `LOAD slot=0 -> No error!` | run.log:118 |
| Raumeintritt | `ROOM CHANGE: entering room 25` bei F=45 | hd_state.log:645 |
| EGO | x=664, y=327, room=25 | hd_state.log:652 |
| HD-Raum | `room=25 hdRoom=87` bei F=60..180 | hd_state.log:768, 952, 1136, 1320, 1504 |
| Geometrie | `camX=1376 ... room=1280x480 ... xstart=344` | hd_state.log:769 |
| Vordergrundanteil | `fg=1326080/1326080 (100.0%)` | hd_state.log:771 (und F=90..180) |
| Kostuem 0146 | `actor=5 costume=0146 cel=1 pos=(-1376,0) surf=2560x1920 blit=1184x1920` | hd_state.log:774 (und F=90..180) |
| Aufnahme | 0 h/r-Paare, `HD_DUMP_SEQ ... keine einzige Aufnahme ... (Raum 25, Aufnahme scharf=0)`, rc=1 | run.log:434-435 |

Der laengere Kontrolllauf bestaetigt den Zustand bis F=300: `room=25 hdRoom=87`,
`fg=100.0%`, Kostuem 0146 weiter vorhanden (`run_autoshots/hd_state.log:2059-2073`).

**Ersatzlauf ueber `HD_AUTO_SHOTS`:** 15 Paare geschrieben, **alle `raum87_cam320`**,
**0 Paare mit Raum 25** (`autoshots/`). Das Kontrollpaar
`s000_raum87_cam320.ppm`/`r000_raum87_cam320.ppm` hat Korrelation **0,969** und
**15,28 %** Pixel ueber der Schwelle 25. Die vorhandene Paarbildung funktioniert also,
sie liefert nur den Titelraum 87, nicht die Banjo-Szene.

**Sichtprobe des sichtbaren Fensters** (`screens/full_s1.png`, Fenster 640x480 bei
+960+720): Mittel R 130,4 / G 85,8 / B 49,2; Korrelation zur 8-Bit-Referenz
`room25-8bit.png` R -0,010 / G -0,196 / B -0,229, zur HD-Referenz R -0,005 / G -0,166 /
B -0,208. Das Fenster zeigt nicht die Raum-25-Szene. Im Log ist das Inventar offen
(`FRAMESTATE ... inv=1`) und das Inventarbrett als Raumobjekt 114 gelistet
(`ROOM OBJ ... inventory-bg-object`); der braune, ueber die Laufzeit identische
Bildschirminhalt passt dazu.

Der Anker aus #27 ist in diesem Lauf nicht messbar: ohne h/r-Paar gibt es keine
Bildflaeche, an der er geprueft werden koennte. Belegt ist nur der HD-Kostuenzugriff
0146 mit Flaeche 2560x1920 und Blit 1184x1920 (Tabelle oben).

## 4. Laufen die Raumskripte im Normalweg?

Im Log gibt es nach dem Laden **keine** Raum-25-Dialogzeile und **keinen** Wechsel nach
Raum 22. Alle `JEV SAY`-Zeilen stammen aus der Titelszene vor dem Laden (F<=13).
Raum 25 hat laut Disasm die SCRP 213..217; SCRP 0 (id 213) beginnt mit
`o6_loadRoom { 22 }` (`room25_scripts_disasm.txt:3949ff`). Ein Ablauf dieses Skripts
haette den Raum gewechselt. Das ist ein **Indiz**, dass der Restore den Actor-Schnappschuss
setzt, die Raumskripte aber nicht wie ein Raumeintritt startet; sicher belegt ist nur die
fehlende Wirkung (kein Raumwechsel, keine Dialoge) im 320-Frame-Lauf.

## 5. Urteil

- **Im Normalweg nicht als HD-Szene sichtbar/messbar:** Raum 25 wird geladen, aber
  `hdRoom` bleibt 87 und der Vordergrund ist zu 100 % 8-Bit. Es entsteht kein h/r-Paar
  fuer Raum 25; die Banjo-Szene ist in diesem Pfad nicht gegen die 8-Bit-Seite messbar.
- **Kein neuer Fix:** Ohne Normalframe bleibt die Entscheidung „Sprung-Artefakt oder
  Szenenaufbau“ aus 46a offen. Die Sprungframe-Zahlen (R -0,015 / G 0,201 / B 0,331)
  werden durch diesen Lauf weder bestaetigt noch widerlegt.
- **Naechster konkreter Schritt (nicht in diesem Auftrag):** den Load-Pfad im Fork so
  erfassen, dass der geladene Raum seine HD-Ebene laedt (Raumwechsel beim Restore), dann
  denselben Slot 0 ohne Sprung messen.

## 6. Dateien

```
Befund              reports/konform/BEFUND_46b.md
Nachrechnung        reports/konform/issue46b/measure_46b.py
Messwerte           reports/konform/issue46b/messung_46b.txt
Lauf-Skripte        reports/konform/issue46b/run_normalweg.sh
                    reports/konform/issue46b/run_autoshots.sh
                    reports/konform/issue46b/run_screens.sh
Normalweg-Logs      reports/konform/issue46b/run/{run.log,hd_state.log}
Kontroll-Logs       reports/konform/issue46b/run_autoshots/{run.log,hd_state.log}
Ersatz-Paare        reports/konform/issue46b/autoshots/  (15x raum87, 0x raum25)
Sichtproben         reports/konform/issue46b/screens/full_s1.png (Fenster 640x480)
Slot-Beleg 46a      reports/konform/issue46a/probe_saves_logs/{run.log,hd_state.log}
Raumskripte         reports/konform/issue46a/room25_scripts_disasm.txt
```
