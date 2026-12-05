# BEFUND 53g – Warum bleibt das Inventarbrett in Raum 9 zu?

Stand: Branch `fix/lane-b53g` auf `origin/main` = `0a73ed8e` (05.12.2026).
Frage: Enthaelt das **8-Bit-Bild** in Raum 9 (Slot 4) das Inventarbrett
ueberhaupt, oder wirft das HD-Gate (`visiblePixels > sw*sh/4`, `gfx.cpp:3341-3356`)
es faelschlich weg? Kein Fix in diesem Lauf; nur env-gated Logging.

## Ergebnis in einem Satz

**(b) Das 8-Bit-Bild in Raum 9 enthaelt das Brett nicht** – die Taste `i` aendert
das 8-Bit-Bild nicht (0 geaenderte Pixel am ersten Bild nach dem Druck), der
Brett-Objektbereich 640x472 bleibt bei `vis=35760` von `need=75520` (11,8 % statt
25 %) und `INVBOARD overlay` laeuft 0-mal; damit oeffnet das Spiel das Inventar in
Raum 9 gar nicht, #53 ist dort kein Rendering-Regress.

## Messaufbau

- Engine nur um zwei env-gated `hdPrintf`-Zeilen erweitert (keine Logik):
  - `gfx.cpp:3342-3345` – `INVBOARD obj114 vis=... sw=... sh=... need=... invActive=... invOpen=... room=... userPut=... frame=...`
    direkt vor dem Gate `visiblePixels > sw * sh / 4`.
  - `gfx.cpp:4879-4882` – `INVBOARD overlay deferred=1 ...` als Gegenprobe, dass
    der spaete Overlay-Schritt (`:4878`) laeuft. Beides nur unter
    `getenv("HD_TRACE_INVBOARD")`.
- Build: `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11` (inkrementell, Link ok).
- Skript: `reports/konform/issue53/run_53g.sh <slot> <room> [close]` (Kopie von
  `run_53f.sh`, zusaetzlich `HD_TRACE_INVBOARD=1` und Zielordner
  `run_53g_slot<slot>`; `HD_DUMP_SEQ=1`/`HD_CAPTURE_INV=1` wie 53f).
- Repro (copy-paste):
  ```bash
  cd /opt/data/worktrees/comi-b
  bash reports/konform/issue53/run_53g.sh 99 14 close   # Raum 14, Slot 99
  bash reports/konform/issue53/run_53g.sh 4 9           # Raum 9, Slot 4
  ```
- Das 8-Bit-Bild ist die `r*.ppm`-Spur aus `HD_DUMP_SEQ`: sie wird bei
  `gfx.cpp:5441` aus `vs->getBasePtr(sdX, sdTop)` geschrieben
  (`hdDumpReference(rpath, ...)`), waehrend `h*.ppm` bei `:5418` die
  HD-Komposition `_hdComposite` ist. Dass `r*.ppm` das Brett traegt, belegt der
  Raum-14-Kontrolllauf: `r00026` (Brett offen) vs. `r00027` (nach 1. `i`
  geschlossen) = 152815 geaenderte Pixel im Brettbereich, `r00026` vs. `r00029`
  (nach 2. `i` wieder offen) = 0.

## Rohzahlen (mit `grep -ac` nachzaehlbar)

Im jeweiligen Laufverzeichnis:

```bash
for k in 'INVKEY key ascii=105' 'path=key' 'area=4' 'area=3' 'INVKEY call' \
         'INVBOARD obj114' 'INVBOARD overlay' 'inv-board' 'inv=1'; do
  printf '%-22s %s\n' "$k" "$(grep -ac "$k" hd_state.log)"; done
printf '%-22s %s\n' 'FRAMESTATE' "$(grep -ac FRAMESTATE hd_state.log)"
printf '%-22s %s\n' 'dumps/h*.ppm' "$(ls dumps/h*.ppm | wc -l)"
printf '%-22s %s\n' 'dumps/r*.ppm' "$(ls dumps/r*.ppm | wc -l)"
```

