# BEFUND 21 – 4K-Videos in der spanischen Fassung

**Ergebnis:** Die Videoauswahl ist im Code sprachunabhaengig: sie benutzt den
SAN-Basisnamen, den das Spielskript liefert. Gefunden und behoben wurde aber ein
echter Pfadfehler: Der Videopfad suchte `hd_path` fest in der Config-Domain
`comi` (und `hd_trace` ebenso), waehrend der Rest des HD-Codes die **aktive
Ziel-Domain** benutzt. Ein lokalisiertes Ziel wie `comi-es` laedt deshalb
Hintergruende und Kostueme aus seinem `hd_path`, die Videos aber nicht. Genau das
passt zur Meldung "alles ausser den Videos". Der Fehler ist mit einem
Spanish-artigen Ziel `comi-es` vorher/nachher belegt. Spanische Spieldaten liegen
auf diesem Rechner nicht; die exakten spanischen SAN-Namen werden nicht
behauptet, sondern ueber die Reporter-Logs abgefragt (Abschnitt 5).

## 1. Wie der Fork Videos laedt

Der Aufruf kommt aus dem V8-Skript-Opcode: der Dateiname steht als String im
Skript und wird ohne Sprachlogik weitergereicht.

- `scummvm/fork/engines/scumm/script_v8.cpp:1076-1082`
  (`o8_startVideo()` ruft `_splayer->play((const char*)_scriptPointer, 12)`).
- `scummvm/fork/engines/scumm/smush/smush_player.cpp:1244`
  `SmushPlayer::play(const char *filename, ...)`; es gibt keinen
  Sprachparameter und keine Sprachverzweigung.
- `smush_player.cpp:1253-1262` prueft zuerst, ob genau dieser Name im
  Spiel-Resource-Archiv liegt; fehlt er, bricht der Pfad mit
  `SmushPlayer::play() File not found <name>` ab.
- `smush_player.cpp:1264-1273` fragt danach den HD-Ersatz ab
  (`HdVideoPlayer::hasVideo(filename)`) und meldet bei vorhandenem
  `videos/`-Ordner ohne Treffer
  `HD: kein Video fuer <name> im Ordner videos/ - 8-Bit-Rueckfall`.
- `hd_video_player.cpp:83-128` (`hasVideo`): entfernt die Endung, wendet die
  Umbenennung `SINKSHP` → `SINKSHIP` an (`89-101`) und sucht
  `<base>.mp4` exakt, klein und gross (`110-122`).
- `smush_player.cpp:1274-1296` baut denselben Namen nochmals fuer den
  ffmpeg-Aufruf; `1302-1305` faellt bei ffmpeg-Fehler auf 8-Bit zurueck.
- `hd_video_player.cpp:54-60` ist der Trace-Schalter; er wurde mit dem Fix
  ebenfalls auf die aktive Domain umgestellt.

## 2. Sprachabhaengigkeit

**Dateinamen:** Der Videocode selbst kennt keine Sprache. Es gibt kein
Sprachkuerzel, kein `_language`, kein `es` und keine sprachabhaengige
Fallback-Reihenfolge in `SmushPlayer::play` oder `HdVideoPlayer::hasVideo`.
Der einzige `_language`-Zugriff in der SMUSH-Datei betrifft hebraeische
Untertitel-Ausrichtung (`smush_player.cpp:657`), nicht den Dateinamen.
Der Name kommt ausschliesslich aus dem Spielskript
(`script_v8.cpp:1079`), also aus den Spieldaten der jeweiligen Fassung.

**Pfad war sprach-/domainabhaengig (der Fehler):** Der uebrige HD-Code loest
`hd_path` ueber die aktive Ziel-Domain auf, mit `comi`/`comi-de` als
Rueckfall (`scummvm/fork/engines/scumm/scumm.cpp:1005-1030`). Vor dem Fix
ignorierten Videos das:

```
hd_video_player.cpp (vorher)  ConfMan.hasKey("hd_path", "comi")
smush_player.cpp     (vorher)  ConfMan.hasKey("hd_path", "comi")
```

