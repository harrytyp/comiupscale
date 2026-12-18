# Befund Issue #32 – die zwei Screenshots und der HD-Video-Pfad

Stand 2026-12-18, Branch `issue32-zuordnung` auf `origin/main` `80c70cb3`.
Kein Build, keine Emulation, kein Renderlauf. Keine Code- oder Doku-Aenderung
(`README.md`/`setup_wizard/`/`launcher/` sind #40); nur Befund und die zwei
heruntergeladenen Bilder in diesem Ordner.

## 1. Die zwei Screenshots

Beide Bilder wurden aus dem Issue-Text #32 geladen (GitHub-Attachment-URLs,
`curl -fsSL`), Dateinamen und Hashes:

```
reports/konform/issue32/bild1_90ba34e8.png  2352x1650  3.783.636 Byte
sha256 67232863376931ba5c4e9dd8b4744daac173f15ef769e628ef1316e2880e6103
reports/konform/issue32/bild2_c1e1d9b3.png  2525x1583  3.978.389 Byte
sha256 dc7bed9e5e0afb09c6c7e67fa4db61b7dd4134b0ee465ef9efc394a4a9a8bda9
```

Gegenprobe gegen `reports/rooms/raumliste.csv` (liegt im Arbeitsstand unter
`/opt/data/projects/comi-hd/reports/rooms/raumliste.csv`; im Branch selbst
nicht versioniert) und das Bilderkatalog `raum_009.png` / `raum_087.png`.
Zusaetzlich steht im Issue #32 (Kommentar harrytyp, 2026-12-05) eine
unabhaengige SIFT-Zuordnung: `90ba34e8` trifft `0009_cannon.png` mit 828
guten Treffern (naechster Raum 64), `c1e1d9b3` trifft `0087_easyhard.png`
mit 1607 Treffern (naechster Raum 122).

### Bild 1 – `bild1_90ba34e8.png` – Raum 009 (Kanone)

- Sichtbar: Innenraum eines Holzschiffs mit Kanone auf Lafette links, einem
  Haufen Kanonenkugeln in der Mitte, zwei Figuren (rothaariger Mann mit
  Augenklappe am Zuendseil, blonder Guybrush vor der Tuer rechts) und dem
  weissen X-Fadenkreuz-Cursor oben links.
- Raum: **raum_009** – `raumliste.csv`: `raum_009;Zwei Figuren stehen im
  Innenraum eines Schiffes mit Kanone und Kugeln.;wasser=nein;figuren=ja;kategorie=innen`.
  Gegenprobe: Kanone, Kugelhaufen, Schiffsinne­nraum und beide Figuren
  stimmen mit `raum_009.png` ueberein; die Figuren stehen nur anders im Raum
  (Spielzustand), Hintergrund und Objekte sind dieselbe Szene.
- Fehler im Bild: Der HD-Hintergrund ist scharf, aber Figuren, Kanone/Objekte
  und der Cursor sind grob pixelig in 8-Bit-Aufloesung darueber gezeichnet;
  an Tau/Objekten liegen gruene/weisse Kantenartefakte. Das ist der alte
  Zustand "nur HD-Hintergruende laden, HD-Charaktere/Objekte fehlen" aus
  den ersten Kommentaren zu #32 (v0.0.71–v0.0.73), deckungsgleich mit dem
  geschlossenen **#4** ("8-bit actors visible behind HD assets") und fuer die
  Kanten mit **#7** (weisser Rand) / **#31** (Ringing). Keines der vier im
  Briefing genannten Issues #36/#60/#63/#59 passt (weder Text hinter Objekt,
  noch Raumwechsel-Glitch, noch Mort/Alligator in Raum 30) -> **neu/alt,
  kein neues Issue noetig**; in v0.0.75 laut Kommentar in #32 behoben.

### Bild 2 – `bild2_c1e1d9b3.png` – Raum 087 (Schwierigkeitsbildschirm)

- Sichtbar: Der Schwierigkeitsbildschirm als grosses gruenes Holzschild mit
  Piratenschaedel-Motiv vor dunklem Hintergrund, Titelzeilen "The Curse of
  Monkey Island / Being a Tale of Swashbuckling Adventure" und der
  Mega-Monkey-Variante; links davor steht das Schwert-/Dolch-Symbol mit
  ausgefranstem weiss/grau/schwarzem Rand und einzelnen Sprenkeln/Woelkchen
  um die Klinge und am Griff.
