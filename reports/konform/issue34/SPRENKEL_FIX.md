# Issue #34 – Alpha-Sprenkel geglaettet schliessen (Kandidaten, hd/ unberuehrt)

Stand 2026-12-19, Branch `fix34-alpha-sprenkel` (Basis `ba07beca`), Rolle coder.
Ergebnis: Kleine Alpha-0-Inseln (`< 64 px`, 8er-Nachbarschaft, nicht am Rand) werden im
bestehenden Alpha-/Maskenpfad jetzt **geglaettet** geschlossen (Median bzw. Mittelwert der
bekannten 8er-Nachbarschaft, schichtweise von aussen nach innen) statt per naechstem
Einzelwert. Die Messung ueber alle 982 Produktionsobjekte geht von 239 Dateien / 34590
Sprenkelpixeln (bzw. 112 / 33009 oberhalb der Issue-Meldegrenze >= 32 px) auf **0/0**.
Grosse gewollte Innenloecher bleiben unveraendert, `hd/` wurde nicht beschrieben.

## 1. Ort der Alpha-Erzeugung (belegt im Code)

- Masken-/Objektpfad: `scripts/fix_mask_alpha.py` holt den Maskenindex ueber
  `mask_index()` (`scripts/mask_index.py`, Import in `scripts/fix_mask_alpha.py:39`) und
  setzt Alpha in `process()` (`scripts/fix_mask_alpha.py:149-193`, besonders die
  Masken-/Objekt-Alpha-Berechnung `alpha_new` ab `:177`). Der Schliess-Schritt sitzt direkt
  danach in `scripts/fix_mask_alpha.py:190-193` (Objekt-/Ebenenpfad `:283-284`).
- Upscale-Pfad: `scripts/upscale_esrgan.py:296-299` (binaere SCUMM-Maske) und
  `scripts/upscale_esrgan.py:329-332` (Chaikin-Kontur) schliessen die Inseln im
  `alpha_4x` vor dem RGB-Nullen und vor dem Schreiben.
- Sammeleinstieg fuer vorhandene PNGs/Kandidaten: `scripts/fill_alpha_speckles.py:93-101`
  (`repariere_nur_alpha`, nur Alpha, RGB bytegleich) mit CLI `--alpha-only --method median|mean`
  (`scripts/fill_alpha_speckles.py:152-155`).

## 2. Aenderung (Glaettungsstufe)

- `scripts/alpha_speckles.py:135-177`: `_glaette_inseln()` fuellt die Lochmaske schichtweise
  mit dem Median (`methode="median"`, Standard) oder Mittelwert (`methode="mean"`) der
  bereits bekannten 8-Nachbarn. `schliesse_kleine_alpha_inseln()` (`:180-197`) nutzt diese
  Stufe; Loecher >= `max_hole` und randberuehrende Bereiche bleiben unberuehrt. RGB wird nie
  veraendert.
- Kein neuer `getenv`-Schalter, kein neues `-D`, kein neuer Literalname, keine Aenderung an
  C++/Fork-Code.
- Warum der Median: er erhaelt Kanten; auf weichen Masken entstehen Zwischenwerte statt eines
  harten Sprungs auf 255. Die 982 gelieferten Objekttexturen sind allerdings alle binaer
  (Alpha nur 0/255), daher ist der Nachbarwert dort 255 und es entstehen 0 Zwischenwerte
  (siehe Abschnitt 4).

## 3. Messung ueber alle 982 Objekttexturen

Regel wie im Issue: Alpha == 0, zusammenhaengend in 8er-Nachbarschaft, nicht am Bildrand,
Flaeche `< 64 px`. Quelle gelesen aus `/opt/data/local/comi-hd-repo/hd/objects` (nur lesend).
Werkzeug: `reports/konform/issue34/glaettung_issue34.py`, Rohwerte:
`reports/konform/issue34/glaettung_messung.txt` und `glaettung_messung.csv` (982 Zeilen).

| Metrik | Vorher | Nachher |
|---|---:|---:|
| Dateien mit Sprenkeln (alle) | 239 | **0** |
| Sprenkelpixel (alle) | 34590 | **0** |
| Dateien mit Sprenkeln (Meldegrenze >= 32 px/Datei) | 112 | **0** |
| Sprenkelpixel (Meldegrenze >= 32 px/Datei) | 33009 | **0** |
| geaenderte Dateien / Pixel | – | 239 / 34590 |
| grosse Innenloecher (>= 64 px) | 280 | **280** |

