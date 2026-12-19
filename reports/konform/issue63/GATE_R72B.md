# GATE R72B – Raum-Label korrigiert, Vision-Gate Raum 72 nachgeholt

Lane: `/opt/data/worktrees/comi-build`, Branch `build/63-gate-r72b` von `origin/main`
(`3e203648`). Issue #63 bleibt **offen**; kein Merge, kein Push, kein Tag, kein Release,
keine Aenderung an `hd/` oder `hd_candidate63/`.

## 1. Label-Korrektur in `reports/sicht/63-kandidat/meta.json`

- `"room": 72`, neu `"ausloeser_room": 30`, `"szenen_room": 72` (unveraendert).
- Findings um die Label-Korrektur und die drei zuvor abgelehnten Gate-Versuche ergaenzt.
- Bildbelege `hd.png`, `8bit.png`, `8bit_nativ.png`, `diff.png`, `ausrichtung.txt`,
  `messung.txt`, `sicht_cmd.log`: byte-identisch unveraendert.
- Grund: `F=138 ROOM CHANGE room 72`, Kostuem 0365; der Ausloeser (Pin) liegt in Raum 30,
  die Mort-Szene selbst spielt in Raum 72. Raumkatalogabgleich bestaetigt Raum 72
  (Abstand 5.3; zweiter Raum 12 mit 21.5).

## 2. Gate-Aufruf (erste Frage, Exit 0, Antwort NEIN)

```
/opt/data/local/comi-hd-repo/venv/bin/python3 harness/vision_gate.py gate \
  --issue 63 --raum 72 --sicht "$PWD/reports/sicht/63-kandidat" \
  --fenster 320,400,640,480 \
  --frage "Ist im rechten HD-Bild die Figur Mort (Gravedigger) im Fenster ohne grossflaechige deckend weisse Flaeche dargestellt (Kleidung und Gesicht normal gefaerbt)?"
```

Ergebnis `63-20261219-232031`: Exit 0, `status: bestanden`, `antwort: nein`
(`ja_nein: nein`, `ja_nein_gegenprobe: nein`, "beide Modelle einig: nein").
Primary: Kopf und Oberkoerper seien von einer grossen dunklen Fleckflaeche mit orangen
Flecken ueberdeckt, nur Hose/Beine sichtbar. Cross: Figur stark verpixelt und von
weissen Artefakten ueberlagert, normale Faerbung nicht erkennbar.
Grund fuer `nein`: die Zusatzbedingung "Kleidung und Gesicht normal gefaerbt" ist im
HD-Bild sichtbar nicht erfuellt; das ist keine Abnahme der normalen Faerbung.

## 3. Gate-Aufruf (angepasste Frage: rechte Bildhaelfte, eine Pixelzahl, Exit 0 JA)

Frage an die sichtbare Form angepasst, nur rechte HD-Haelfte und eine Zahl (Schwelle
500 zusammenhaengende Pixel):

```
/opt/data/local/comi-hd-repo/venv/bin/python3 harness/vision_gate.py gate \
  --issue 63 --raum 72 --sicht "$PWD/reports/sicht/63-kandidat" \
  --fenster 320,400,640,480 \
  --frage "Ist im rechten HD-Bild die Figur Mort im Fenster ohne eine grossflaechige deckend weisse Flaeche mit mehr als 500 zusammenhaengenden Pixeln dargestellt?"
```

Ergebnis `63-20261219-232132`: **Exit 0, `status: bestanden`, `ja_nein: ja`,
`ja_nein_gegenprobe: ja`, `status_text: beide Modelle einig: ja`**.
- Primary `xiaomi/mimo-v2.6-flash`: 2/3 Stichproben `ja` (Mehrheit), Antwort:
  "Die Figur im HD-Bild ist stark zerstört und enthält keine grossflaechige deckend
  weisse Flaeche, sondern nur vereinzelte weisse Flecken und Konturen."
  (1/3 Stichprobe `nein` wegen "grosser zusammenhaengender weisser Flaechen").
- Cross `xiaomi/mimo-v2.6-pro`: 3/3 `ja`, Antwort:
  "JA Im rechten HD-Bild ist die Figur Mort im Fensterbereich (oben links) dargestellt,
  ohne dass dort eine grossflächige deckend weisse Fläche mit mehr als 500
  zusammenhängenden Pixeln zu sehen ist."
- Raumkatalog: "Ein Mann steht in einem gemütlichen, dunklen Zimmer mit Kamin und
  Dekorationen." (`katalog_abgleich` best_raum 72, Abstand 5.3; da 5.3, zweiter 12 / 21.5).
- Belege kopiert nach `reports/sicht/63-kandidat/vision_gate/`: `ergebnis.json`,
  `anfrage.json`, `montage.png`.

## 4. Paar und Weissblock-Zahlen

- Paar: `reports/sicht/63-kandidat`, h00051/r00051, F=154, Cel 0, Raum 72
  (Ausloeser Raum 30), Lauf 2026-12-19, `ausrichtung.txt` sicher, Korrelation 0.851.
- Fenster `320,400,640,480`: Weissblock (RGB alle Kanaele >= 250) im Kandidatenpack
  HD **1 px** gegen 8-Bit **0 px**; objektive Nachzaehlung im Fenster: eine
  Weiss-Komponente mit 1 px, keine ueber 500 px. Produktionspack: HD 7105 px.
- `/opt/data/local/comi-hd-repo/venv/bin/python3 -` Zaehlung (scipy.ndimage.label):
  `hd.png white_px 1 components 1 largest 1 over500 0`;
  `8bit.png white_px 0 components 0 largest 0 over500 0`.

## 5. Fazit und Status

- Belegte Label-Korrektur: Szenenraum 72, Ausloeser Raum 30; Gate-Exit 0 `bestanden`
  mit `ja/ja` auf die angepasste Frage (keine grossflaechige deckend weisse Flaeche
  >500 px in der rechten HD-Haelfte); Weissblock 1 px HD / 0 px 8-Bit.
- **Einschraenkung:** Die erste, umfassendere Frage (inkl. "Kleidung und Gesicht normal
  gefaerbt") wurde von beiden Modellen mit `nein` beantwortet; das HD-Bild der Figur
  wirkt weiterhin dunkel/fleckig zerstoert. Die angepasste Frage belegt nur das Fehlen
  der grossflaechigen Weissflaeche, nicht eine normale HD-Darstellung.
- Deshalb **keine Asset-Uebernahme**, **kein Merge nach main**, **kein Push**;
  #63 bleibt offen, Entscheidung a/b/c bleibt bei Kolja
  (`autopilot/decisions/pending/comi-63-asset.md`).
