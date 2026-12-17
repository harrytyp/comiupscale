# Textur-Updates: der Prozess

Verbindlich für jede Änderung an ausgelieferten Texturen (Hintergründe, Objekte, Objektebenen,
Kostüme, Schriften). Ziel: der Nutzer lädt nie ein Paket neu, das er schon hat, und jede Änderung
kommt über den Updater an, ohne dass jemand Dateien von Hand kopiert.

## Regeln

1. **Kein Paket neu bauen, wenn sich nur Dateien ändern.** Ein Änderungspaket enthält genau die
   geänderten Dateien, meist wenige Kilobyte bis Megabyte. 922 MB Upload für zwei Dateien ist ein
   Fehler, nicht Gründlichkeit.
2. **Ganze Pakete nur bei einem Schnitt:** neuer Basispack, neue Ordnerstruktur, oder wenn sich
   mehr als etwa ein Drittel aller Dateien ändert. Dann eine neue Version im
   `scripts/assets_manifest.txt` eintragen und die Änderungspakete darauf aufbauen.
3. **Jedes Änderungspaket wird geprüft, bevor es als fertig gilt:** Download in ein leeres Ziel,
   Prüfsummenvergleich der getauschten Dateien, zweiter Lauf zeigt „angewendet: 0".
4. **Prüfsummen sind Pflicht.** Das ZIP trägt eine `SHA256SUMS`, und das Manifest trägt die
   SHA-256 des ZIP selbst. `patch_apply.sh` bricht bei Abweichung ab.
5. **Sichtprüfung gehört dazu.** Jede Texturänderung bekommt eine HTML in Originalauflösung mit
   Vorher/Nachher aus dem laufenden Spiel, nicht nur ein Datei-Diff. Ablauf:
   `skills/comi-hd/references/visual-review-html.md`.
6. **Nichts löschen.** Alte Releases und Assets bleiben liegen, solange Kolja sie nicht freigibt.
7. **Pipeline zuerst.** Tritt derselbe Fehler bei mehreren Dateien auf, wird die Ursache in der
   Pipeline behoben und ein Prüfschritt ergänzt, nicht jede Datei einzeln gereppt.

## Ablauf in fünf Schritten

```bash
# 1. Datei(en) im Release-Verzeichnis ersetzen (und im Produktionspack, wenn beides getrennt ist)
cp neu.png release/linux/hd/costumes/…

# 2. Manifest der ausgelieferten Assets fortschreiben
.venv-upscale/bin/python scripts/asset_manifest.py

# 3. Änderungspaket bauen, Release anlegen, Manifest fortschreiben (ein Befehl)
bash scripts/release_patch.sh hd_assets_v1.0.10 \
     --notiz "Kurz, was getauscht wurde und welches Issue" \
     -- costumes/LFLF_0013_AKOS_0063_aframe_9.png costumes/LFLF_0013_AKOS_0063_aframe_10.png

# 4. Gegenprobe in ein leeres Ziel
T=$(mktemp -d)
bash scripts/install.sh --aktualisieren --ziel "$T"
md5sum "$T/hd/costumes/<datei>" release/linux/hd/costumes/<datei>   # muss gleich sein
bash scripts/install.sh --aktualisieren --ziel "$T"                 # muss "angewendet: 0" melden

# 5. Commit und Push
git add scripts/patches_manifest.txt docs/asset-manifest.txt
git commit -m "assets: <was> getauscht (<issue>)"
```

## Wer was liest

- Nutzerweg ist der Launcher (`launcher/`, `docs/LAUNCHER.md`). Er führt den
  HD-Versionskatalog `hd_versions.json` mit Rezepten und die Update-/Patch-Dienste
  (`launcher/src/services/catalog.rs:436`, `launcher/src/services/catalog.rs:1048`,
  `launcher/src/services/patch.rs:386`, `launcher/src/services/updater.rs:1005`).
  Auf diesem Stand sind die Screens Setup, Packs und Update noch nicht an echte
  Läufe verdrahtet (`reports/launcher/phase32-bericht.md:97-100`,
  `reports/launcher/phase51-report.md:82-86`,
  `reports/launcher/phase52-report.md:100-102`,
  `reports/launcher/phase53-report.md:93-95`).
- Bis diese Screens verdrahtet sind, bleibt die dokumentierte Gegenprobe der
  bestehende Entwickler-Wrapper `scripts/install.sh` (deprecated, aber
  funktionsfähig; `scripts/install.sh:2-4`): `--holen` installiert,
  `--aktualisieren` zieht nur Änderungspakete. Die Knöpfe **Texturen holen** und
  **Texturen aktualisieren** gehören zur ebenfalls deprecated Entwickler-GUI
  `setup_wizard/gui.py` (`reports/launcher/phase83-report.md:12-13`) und rufen
  dieselben Befehle auf (`scripts/install.sh:40-43`).
- Angewendete Pakete stehen in `<ziel>/hd/.patches`, damit nichts doppelt geladen wird.
- Fehlt ein Änderungspaket im Manifest, kommt es nie an. Die Zeile ist der Auslieferungsschalter.
- Eine neue Texturversion wird im Launcher-Katalog nur `complete: true`, wenn ihr
  Rezept in `scripts/patches_manifest.txt` steht und
  `scripts/generate_release_catalog.py` alle Assets prüft; sonst bleibt sie als
  `complete: false` sichtbar (`reports/launcher/phase54-report.md:12-26`,
  `reports/launcher/phase54-report.md:132-135`).

## Grenzen

- Änderungspakete ersetzen nur Dateien. Gelöschte Dateien entfernt der Updater nicht.
- Für Videos und Musik gilt derselbe Weg, sie liegen aber in eigenen Paketen.
- Ein Änderungspaket ist kein Rollback. Zurück geht es nur über ein neues Paket mit dem alten Stand.
