# Issue #60: Zwischenbild beim Raumwechsel 30->29 je Frame (frischer Lauf 2026-12-19)

- Lane: `sicht60-zwischen`, Worktree `/opt/data/worktrees/comi-w1`, Raum 29, Fenster `0,0,1280,960` (hd.png/8bit.png 1280x960).
- Aufnahme (Lauf 2, nachdem Lauf 1 mit `SICHT_CMD_WARTE=4` den Wechsel 30->29 bei F=10 zu frueh hatte):
  `SICHT_OUT="$PWD/reports/sicht/60-zwischen" SICHT_CMD_FILE="$PWD/reports/sicht/60-zwischen/wechsel.cmds" SICHT_CMD_WARTE=9 SICHT_CMD_DELAY=2 SICHT_FRAMES=110 SICHT_TICKS=360 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1 HD_DUMP_MAX=300 bash /opt/data/projects/comi-hd/autopilot/sicht.sh 60 29` (SDL_VIDEODRIVER=dummy; sicht.sh setzt HD_DUMP_SEQ=1, die Frame-Takt-Variablen werden durchgereicht; Doku `docs/DEBUG-FEATURES.md`: `HD_CAPTURE_FRAME=1` + `HD_CAPTURE_STEP=1` = jeder komponierte Frame, `HD_DUMP_MAX=300` hebt die 200er-Grenze).
- Log-Beleg (`wechsel.log` aus `run/hd_state.log` Lauf-2-Block und `run.log`): `F=0 ROOM CHANGE entering room 29` (Start), `F=24 room 30` (`ROOM 30 queued for frame 24`), `F=44 room 29` (`ROOM 29 queued for frame 44`). Wechsel 30->29 also bei F=44/F=45. `sicht_cmd.log` enthaelt `room 30`, `room 29` beider Laeufe (Lauf 1 verworfen, gleiche Befehlsfolge).
- Dump-Serie `seq/frames.txt`: 116 h-/r-Paare, Dump-Schritt 1 Frame, lueckenlos F=1..116 (idx 0..115). Klassifikation: F=1..24 Raum 29 (Start), F=25..44 Raum 30 (20 Frames), F=45..116 Raum 29 (72 Frames).

## Schwellen

- Rauminhalt je Frame: HD-Bild und 8-Bit-Bild getrennt auf 160x120 verkleinert, Korrelation gegen HD-Referenz F=40 (Raum 30) und F=80 (Raum 29). Raumtreffer bei Korrelation > 0,90; **Zwischenbild**, wenn keine der beiden Referenzen > 0,90 ist. Jeder Frame erreicht mindestens 0,994 zu genau einer Referenz und -0,167 zur anderen; kein Zwischenbild-Frame.
- HD gegen 8-Bit im Fenster 0,0,1280,960: r (640x480) LANCZOS auf 1280x960; "verschiedener Pixel" = Summe |R,G,B| > 25; mittlere RGB-Differenz = Mittel je Kanal (Summe/3). Auffaelligkeits-Schwelle nach Vorgabe z.B. mittlere Differenz > 12 oder Pixelanteil > 2 %. Kein Frame erreicht mittlere Differenz > 12 (6,36..6,70); der Pixelanteil liegt raumbedingt immer ueber 2 % (Raum 30: 20,16..20,20 %; Raum 29 normal: 18,59..18,66 %; periodische Bursts 19,67..19,69 %).
- Periodische 3-Frame-Bursts in Raum 29 (erhoehte HD-vs-8-Bit-Differenz, Abstand 18 Frames): F=14..16, F=58..60, F=76..78, F=94..96, F=112..114 (241721..241976 px, 19,67..19,69 %, Mittel 6,670..6,698). Schon im Start-Raum 29 vorhanden und nach dem Wechsel wiederholt; kein Wechselartefakt.

## Tabelle F=20..69 (50 Frames lueckenlos um den Wechsel; F=44 Raum 30 -> F=45 Raum 29)