| Groesse | Slot 99 / Raum 14 (`close`) | Slot 4 / Raum 9 |
|---|---:|---:|
| `INVKEY key ascii=105` | 2 | 2 |
| `path=key` / `area=4` | 2 / 2 | 2 / 2 |
| `area=3` | 0 | 0 |
| `INVKEY call` | 3 | 1 |
| `INVBOARD obj114` (Logzeilen) | 283 | 193 |
| `INVBOARD overlay` | **187** | **0** |
| `inv-board` (`step2.6c`) | **7** | **0** |
| `inv=1` (FRAMESTATE-Zeilen) | **186** | **0** |
| `FRAMESTATE` | 283 | 193 |
| `dumps/h*.ppm` (`r*.ppm`) | 39 (39) | 35 (35) |

`INVBOARD obj114` – haeufigster Wert je Raum (und Spanne):

```bash
# Raum 14
grep -ao 'INVBOARD obj114 vis=[0-9]* sw=[0-9]* sh=[0-9]* need=[0-9]* invActive=[01] invOpen=[01]' hd_state.log | sort | uniq -c | sort -rn | head
# Raum 9
grep -ao 'INVBOARD obj114 vis=[0-9]* sw=[0-9]* sh=[0-9]* need=[0-9]* invActive=[01] invOpen=[01]' hd_state.log | sort | uniq -c | sort -rn | head
```

| Groesse | Raum 14 | Raum 9 |
|---|---:|---:|
| `vis` (Hauptwert, Anzahl) | 152704 (85×), dazu 0 (87×) und Aufbauwerte 97520–135024 | 35760 (101×), Spanne 0–37024 |
| `sw` / `sh` | 378 / 472 | 640 / 472 |
| `need = sw*sh/4` | 44604 | **75520** |
| `invActive` | 1 (bei `vis=152704`) | **0** (immer) |
| Gate `vis > need` | **ja** (152704 > 44604) | **nein** (35760 < 75520) |

Rohzeilen um den Tastendruck (`grep -aE 'INVKEY key ascii=105|INVKEY input area=4' hd_state.log`):

```
# Raum 14 (Slot 99)
F=225 INVKEY key ascii=105 keycode=105 userPut=120 mks=0 room=14
F=225 INVKEY input area=4 val=105 mode=1 script=32 room=14 path=key
F=234 INVKEY key ascii=105 keycode=105 userPut=120 mks=0 room=14
F=234 INVKEY input area=4 val=105 mode=1 script=32 room=14 path=key
# Raum 9 (Slot 4)
F=117 INVKEY key ascii=105 keycode=105 userPut=120 mks=0 room=9
F=117 INVKEY input area=4 val=105 mode=1 script=32 room=9 path=key
F=126 INVKEY key ascii=105 keycode=105 userPut=120 mks=0 room=9
F=126 INVKEY input area=4 val=105 mode=1 script=32 room=9 path=key
```

`INVBOARD obj114` direkt vor/nach der Taste (Raum 9, unveraendert bei `frame=117`
und `frame=126`):

```
F=117 INVBOARD obj114 vis=35760 sw=640 sh=472 need=75520 invActive=0 invOpen=0 room=9 userPut=120 frame=117
F=126 INVBOARD obj114 vis=35760 sw=640 sh=472 need=75520 invActive=0 invOpen=0 room=9 userPut=120 frame=126
```

`inv`-Zustand (FRAMESTATE, nur Wechsel):

```
# Raum 14
t=3169  inv=0
t=12617 inv=1   # beim Laden offen
t=29243 inv=0   # nach Taste 1 (F=225)
t=30230 inv=1   # nach Taste 2 (F=234)
# Raum 9
t=3119  inv=0   # danach kein Wechsel
```

## 8-Bit-Bild nach der Taste (Pixelvergleich)

Bildnummern aus `dumps/frames.txt`: Raum 9 `r00019`=frame 114 (vor der Taste),
`r00020`=frame 119 (nach Taste 1 bei F=117), `r00022`=frame 129 (nach Taste 2
bei F=126), `r00024`=frame 134. Raum 14 `r00026`=frame 222 (Brett offen),
`r00027`=frame 227 (nach Taste 1, zu), `r00029`=frame 237 (nach Taste 2, offen).

