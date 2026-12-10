# BEFUND 51o – Welche der 84 Cels von Kostuem 0063 tragen den Luma-Fehler?

**Status:** Messlauf im Lane-Verzeichnis `comi-c` (Branch `fix/lane-c51o`), ohne
Engine-Start, ohne Build, ohne Schreibzugriff auf `hd/`. Alle Zahlen aus diesem
Lauf; jede Zahl ist mit den unten genannten Befehlen reproduzierbar.

**Wichtigster Befund vorab: Das Produktionspack hat seinen Zustand gewechselt.**
In `hd/costumes/` (Symlink -> `/opt/data/local/comi-hd-repo/comi-hd-final/hd`)
steckt der in #51i belegte Fehler heute in **0 von 84 Frames** – die Dateien sind
mit den maskenbewussten Kandidaten aus BEFUND_51n byte-identisch (SHA-256,
84/84). Der fehlerhafte Pack ist als `hd/costumes_backup2/` erhalten; dieselbe
Messung findet dort **82/84** betroffene Frames (gepaarte Metrik). Die
Auftragsannahme „bisher nur Cel 67/57 gemessen" ist durch #51m/#51n ueberholt –
beide Befunde liegen auf `origin/main` (`efb197a5`) vor; dieser Lauf reproduziert
ihre Extrema exakt an den beiden Packstaenden.

Reproduzieren:

```
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue51o/extract_fresh_0063.py \
  /opt/data/local/comi-hd-repo/game/COMI.LA0 /opt/data/cache/scratch/opencode/issue51o_fresh0063
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue51o/measure_frames.py \
  --raw-dir /opt/data/cache/scratch/opencode/issue51o_fresh0063
# Kontrolle Altpack:
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue51o/measure_frames.py \
  --raw-dir /opt/data/cache/scratch/opencode/issue51o_fresh0063 \
  --hd-dir hd/costumes_backup2 --out-dir /opt/data/cache/scratch/opencode/issue51o_control_backup2
```

Neue Dateien: `reports/konform/issue51o/{measure_frames.py, extract_fresh_0063.py,
frames.csv, frames.json, frames_altpack_backup2.csv/.json, batch_kandidat.py,
progress.csv, kandidat/, work/manifest*.json}`. Die grossen Upscale-Zwischen-PNGs
in `work/up*.png` sind wie in #51i nicht committet.

## 0. Antwort in einem Satz (mit Zahlen aus diesem Lauf)

- **Aktuelle Produktion (`hd/costumes/`): 0/84 auffaellig.** Delta (Produktion
  eigenes Alpha 255 minus 8-Bit) Spanne **−15,009 bis +7,383 Luma**, Schwelle
  +10; gepaart auf der SD-Flaeche **−9,747 bis +4,309**, 0/84 ueber +10, +20, +25.
- **Altpack (`hd/costumes_backup2/`, derselbe Messcode): 68/84 auffaellig**
  (eigenes Alpha, Delta ≥ +10), **82/84 gepaart** (SD-Flaeche, Delta ≥ +10);
  Spanne eigenes Alpha −4,808 bis +134,511, gepaart −4,808 bis +151,104.
- Cel 67/57 heute: Produktion 112,057/111,201 gegen 8-Bit 110,414/109,316
  (Delta +1,643/+1,885); im Altpack 138,457/136,467 – exakt die #51i-Werte.

## 1. Messvorschrift (exakt #51i, nicht neu erfunden)

Wie `reports/konform/issue51i/measure_stages.py`:

- Luma = `0.299R + 0.587G + 0.114B`.
- **Luma Produktion** = Mittel ueber die deckenden Pixel (Alpha==255) des
  Produktions-Cels (= `luma_on_stage_opaque` in #51i; Cel 67 damals 138,46).
- **Luma 8-Bit** = Mittel ueber die deckenden Pixel (Alpha==255) der frischen
  SD-Extraktion (`scripts/extract_costumes_fixed.py`, Raum-Palette; Cel 67: 110,41).
- **Delta** = Produktion − 8-Bit. Zusaetzlich als Kontrollspalte wie #51i
  (`luma_on_sd_opaque` / `delta_sd_mask`): Produktions-Luma auf der per NEAREST
  hochskalierten echten SD-Deckflaeche – die Flaeche, auf der #51m/#51n gemessen
  haben und auf der der weisse Kontur-Saum mitzaehlt.
- **Kantenanteil:** Anteil der deckenden Produktionspixel (Alpha==255) mit
  4-Nachbarn Alpha < 32 (Bildrand = Alpha 0).
- **Verdikt:** Delta ≥ +10 Luma = auffaellig. Begruendung aus #51i: maskenbewusste
  Kette −0,7 Luma gegen SD (109,70 vs 110,41), Fehlerpfad +28,0 eigenes Alpha
  bzw. +49,9 gepaart – die Schwelle liegt in dieser gemessenen Luecke. Die
  Zaehler bei +20/+25 stehen in Abschnitt 2 (beide Definitionen).

Extraktion: `extract_fresh_0063.py` nutzt die unveraenderten Funktionen aus
`scripts/extract_costumes_fixed.py` nur fuer `LFLF_0013/AKOS_0063` (Codec 5,
`room_palette_raw`), Laufzeit 3,8 s, 84 Frames. Alle 84 Dateien sind SHA-256-
identisch mit `/opt/data/cache/scratch/opencode/costume_raw25/` (dem in #51i
verwendeten Stand) – die frische Extraktion ist exakt der 8-Bit-Stand aus #51i.
Ausgewertet: **84/84 Frames, keine Luecke, kein Interpolation**.

## 2. Ergebnis aktuelle Produktion (`hd/costumes/`)

| Kennzahl | Wert |
|---|---:|
| ausgewertet | 84/84 |
| auffaellig (Delta eigenes Alpha ≥ +10) | **0** |
| Delta eigenes Alpha: min / max | −15,009 (Cel 32) / +7,383 (Cel 31) |
| Delta SD-Flaeche (gepaart): min / max | −9,747 (Cel 8) / +4,309 (Cel 31) |
| gepaart ≥ +10 / ≥ +20 / ≥ +25 | 0 / 0 / 0 |
| eigenes Alpha ≥ +5 | 1 (nur Cel 31, +7,383; SD nur 20 deckende px) |

Die fuenf groessten eigenen Deltas: Cel 31 (+7,383, winziges Cel 16x5),
77 (+4,366), 78 (+3,917), 79 (+3,829), 75 (+3,687) – alle gepaart ≤ +0,8 bis
+4,3, d. h. kein weiss-gebleichter Randbefund. Cel 67: Produktion 112,057,
8-Bit 110,414, Delta +1,643, gepaart −0,710, Kantenanteil 0,002702. Cel 57:
111,201 / 109,316, +1,885, gepaart −0,616, Kantenanteil 0,001431. Negative
Extreme (Cel 32 −15,009 eigenes Alpha; Cel 8 −9,747 gepaart) sind Abdunklungen
winziger Cels durch den Upscale, nicht der #51i-Fehler (heller Fuellindex) –
das Verdikt ist einseitig „zu hell" wie der belegte Fehler.

## 3. Provenienz: Warum die Produktion heute fehlerfrei ist (Kontrolle Altpack)

- `hd` ist im Lane ein Symlink auf `/opt/data/local/comi-hd-repo/comi-hd-final/hd`
  (angelegt 2026-12-03); `hd/` ist nicht im Git (`git ls-files hd/costumes` = 0).
- SHA-256 aller 84 Dateien `hd/costumes/LFLF_0013_AKOS_0063_aframe_*.png` =
  `reports/konform/issue51n/kandidat/` – **84/84 byte-identisch**; Cel 67/57
  zusaetzlich identisch mit `reports/konform/issue51i/kandidat/` (Cel 67:
  `4f434a8d…0302`). mtime der Produktionsdateien: 2026-12-07 17:59. BEFUND_51n
  dokumentiert die 84 maskenbewussten Kandidaten; sie sind inzwischen das
  Produktionspack. Wer sie am 07.12. installiert hat, steht nicht in #51n
  (dort heisst es `hd/` unveraendert) – hier nur der Hash-Beleg, keine Zuschreibung.
- **Kontrolle Altpack** (`hd/costumes_backup2/`, gleicher Messcode, Ausgabe
  `frames_altpack_backup2.csv/.json`): Cel 67 Produktion 138,457 (Delta +28,043,
  gepaart +49,852), Cel 57 136,467 (+27,151, gepaart +49,032) – bitgenau die
  #51i-Werte; gepaart ≥ +10: **82/84**, Extrema −4,808 (Cel 8) bis +151,104
  (Cel 6) – exakt die in BEFUND_51m veroeffentlichten Extrema und die 82er-Zahl.
  Mein Lauf reproduziert damit #51i und #51m am erhaltenen Altpack und misst
  am aktuellen Pack 0/84. Welche Frames im Altpack betroffen waren, steht
  Zeile fuer Zeile in `frames_altpack_backup2.csv` (82 gepaart auffaellig;
  die zwei unauffaelligen dort sind Cel 8 und Cel 29 – wie in #51m).

## 4. Batch-Schritt (optionaler Teil des Auftrags)

`reports/konform/issue51o/batch_kandidat.py` wendet die #51i-Kette
(maskenbewusster Upscale via `scripts/upscale_esrgan.py`, `nearest_fill`,
Produktions-Alpha) auf beliebige Framelisten an, Ziel `kandidat/`, Laufzeit je
Frame nach `progress.csv`. Gebaut wurden nur **zwei** Frames (kein 84er-Lauf):

| Cel | Dauer | SHA-256 Kandidat = Produktion |
|---|---:|---|
| 67 | 25,72 s | identisch (`4f434a8d…0302`) |
| 57 | 24,00 s | identisch (`13ebb7d1…03c07a`) |

Die frisch gebauten Kandidaten sind byte-identisch mit der heutigen Produktion
– die Kette reproduziert den aktuellen Pack exakt. Hochrechnung ist keine
Messung; mit ~25 s/Frame (grosse Cels) waere ein voller 84er-Neubau in der
Groessenordnung von ~20–35 min zu erwarten (Orientierung aus diesen zwei
Laeufen, nicht aus #51n uebernommen).

## 5. Grenzen, Offen, naechster Schritt

- Schwelle +10 Luma ist Konvention in der #51i-Luecke (maskenbewusst −0,7 vs.
  Fehler +28/+50). Robustheit: selbst bei Schwelle +20/+25 bleibt die aktuelle
  Produktion bei 0/84 (beide Definitionen) und der Altpack bei 82/84 gepaart.
- Kantenanteil misst nur die Silhouetten-Randlaenge auf dem (unveraenderten)
  Produktions-Alpha – fuer Cel 67/57 in beiden Packstaenden identisch
  (0,002702/0,001431), weil der Kandidatenweg das Alpha uebernimmt. Er ist kein
  Weiss-Mass; das Weiss steckt im RGB und wird ueber das gepaarte Delta erfasst.
- Winzige Cels (z. B. Cel 31: 20 SD-deckende px, Cel 8: 8 px) dominieren die
  Extremwerte beider Definitionen; fuer die Nebelfrage sind die grossen Cels
  aussagekraeftiger (wie in #51m ausgefuehrt).
- Kein Engine-Lauf, kein Spielstart (Auftrag): die Messung ist reine
  Bildmessung an den Dateien. Ob der installierte Pack im Raum-13-Dump
  (BEFUND_51h-Methodik) ebenfalls auf 8-Bit-Niveau liegt, ist hier nicht
  gemessen – Zahlen aus diesem Lauf gibt es dazu keine.
- Offen: Wer die #51n-Kandidaten am 2026-12-07 17:59 in
  `/opt/data/local/comi-hd-repo/comi-hd-final/hd` installiert hat, ist aus den
  Dokumenten im Repo nicht belegt (nur Hash- und mtime-Belege oben). Falls der
  Melder einen anderen Pack als „Produktion" meint, ist dessen Pfad zu benennen
  und die Messung mit `--hd-dir` darauf zu wiederholen (ein Befehl, s. o.).

Naechster messbarer Schritt (Vorschlag, noch ohne Zahl aus diesem Lauf):
Engine-Dump Raum 13 mit aktuellem Pack, HD-Fenster-Luma gegen die
8-Bit-Referenz aus BEFUND_51h (113,42/112,52) – erwartet: Abweichung im
einstelligen Bereich statt +25. Erst danach ggf. weitere grosse Kostueme
mit derselben Kette pruefen.