| idx | F | Rauminhalt | Pixel HD vs 8-Bit (Summe>25) | Anteil | Mittlere RGB-Diff | Korr. HD vs Raum 30 | Korr. HD vs Raum 29 |
|---:|---:|---|---:|---:|---:|---:|---:|
| 19 | 20 | 29 | 228711 | 18.61 % | 6.385 | -0.166 | 0.996 |
| 20 | 21 | 29 | 229028 | 18.64 % | 6.390 | -0.166 | 0.996 |
| 21 | 22 | 29 | 228942 | 18.63 % | 6.386 | -0.166 | 0.996 |
| 22 | 23 | 29 | 228632 | 18.61 % | 6.383 | -0.166 | 0.996 |
| 23 | 24 | 29 | 228640 | 18.61 % | 6.384 | -0.166 | 0.996 |
| 24 | 25 | 30 | 247702 | 20.16 % | 6.393 | 0.999 | -0.166 |
| 25 | 26 | 30 | 248242 | 20.20 % | 6.398 | 1.000 | -0.166 |
| 26 | 27 | 30 | 247699 | 20.16 % | 6.373 | 1.000 | -0.165 |
| 27 | 28 | 30 | 248241 | 20.20 % | 6.399 | 1.000 | -0.166 |
| 28 | 29 | 30 | 248175 | 20.20 % | 6.397 | 1.000 | -0.166 |
| 29 | 30 | 30 | 247986 | 20.18 % | 6.387 | 1.000 | -0.166 |
| 30 | 31 | 30 | 248014 | 20.18 % | 6.388 | 1.000 | -0.166 |
| 31 | 32 | 30 | 248010 | 20.18 % | 6.388 | 1.000 | -0.166 |
| 32 | 33 | 30 | 248091 | 20.19 % | 6.392 | 1.000 | -0.166 |
| 33 | 34 | 30 | 248046 | 20.19 % | 6.391 | 1.000 | -0.166 |
| 34 | 35 | 30 | 248193 | 20.20 % | 6.396 | 1.000 | -0.166 |
| 35 | 36 | 30 | 248173 | 20.20 % | 6.396 | 1.000 | -0.166 |
| 36 | 37 | 30 | 248200 | 20.20 % | 6.398 | 1.000 | -0.166 |
| 37 | 38 | 30 | 248242 | 20.20 % | 6.398 | 1.000 | -0.166 |
| 38 | 39 | 30 | 247699 | 20.16 % | 6.373 | 1.000 | -0.165 |
| 39 | 40 | 30 | 248241 | 20.20 % | 6.399 | 1.000 | -0.166 |
| 40 | 41 | 30 | 248175 | 20.20 % | 6.397 | 1.000 | -0.166 |
| 41 | 42 | 30 | 247986 | 20.18 % | 6.387 | 1.000 | -0.166 |
| 42 | 43 | 30 | 248014 | 20.18 % | 6.388 | 1.000 | -0.166 |
| 43 | 44 | 30 | 248010 | 20.18 % | 6.388 | 1.000 | -0.166 |
| 44 | 45 | 29 | 228760 | 18.62 % | 6.389 | -0.166 | 1.000 |
| 45 | 46 | 29 | 228805 | 18.62 % | 6.384 | -0.166 | 1.000 |
| 46 | 47 | 29 | 228918 | 18.63 % | 6.362 | -0.166 | 0.999 |
| 47 | 48 | 29 | 228961 | 18.63 % | 6.384 | -0.166 | 1.000 |
| 48 | 49 | 29 | 228613 | 18.60 % | 6.376 | -0.166 | 1.000 |
| 49 | 50 | 29 | 228726 | 18.61 % | 6.379 | -0.166 | 1.000 |
| 50 | 51 | 29 | 228461 | 18.59 % | 6.381 | -0.166 | 1.000 |
| 51 | 52 | 29 | 228465 | 18.59 % | 6.382 | -0.166 | 1.000 |
| 52 | 53 | 29 | 229131 | 18.65 % | 6.392 | -0.166 | 1.000 |
| 53 | 54 | 29 | 229056 | 18.64 % | 6.389 | -0.166 | 1.000 |
| 54 | 55 | 29 | 228910 | 18.63 % | 6.386 | -0.166 | 1.000 |
| 55 | 56 | 29 | 228911 | 18.63 % | 6.388 | -0.166 | 1.000 |
| 56 | 57 | 29 | 229047 | 18.64 % | 6.396 | -0.166 | 1.000 |
| 57 | 58 | 29 | 241916 | 19.69 % | 6.694 | -0.167 | 0.999 |
| 58 | 59 | 29 | 241824 | 19.68 % | 6.670 | -0.167 | 0.998 |
| 59 | 60 | 29 | 241866 | 19.68 % | 6.692 | -0.167 | 0.999 |
| 60 | 61 | 29 | 228688 | 18.61 % | 6.382 | -0.166 | 1.000 |
| 61 | 62 | 29 | 228802 | 18.62 % | 6.386 | -0.166 | 1.000 |
| 62 | 63 | 29 | 228613 | 18.60 % | 6.377 | -0.166 | 1.000 |
| 63 | 64 | 29 | 228611 | 18.60 % | 6.379 | -0.166 | 1.000 |
| 64 | 65 | 29 | 228916 | 18.63 % | 6.385 | -0.166 | 1.000 |
| 65 | 66 | 29 | 228847 | 18.62 % | 6.381 | -0.166 | 1.000 |
| 66 | 67 | 29 | 228525 | 18.60 % | 6.377 | -0.166 | 1.000 |
| 67 | 68 | 29 | 228529 | 18.60 % | 6.379 | -0.166 | 1.000 |
| 68 | 69 | 29 | 228606 | 18.60 % | 6.391 | -0.166 | 1.000 |