```bash
python3 reports/konform/issue53/run_53g_diff.py \
  reports/konform/issue53/run_53g_slot4/dumps/r00019.ppm \
  reports/konform/issue53/run_53g_slot4/dumps/r00020.ppm
# ... analog fuer die anderen Paare
```

| Paar (8-Bit `r*.ppm`) | geaenderte Pixel | Bounding-Box |
|---|---:|---|
| Raum 9: `r00019`→`r00020` (nach Taste 1) | **0** | – |
| Raum 9: `r00019`→`r00022` (nach Taste 2) | **62** | (170,154,180,167) |
| Raum 9: `r00019`→`r00024` | 1709 | (244,286,318,386) |
| Raum 14: `r00026` (offen)→`r00027` (zu) | **152815** | (4,0,377,464) |
| Raum 14: `r00026` (offen)→`r00029` (offen) | 0 | – |

Das Brettobjekt 114 belegt 640x472 = 302080 Pixel (in HD 2560x1888, Faktor 4).
Ein offenes Brett erzeugt in Raum 14 eine 152815-Pixel-Aenderung im Brettbereich.
In Raum 9 aendert die Taste am ersten Bild danach **0** Pixel; die kleinen
Aenderungen (62 px in 11x14, 1709 px in 75x101) liegen nicht im Brettformat.
Die `vis`-Werte in Raum 9 schwanken zudem frame-weise (33024–37024, meist 35760),
also ist der gezaehlte Vordergrund animierter Rauminhalt, kein statisches Brett.

## Auswertung

1. **Der Tastendurchreichen-Pfad ist in Raum 9 intakt** (2× `key ascii=105`,
   `path=key`, `area=4`, `script=32`), wie in 53f. Die Engine-Dispatch ist nicht
   die Ursache.
2. **Das Gate sieht in Raum 9 gar kein Brett:** `vis=35760 < need=75520`
   (11,8 % < 25 %), `invActive=0`, ueber alle 193 Logzeilen; `INVBOARD overlay`
   und `inv-board` bleiben 0.
3. **Das 8-Bit-Bild bestaetigt das:** Nach der Taste aendert sich das
   8-Bit-Bild (`r*.ppm`) nicht. Das Brett wird vom Spiel in Raum 9 also nicht
   gezeichnet, bevor die HD-Schicht ueberhaupt ins Spiel kommt. Das HD-Gate
   wirft damit kein vorhandenes Brett weg.

## Urteil

In Raum 9 enthaelt das 8-Bit-Bild das Inventarbrett **nicht** (`vis=35760` von
`need=75520`, 8-Bit-Bild nach der Taste unveraendert); das Spiel oeffnet das
Inventar in Raum 9 gar nicht, #53 ist dort kein Rendering-Regress.

## Offene Frage

Warum oeffnet Script 32 / der Raum-9-Zustand das Inventar nicht, obwohl Taste
`i` mit `area=4 val=105 script=32` ankommt? Ist das in Raum 9 bewusst gesperrt
(z. B. Cutscene-/Sequenzzustand) oder ein Skript-/Zustandsfehler? Das ist der
naechste Ansatzpunkt; in diesem Lauf nicht angefasst.

## Dateien

```
Befund   reports/konform/BEFUND_53g.md
Skript   reports/konform/issue53/run_53g.sh
Diff     reports/konform/issue53/run_53g_diff.py
Logs     reports/konform/issue53/run_53g_slot99/{hd_state.log,run.log,dumps/}
         reports/konform/issue53/run_53g_slot4/{hd_state.log,run.log,dumps/}
8-Bit    reports/konform/issue53/run_53g_slot4/dumps/r00019.ppm (vor Taste)
         reports/konform/issue53/run_53g_slot4/dumps/r00020.ppm (nach Taste 1)
         reports/konform/issue53/run_53g_slot4/dumps/r00022.ppm (nach Taste 2)
         reports/konform/issue53/run_53g_slot99/dumps/r00026.ppm (Raum 14 offen)
         reports/konform/issue53/run_53g_slot99/dumps/r00027.ppm (Raum 14 zu)
         PNGs: reports/konform/issue53/run_53g_slot4/8bit_r000*.png
```