- Raum: **raum_087** – `raumliste.csv`: `raum_087;Holzschild-Menü mit
  Piratensymbol vor dunklem Hintergrund.;wasser=nein;figuren=nein;kategorie=menue`.
  Gegenprobe: `0087_easyhard.png` und `raum_087.png` zeigen genau dieses
  Holzschild mit Schaedel; das Schwert ist nicht im Hintergrund, sondern ein
  separat gezeichnetes Cursor-/Objekt-Element (Vergleich `hd/backgrounds/0087_easyhard.png`
  gegen `hd/objects/0087_easyhard-choice-object_*.png`).
- Fehler im Bild: Die Klingen-/Cursor-Kanten tragen einen ausgefransten
  weissen/schwarzen Saum mit Alpha-Sprenkeln, das Schild selbst ist HD und
  unabhaengig davon sauber. Das deckt sich mit **#7** (weisser Rand aus
  Asset-Nachbearbeitung, geschlossen), **#31** (Ringing an harten Kanten,
  geschlossen) bzw. **#34** (Alpha-Sprenkel in Objekttexturen, offen);
  der Sonderfall "Schwert-Cursor im Schwierigkeitsbildschirm" ist in
  `docs/STATUS.md:50` als eigener UI-/Cursor-Pfad notiert und wurde unter
  #32 selbst als Frage an Kolja gestellt (`reports/sicht/32/`, `32d/`).
  Keines von #36/#60/#63/#59 ist deckungsgleich -> **neu** im Sinne der
  Viererliste; Einordnung als Schwert-Cursor-/Asset-Kantenthema (#32/#34).

Hinweis zur Abgrenzung: #36 ("Text hidden behind HD objects") stammt nicht
aus diesen zwei Bildern, sondern aus einem spaeteren Kommentar-Anhang in #32
(`9c80d9c2...`, Raum 9 mit Dialogtext hinter der Kanone); #37 ("Inventory
glitch") aus einem weiteren Kommentar-Anhang (`72743dd6...`, Raum 9 mit
offenem Inventar). Die zwei Issue-Bilder selbst zeigen das nicht.

## 2. HD-Videos: Ablage, Lesestelle und Luecke in der Anleitung

### Wo das Spiel sucht

`grep -n` in `scummvm/fork/engines/scumm/`:

```
hd_video_player.cpp:103:  Common::FSNode videoDir(hdPathFromString(hdResolveVideoDir()));
hd_video_player.cpp:111:  Common::FSNode mp4File = videoDir.getChild(baseName + ".mp4");
hd_video_player.cpp:116:  mp4File = videoDir.getChild(lower + ".mp4");
hd_video_player.cpp:121:  mp4File = videoDir.getChild(upper + ".mp4");
hd_video_player.cpp:125:  Common::String lastTry = videoDir.getPath().appendComponent(baseName + ".mp4").toString('/');
hd_path.h:104:            static inline Common::String hdResolveVideoDir() {
hd_path.h:112:              return hdPathFromString(ConfMan.get("hd_path", candidates[i])).join("videos").toString('/');
hd_path.h:119:            return parent.appendComponent("hd").join("videos").toString('/');
smush_player.cpp:1281:      Common::Path mp4Path = hdPathFromString(hdResolveVideoDir());
smush_player.cpp:1293:      Common::String mp4Filename = baseName + ".mp4";
smush_player.cpp:1298:      mp4Filename = upper + ".mp4";
```

Also: Verzeichnis `<hd_path>/videos`, ohne `hd_path` das Geschwisterverzeichnis
`hd/videos` neben `game/`; Dateiname ist der SAN-Basisname als `<SAN>.mp4`
(Original-, Klein-, Grossschreibung; Tabelle mappt `SINKSHP` -> `SINKSHIP`,
`hd_video_player.cpp:89-100`). Ein `.ia.mp4`-Nebenfile wird nie gesucht.

### Wie die Anleitung das Aufstellen beschreibt

`grep -rn` in `README.md` und `setup.sh`:

```
README.md:277:### 3. 4K Cutscenes (Optional)
README.md:280:Extract into `hd/videos/`. Without these, cutscenes play in original SD.
README.md:33:- 🎬 **HD videos**, optional AI-upscaled cutscenes downloaded into `hd/videos/` (not in the repo)
README.md:118:- **Extras:** 4K cutscenes from archive.org into `hd/videos` with selection, resume,
setup.sh:174:    mkdir -p "$OUTPUT_DIR/hd/videos"
setup.sh:186:            curl -L -o "$OUTPUT_DIR/hd/videos/$fname" "$IA_BASE/$fname"
```

