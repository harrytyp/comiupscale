# Befund Issue #25, Befund 3 — senkrechter Versatz in hohen Räumen

Stand: Raum 77 gemessen; 79 und 82 folgen in dieser Datei.

## Messaufbau

- Fahrbefehl je Raum (Display :99, kein zweiter scummvm):
  `bash reports/konform/issue25b/run_one.sh <raum> 90`
  Das setzt `HD_SCROLL_TEST=1 HD_AUTO_SHOTS=1`, fährt den Raum mit der Kamera
  waagerecht und (bei hohen Räumen) senkrecht durch und legt je Komposition ein
  Paar `hd_refscan/rNNN_raumN_camX.ppm` (8-Bit-Ausschnitt 640x480) und
  `hd_scan/sNNN_raumN_camX.ppm` (HD-Komposition 1280x960, 2x) ab.
- Auswertung je Raum:
  `python3 reports/konform/issue25b/measure_y.py reports/konform/issue25b/roomN reports/konform/issue25b/roomN/messung.csv`
  `measure_y.py` importiert `analyse_pair` aus `harness/ab_scroll.py`; der
  Versatz kommt aus `best_shift` (Kreuzkorrelation, ganzer Suchbereich). Angegeben
  sind `dy`/`dx` in HD-Pixeln (1 HD-px = 0.5 Achtbit-px), `drift_y` = dy(letztes) -
  dy(erstes), `guete_mit` = mittlere Korrelationsgüte.
- Ein Raum gilt nur mit mindestens 3 Paaren als gemessen.

## Raum 77 (640x987)

Fahrt: `bash reports/konform/issue25b/run_one.sh 77 90` — rc=124 (timeout nach 90 s),
65 Paare (65 `hd_scan`, 65 `hd_refscan`). Auswertung wie oben.

| Größe | Wert |
|---|---|
| Bildpaare | 65 |
| versatz_max y (Betrag) | 232 HD-px |
| drift_y (letztes − erstes) | +232 HD-px |
| versatz_max x (Gegenprobe) | 0 HD-px |
| dy erstes / letztes Bild | 0 / +232 |
| mittlere Güte | 4.44 |

Verlauf: Bild 0–35 `dy=0`, ab Bild 36 wächst `dy` in Schritten von 8 HD-px
(8,16,24,…,232) bis zum letzten Bild; `dx` bleibt durchgehend 0. Die Kamera
dieses Raums fährt nur senkrecht (Raumbreite 640 = Bildschirmbreite, `maxCam=0`,
daher `camX=320` in allen Dateinamen). Der wachsende `dy` folgt 1:1 der
senkrechten Kamerafahrt (4 Achtbit-px je Schleife = 8 HD-px).

**Aussage Raum 77:** Der senkrechte Versatz ist nicht konstant null. Das
HD-Fenster folgt der Senkrechten der Kamera nicht; es bleibt gegenüber dem
8-Bit-Bild zunehmend zurück, im Messfenster bis 232 HD-px (= 116 Achtbit-px).
Querachse unauffällig (`dx=0`). CSV: `reports/konform/issue25b/room77/messung.csv`,
Kurzfassung: `reports/konform/issue25b/room77/kurzfassung.txt`.