Ein Ziel `comi-es` mit `hd_path` in seiner eigenen Sektion bekam damit fuer
Hintergruende/Kostueme den richtigen Pfad, fuer Videos aber den
Geschwisterordner `./hd` bzw. gar keinen. Zusaetzlich warf der Trace-Aufruf
`ConfMan.getBool("hd_trace", "comi")` bei fehlender Domain `comi` einen
ConfigManager-Fehler (siehe `domain_before.log` Zeilen 39-43; das ist der
aeltere, nicht der isolierte Videotest).

**Der 4K-Pack selbst** (archive.org `COMI_4k`, im README des Packs verlinkt)
enthaelt 15 MP4s, alle nach englischen SAN-Basisnamen, 2880x2160. Liste in
`reports/konform/issue21/video_pack_list.txt`; Auszug:

```
BBSAN.mp4, CURSERNG.mp4, FG010GP.mp4, FINALE.mp4, KIS030.mp4,
LAVARIDE.mp4, LIFTCRSE.mp4, MORESLAW.mp4, NEWBOOTS.mp4, OPENING.mp4,
SB010.mp4, SB020.mp4, SINKSHIP.mp4, WRECKSAN.mp4, ZAP010.mp4
```

Wenn die spanischen Skripte andere SAN-Basisnamen liefern, findet `hasVideo`
keine MP4 und es greift der 8-Bit-Rueckfall; die Logzeile nennt dann den
gesuchten Namen. Das ist eine Daten-/Pack-Frage, keine Sprachverzweigung im
Code, und wird ohne spanische Daten nicht als Ursache behauptet.

## 3. Kontrolllauf mit vorhandenen Daten

Es gibt auf diesem Rechner kein `hd/videos/` im Produktionspack. Fuer den
Soll-Zustand wurde deshalb **eine echte Datei aus dem verlinkten 4K-Pack**
(`FG010GP.mp4`, 2880x2160, 1.69 s, 3.257.318 Bytes) in ein temporaeres
HD-Verzeichnis gelegt; die uebrigen HD-Ordner waren Symlinks auf den
Produktionspack. Nichts am Produktionspack wurde geaendert.

Lauf mit echtem 4K-Clip (`reports/konform/issue21/control_after.log`):

```
WARNING: hd_trace: HD_SMUSH_TEST=FG010GP.SAN!
WARNING: hd_trace: SMUSH-HD-Video fuer FG010GP.SAN: gefunden!
WARNING: HD video: playing ./hd/videos/FG010GP.mp4 at 2560x1920!
WARNING: hd_trace: SMUSH FG010GP.SAN beendet: angezeigt=4 gelesen=4 quellbilder=30 (speed=12, hdvideo=1)
```

Damit ist der Soll-Zustand belegt: Datei wird gefunden, ffmpeg dekodiert
(`gelesen=4`), HD-Pfad ist aktiv (`hdvideo=1`), Ausgabe 2560x1920.

Gegenprobe "Pack mit `videos/`, aber diese Datei fehlt"
(`reports/konform/issue21/control_missing.log`):

```
WARNING: hd_trace: SMUSH-HD-Video fuer FG010GP.SAN: nicht gefunden!
WARNING: HD: kein Video fuer FG010GP.SAN im Ordner videos/ - 8-Bit-Rueckfall!
WARNING: hd_trace: SMUSH FG010GP.SAN beendet: angezeigt=6 gelesen=0 quellbilder=30 (speed=12, hdvideo=0)
```

Das ist die Signatur, die der Reporter in seinem Log sehen muss, wenn der
spanische Skriptname im Pack nicht vorkommt.

## 4. Fix und Vorher/Nachher

Geaendert:

- `hd_path.h:96-120`: neue `hdResolveVideoDir()` loest wie
  `ScummEngine::init()` erst die aktive Domain, dann `comi`, `comi-de`,
  `comi-es`, dann den Geschwisterordner `hd/videos`.