Die Issue-Baseline 113 / 33051 ist der fruehere Stand; im heutigen Produktionspack fehlen
davon 42 px in `0016_gross-chicken-object_0000.png` (siehe `BEFUND_ALPHA_SPRINKEL.md`),
deshalb 112 / 33009 vorher. Beide Zaehlungen sind nachher 0 / 0.

Gegenprobe grosse gewollte Loecher (`glaettung_messung.csv`):

| Datei | grosse Loecher vor/nach | groesstes Loch vor/nach | Sprenkel vor -> nach |
|---|---:|---:|---:|
| `0019_stage-broken-dishes_0000.png` | 27 / 27 | 4801 / 4801 px | 961 / 2875 px -> 0 / 0 |
| `0037_lc-plank-plank_0001.png` | 20 / 20 | 5254 / 5254 px | 1101 / 2283 px -> 0 / 0 |
| `0087_foreign-placard-object_0000.png` | 0 / 0 | 0 / 0 | 3960 / 6477 px -> 0 / 0 |
| `0012_treasure-flotation-device_0000.png` | 10 / 10 | 1297 / 1297 px | 701 / 2440 px -> 0 / 0 |

## 4. Kanten nicht gehaertet (Messung)

- Harte 0/255-Uebergaenge im gesamten Alpha (4er-Nachbarschaft, Summe alle 982):
  **vorher 1.103.599 -> nachher 1.010.865** (um 92.734 verringert, nicht erhoeht).
- Harte 0/255-Kanten direkt an den kleinen Loechern: **vorher 92.734 -> nachher 0**.
- Mittlere Alpha-Aenderung an der Lochgrenze: Lochpixel **+255,0** (binaere Masken, Wert
  entspricht dem umgebenden deckenden Pixel); 1-px-Randring ausserhalb der Loecher
  **0,0000** (max. ueber alle Dateien, Rand wird nicht veraendert).
- Zwischenwerte 1..254 in geschlossenen Lochpixeln: **0** (alle 982 Objekte binaer; die
  Glaettungsstufe wuerde bei weichen Masken Median/Mittelwert setzen und keine harten
  0/255-Spruenge erzeugen).

## 5. Kandidaten und Vorher/Nachher-Bild (hd/ unveraendert)

- `reports/konform/issue34/glaettung/0087_foreign-placard-object_0000.png`
- `reports/konform/issue34/glaettung/0019_stage-broken-dishes_0000.png`
- `reports/konform/issue34/glaettung/0012_treasure-flotation-device_0000.png`
- `reports/konform/issue34/glaettung/0037_lc-plank-plank_0001.png` (Gegenprobe)
- `reports/konform/issue34/vorher_nachher_glaettung.png` (drei groesste Faelle, je links
  vorher mit roten Alpha-0-Inseln, rechts nachher, Schachbrett, NEAREST 6x; erzeugt von
  `glaettung_issue34.py:240-322`).

Stichprobe RGB/Alpha der Kandidaten gegen Produktion: RGB-Differenz 0, Alpha geaendert genau
in den Sprenkelpixeln (0087: 6477, 0019: 2875, 0012: 2440, 0037: 2283). `hd/` wurde nur
gelesen; kein Schreiben in `hd/objects`.

## 6. Pruefzeilen fuer die Build-/Verifikations-Lane

Rolle coder: kein Build, kein Emulator-/Sichtlauf in diesem Lauf. Zu pruefen:

```
cd /opt/data/worktrees/comi-w1
git diff --check                                                   # rc 0
grep -c getenv scummvm/fork/engines/scumm/gfx.cpp                  # 21 (unveraendert)
/opt/data/local/comi-hd-repo/venv/bin/python3 -m unittest tests.test_fill_alpha_speckles  # 16 ok
/opt/data/local/comi-hd-repo/venv/bin/python3 reports/konform/issue34/glaettung_issue34.py \
  --production /opt/data/local/comi-hd-repo/hd/objects             # 0/0 Sprenkel, 280/280 grosse Loecher
```

Erwartete Zahlen: 982 Bilder, vorher 239/34590 (Meldegrenze 112/33009), nachher 0/0,
grosse Loecher 280 -> 280, harte Kanten an kleinen Loechern 92734 -> 0.

## 7. Score-Zeile (2026-12-19)

`COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
(`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`).

## 8. Offen

- Produktionspack `hd/objects` ist absichtlich unveraendert; die vier Kandidaten sind Belege.
  Issue #34 bleibt offen. Uebernahme der geglaetteten Kandidaten bzw. ein neuer Masken-/
  Upscale-Lauf und die Sichtabnahme stehen noch aus.
