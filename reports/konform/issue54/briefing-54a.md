# Auftrag: Issue #54 – Raumobjekte verschwinden beim Oeffnen des Inventars

Lane: `/opt/data/worktrees/comi-c`, Branch `fix/lane-c54a` (neu von `origin/main` = `343f6083`).

Ein Ziel: Urteil je genanntem Objekt (Raum 22 Fass, Raum 26 Oel, Raum 14 Plaque):
verschwindet es beim Inventaroeffnen auch im 8-Bit-Original (Vorlagenverhalten,
kein Engine-Fehler) oder nur im HD-Komposit (Engine-Fehler)? Danach Sichtseite
`reports/sicht/54/` mit `meta.json` und `index.html`.

Vorgehen laut Auftrag:
1. Branch, `reports/konform/issue54/`, Befund + Briefing, Geruest-Commit.
2. Raum 14 ohne neuen Spielstart aus vorhandenen Dumps
   (`reports/konform/issue53/af/`): Plaque-Rechteck `(512,376,48x40)` in
   `r00069` vs `r00084` (8-Bit) und `h00084` gegen `h00069`/Hintergrund (HD).
3. Raum 26 mit einem eigenen Lauf: `--savepath` eigenes Verzeichnis,
   `HD_LOAD_SLOT=16`, `HD_TRACE_DRAW=1 HD_TRACE_ACTORS=1 HD_DUMP_SEQ=1
   HD_DUMP_REF=1 HD_CAPTURE_INV=1 HD_EXIT_AFTER=140`, Inventar per FIFO `inv`
   oder `i`, Dumps nach `reports/konform/issue54/run26/`. IDs `669`/`678`
   geschlossen vs offen, 8-Bit und HD getrennt.
4. Raum 22 (Fass): nur wenn vorhandener Spielstand ohne Zusatzbau dorthin
   fuehrt; sonst als Grenze nennen.
5. Sichtseite `reports/sicht/54/`: `8bit.png`/`hd.png` mit offenem Inventar,
   `8bit_zu.png`/`hd_zu.png` geschlossen, optional `diff.png`; `meta.json` im
   Schema von `reports/sicht/53/meta.json`; `index.html` per
   `/opt/data/local/comi-hd-repo/venv/bin/python /opt/data/projects/comi-hd/autopilot/sicht_html.py reports/sicht/54`.
6. Befund fertigstellen: Zahlen je Objekt und Ebene, Zaehlbefehl, Urteil,
   Grenzen. Ein negatives Ergebnis (Vorlagenverhalten) ist vollwertig.

Randbedingungen: nur im Lane-Verzeichnis arbeiten, nichts loeschen,
Produktionspack `hd/` und `release/linux/saves` nicht anfassen,
`scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat` nicht committen/zuruecksetzen,
keine Zahl ohne nachrechenbaren Befehl, kein Push/Merge/Issue-Schluss.
