# BEFUND Schluss 51 – Raum 13 am heutigen main frisch gegengemessen

**Status:** Frischer Raum-13-Lauf auf `origin/main` `1a567301` (Branch
`build/schluss-51c`), Produktionspack, kein Code-/Asset-/Schaltereingriff.
Auswertung mit derselben Methode wie `issue51p/measure_fenster.py` (Luma
`0.299R + 0.587G + 0.114B`, Zielfenster `(608,455)-(736,591)` im
1280x960-Dump, 8-Bit-Flaeche `x[304,368) y[227.5,295.5)` flaechengewichtet).
Auswertung: `reports/konform/issue51c/measure_fenster.py`,
Ergebnis: `reports/konform/issue51c/fenster.csv` (120 Zeilen).

**Lauf (frisch, eigener Ordner, nichts ueberschrieben):**
Lane `comi-build`, Laufverzeichnis `run/issue51c/`, Dumps im getrennten
Rohdump-Ordner `/opt/data/cache/scratch/opencode/issue51c_dumps` (untracked).
`HD_DUMP_SEQ=1 HD_CAPTURE_ROOM=13 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1
HD_TRACE_DRAW=1 HD_EXIT_AFTER=120`, `--boot-param=13`, Produktionspack
(`run/issue51c/vardir/hd` -> `/opt/data/local/comi-hd-repo/release/linux/hd`,
84/84 Kostueme 0063 vorhanden), Exit 0.
Anmerkung zur Umgebung: `Xvfb` und `ccache` sind in dieser Umgebung nicht
installiert; gebaut wurde ueber `build-lane.sh`/`flock`/`make -j1` mit einem
lokalen `ccache`-Passthrough, der Lauf headless mit `SDL_VIDEODRIVER=dummy`
(Software-Komposit, gleiche Dump-Groessen 1280x960 / 640x480).

**Masse und Zuordnung:** 120 `h`/`r`-Paare (`h00000.ppm`/`r00000.ppm` bis
`h00119.ppm`/`r00119.ppm`), alle `h` 1280x960, alle `r` 640x480, `cam.txt`
120/120 `0 0 640x480`, `frames.txt` Dump `d` -> `frame=d+1 arm=0` (Dump 5 ->
Frame F=5). Periodizitaet der Dumps byte-identisch +48: h 72/72, r 72/72;
+24: h 0/96. Genau eine DRAW-Zeile (Actor 17, Kostuem 0063) je Log-Frame
0..119. Cel 67: F=5 (Dump 5, 53, 101); Cel 57: F=9 (Dump 9, 57, 105);
Cel 19 (Kontrolle): F=6,7,8 (und 54..56, 102..104).

## Vorher/Nachher-Tabelle

| Kennzahl (HD minus 8-Bit, gewichtet) | Vorher 51p (200 Paare) | Heute 51c (120 Paare) |
|---|---:|---:|
| Paare | 200 | 120 |
| min | −2,108 (Cel 65) | −2,108 (Cel 65) |
| max | −1,031 (Cel 19) | −1,031 (Cel 19) |
| Median | −2,021 | −2,017 |
| Paare mit \|Diff\| > 25 | **0** | **0** |
| Cel 67 | −2,062 (n=5), HD 92,790 / r 94,852 | −2,062 (n=3), HD 92,790 / r 94,852 |
| Cel 57 | −2,025 (n=4), HD 93,218 / r 95,244 | −2,025 (n=3), HD 93,218 / r 95,244 |
| Cel 19 (Kontrolle) | −1,074 bis −1,031 (n=14) | −1,074 bis −1,031 (n=9) |
| HD-Sprung 67→19 (Dump 5→6) | +1,043 | +1,043 |
| HD-Sprung 19→57 (Dump 8→9) | −0,874 | −0,874 |

Gegen den alten Fehlerstand (51h/51f): Cel-67/57-Fenster HD 119,329 / 120,881
und Differenz +24,477 / +25,638; heute 92,790 / 93,218 und −2,062 / −2,025,
kein Sprung > +20. Sen-sitivitaet der y-Rundung unveraendert: max 0,276
(abdeckend) / 0,284 (innen). Die Asset-Ebene aus 51o bleibt 0/84 auffaellig
(Schwelle +10; eigene Nachzaehlung: 84 Zeilen). Kein Code, kein `getenv`
(`gfx.cpp` = 21), kein neues `-D`, keine Assets geaendert.

## Ergebnis

Die frische Messung reproduziert 51p exakt und bestaetigt: der gemeldete
+25-Luma-Sprung im Nebelobjekt `pmnz303/swa` ist mit dem heutigen
Produktionspack nicht mehr messbar (0 Paare |Diff| > 25, Median −2,017).
Die parallele Lane `schluss-51b` hatte #51 nicht geschlossen; #51 wird mit
diesem Beleg geschlossen.

**Naechster Schritt:** Keine weitere Aenderung an #51; offene Issues auf
`main` sinken mit dem Schliessen von 13 auf 12 (41b war bereits geschlossen).