- `hd_video_player.cpp:103-104`: `hasVideo()` benutzt diese Auflösung.
- `smush_player.cpp:1275-1277`: auch der ffmpeg-Pfad benutzt dieselbe Auflösung.
- `hd_video_player.cpp:54-60`: `hd_trace` wird in der aktiven Domain gelesen und
  nur bei vorhandenem Key abgefragt, kein ConfigManager-Fehler mehr.

Isolierter Vorher/Nachher-Lauf mit Ziel `comi-es`, `hd_path` nur in
`[comi-es]`, kein `hd`-Geschwisterordner; derselbe echte 4K-Clip:

| Lauf | Log | entscheidende Zeilen |
|---|---|---|
| vorher | `reports/konform/issue21/domain_before_fixed.log` | `SMUSH-HD-Video fuer FG010GP.SAN: nicht gefunden!` / `angezeigt=7 gelesen=0 ... hdvideo=0` |
| nachher | `reports/konform/issue21/domain_after_fixed.log` | `SMUSH-HD-Video fuer FG010GP.SAN: gefunden!` / `playing /opt/data/tmp/issue21_hd/videos/FG010GP.mp4 at 2560x1920` / `angezeigt=3 gelesen=3 ... hdvideo=1` |

Zusaetzlich lief der normale `[comi]`-Fall nach dem Fix unveraendert
(`control_after.log`, Pfad `./hd/videos/FG010GP.mp4`, `hdvideo=1`).

Build im Lane-Verzeichnis:

```
bash /opt/data/projects/comi-hd/autopilot/build-lane.sh \
  /opt/data/worktrees/comi-c/scummvm/fork/build-x11
```

Ergebnis `BUILD=0`, `LINK scummvm`.

## 5. Was der Reporter schicken soll

Ohne spanische Daten kann die exakte Datei nicht genannt werden. Diese
Materialliste entscheidet den Fall eindeutig:

1. **Log des Intros** (Start bis nach dem ersten Video), mit Debuglevel:
   ```
   scummvm --debuglevel=1 --path=<spielverzeichnis> <zielname>
   ```
   Zusaetzlich in der Ziel-Sektion der `scummvm.ini` `hd_trace=1` setzen.
   Daraus bitte die Zeilen mit `HD: kein Video fuer`, `HD video: playing`,
   `File not found`, `SMUSH-HD-Video`, `hd_trace:` und `ConfigManager::get`
   schicken.
2. **Dateiliste des Videopacks:**
   `find <hd_path>/videos -maxdepth 1 -type f -printf '%f\n' | sort`
   (oder unter Windows `dir <hd_path>\videos`).
3. **Dateiliste der Spielvideos:**
   `ls RESOURCE/*.SAN` bzw. `dir RESOURCE\*.SAN` im Spielverzeichnis.
4. **Die Ziel-Sektion** aus der `scummvm.ini` (Pfade duerfen gekuerzt sein),
   damit sichtbar ist, in welcher Domain `hd_path` steht und ob `hd_trace`
   gesetzt ist.
5. **Spielstand/Auswahl:** welche Sprache in Steam gewaehlt ist und ob die
   spanische Fassung eigene `RESOURCE`-Dateien mitbringt.

Aus Punkt 1 und 2 ergibt sich direkt, ob (a) der spanische SAN-Name im Pack
fehlt, oder (b) der Videopfad noch in der falschen Domain sucht. Mit dem Fix
aus Abschnitt 4 ist (b) fuer Ziele wie `comi-es` behoben; (a) bleibt eine
Pack-Ergaenzung durch MP4s mit den spanischen SAN-Basisnamen.

## 6. Ablage

- Logs und Configs: `reports/konform/issue21/`
  (`control_after.log`, `control_missing.log`, `domain_before_fixed.log`,
  `domain_after_fixed.log`, `video_pack_list.txt`, die beiden `.ini`).
- Der 4K-Clip wurde nur unter `/opt/data/tmp/issue21_hd/` benutzt, nicht im
  Produktionspack.