## Befund Zwischenbild

- F=44 ist Raum 30, F=45 ist Raum 29; dazwischen liegt kein Dump-Frame. **0 von 116 Frames** zeigen einen Zwischenzustand (weder HD noch 8-Bit); Bilddauer **0 Frames / 30 = 0,00 s**.
- Das frueher belegte gehaltene Zwischenbild aus `reports/konform/issue60/run_switch` (`f0062..f0072`, 11 Display-Video-Frames bei 30 fps = 0,37 s) wird mit Dump-Schritt 1 nicht als gerenderter Spiel-Frame reproduziert. Die alte Beobachtung stammt aus einer 30-fps-Displayaufnahme; dieser Dump-Lauf erfasst nur vollstaendig komponierte HD-/8-Bit-Frames. Das ist der Befund, kein Gate-Erfolg fuer ein Zwischenbild.

## Sichtpaar, Gate und Score

- Paarwahl: kein Zwischenbild-Frame vorhanden; gewaehlt wurde F=45 (`h00044.ppm/r00044.ppm`), der erste Frame nach dem Wechsel 30->29. Korrelation 0,9769, 228760 Pixel ueber 25 (18,62 %), mittlere RGB-Differenz 6,389 (Summe RGB 19,17), Fenster 0,0,1280,960; `ausrichtung.txt` beginnt `sicher`; kein `Ersatzpaar`-Feld; `meta.json:room` 29, `stand` 2026-12-19; `seq/` geloescht.
- Vision-Abnehmer (`harness/vision_gate.py gate --issue 60 --raum 29 --fenster 0,0,1280,960 --frage "Zeigt das rechte HD-Bild in diesem Frame einen Zwischenzustand (Stehenbleiben oder Mischung aus altem und neuem Raum), der im linken 8-Bit-Bild fehlt?" --sicht reports/sicht/60-zwischen`): Exitcode 0, Status `bestanden`, beide Modelle mehrheitlich `nein` (Gegenprobe 3/3 nein; Primaer 2/3 nein, eine Stichprobe `ja` wegen eines zusaetzlichen weissen Symbols/X im oberen linken Bereich, Region [152,100,40,40], nicht wegen Zwischenzustand). Kein Zwischenbild-Gate-Erfolg behauptet; Belege `vision_gate/ergebnis.json`, `vision_gate/montage.png`.
- Score-Lauf `/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py` am 2026-12-19T01:05:51Z: **COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien**; PSP matched 5/5, SSIM 0.9922 (nur Kontext).
- Grenzen: Dump-Schritt 1 ist die hoechste Frequenz; ein Display-Hold/Tearing zwischen zwei komponierten Frames ist mit Dumps nicht sichtbar. Kein Code/Fix, `hd/` und Saves unveraendert; Issue #60 bleibt OPEN, Abnahme bei Kolja ueber `index.html`.