Dagegen ist der in `README.md:202-206` als "One command downloads, verifies
and unpacks everything that is missing" beschriebene Weg
`bash scripts/install.sh --holen` **ohne Videos**: `scripts/assets_manifest.txt`
hat keinen Video-Eintrag (nur `backgrounds`, `objects`, `objects_layers`,
`fonts`, `costumes`; `grep -n "video" scripts/assets_manifest.txt` = kein
Treffer in den Eintrag-Zeilen), und `scripts/install.sh` prueft nur Engine,
HD-Texturen, `hd/audio` und Spieldaten.

**Legt ein Frischsetup nach Anleitung die Videos heute dort ab?**
Ja fuer den manuellen README-Schritt 3 ("Extract into `hd/videos/`") und fuer
den Entwickler-Wrapper `setup.sh` (schreibt nach `$OUTPUT_DIR/hd/videos/$fname`);
nein fuer den in `README.md:202-206` als Ein-Befehl-Weg genannten
`scripts/install.sh --holen`, der gar keine Videos holt (dann bleibt
`hd/videos` leer).

### Warum sie trotzdem nicht nutzbar sind – der fehlende Anleitungsschritt

`hd_video_player.cpp` spawnt kein internes Videoabspielmodul, sondern ein
externes **`ffmpeg`**:

```
hd_video_player.cpp:140:  Common::String ffmpegPath = "ffmpeg";
hd_video_player.cpp:141:  if (ConfMan.hasKey("ffmpeg_path", "comi"))
hd_video_player.cpp:142:    ffmpegPath = ConfMan.get("ffmpeg_path", "comi");
hd_video_player.cpp:145:  // ── Windows: CreateProcess + pipe ──────────────────
hd_video_player.cpp:147:    "%s -i \"%s\" -vf scale=2560:1920:flags=bilinear -f rawvideo -pix_fmt rgba -an -loglevel error -",
hd_video_player.cpp:177:    BOOL result = CreateProcessA(...);
hd_video_player.cpp:197:    "%s -i \"%s\" -vf scale=2560:1920:flags=bilinear -f rawvideo -pix_fmt rgba -an -loglevel error -",
hd_video_player.cpp:200:    _hdPipePosix = (void*)popen(cmd.c_str(), "r");
smush_player.cpp:1307:      warning("HD: Video %s laesst sich nicht starten (ffmpeg im PATH?), 8-Bit-Rueckfall", ...);
```

`ffmpeg` wird nur aus `PATH` genommen oder aus dem Config-Key `ffmpeg_path`
in der Domain `comi`; fehlt es, schlaegt der Start fehl und der SMUSH-Spieler
faellt still auf 8-Bit zurueck (`smush_player.cpp:1307`). In `README.md` und
`setup.sh` steht **kein Wort**, dass fuer die HD-Videos ein `ffmpeg` im PATH
(oder `ffmpeg_path` in `scummvm.ini`) noetig ist: der einzige ffmpeg-Hinweis
in `README.md:299` betrifft die optionale CD-Musik-Konvertierung, und
`setup.sh` fragt/installiert/erwaehnt ffmpeg nicht (grep ohne Treffer).
Zweiter, kleinerer Beobachtungspunkt: `setup.sh:177-186` laedt aus der
archive.org-Liste auch die `.ia.mp4`-Derivate (laut Metadaten 30 mp4-Eintraege
= 15 echte `<SAN>.mp4` + 15 `.ia.mp4`), die das Spiel nie auswaehlt; das
stoert nicht, ist aber toter Ballast.

Kurz gesagt: Ablageort (`hd/videos/<SAN>.mp4`) stimmt bei README-Schritt 3
und `setup.sh`, der fehlende Punkt in der Anleitung ist das externe
`ffmpeg` (PATH oder `[comi] ffmpeg_path`), plus der Ein-Befehl-Installer, der
Videos gar nicht erst mitnimmt.

## 3. Fragen (max. 5 Zeilen)

1. Sollen die zwei Altbefunde aus #32 (Bild 1 als in v0.0.75 behobener
   8-Bit-Fallback #4, Bild 2 als Schwert-Cursor-/Kantenbefund #32/#34) so
   stehen bleiben, oder Bild 2 als eigenes Issue "Schwert-Cursor im
   Schwierigkeitsbildschirm" abspalten?
2. Soll #40 in der README/Installation den ffmpeg-Hinweis fuer Videos und
   den fehlenden Video-Eintrag im Ein-Befehl-Weg nachziehen (diese Lane hat
   README/launcher/setup_wizard nicht angefasst)?

## Score

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`:
`COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien` (Stand
2026-12-18T18:46:45Z).
