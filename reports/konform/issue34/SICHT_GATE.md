# Sicht und Vision-Gate Issue #34 (Raum 87)

Datum: 2026-12-21
Branch: `build/34-sicht` von `fix34-alpha-objekte` (`02121c75`) auf Basis `origin/main` (`e0328b4a`).

## Laufbefehl

```bash
SICHT_OUT="$PWD/reports/sicht/34" SICHT_BIN="$PWD/scummvm/fork/build-x11/scummvm" \
  bash /opt/data/projects/comi-hd/autopilot/sicht.sh 34 87
```

Der Lauf nutzte den im Lane-Worktree gebauten ScummVM (Build-Wrapper
`build-lane.sh`, `-j1`, globaler ccache). `run/hd` zeigt laut `sicht.sh` auf
`/opt/data/local/comi-hd-repo/hd` (Produktionspack).

## Ergebnis Sichtlauf

- Lauf: `abbruch nach 22 s, rc=0`, `h=32 r=32`
- Paar: `h00000.ppm/r00000.ppm`
- Korrelation: `0.825` (mittlere Differenz `27.43`)
- `ausrichtung.txt`: `sicher` (`gleicher Frame h00000.ppm/r00000.ppm, Korrelation 0.825, mittlere Differenz 27.43`)
- `hd.png`: 1280x960, `8bit.png`: 1280x960, `diff.png` erzeugt
- `meta.json`: `issue: 34`, `room: 87`, `stand: 2026-12-21`, `findings`, `questions`, kein `ersatzpaar`
- `seq/` entfernt

## Gegenprobe Produktionspack

```text
sha256sum /opt/data/local/comi-hd-repo/hd/objects/0087_foreign-placard-object_0000.png
0d520b978eaf205c0cf898173e513d1fbf848ca8cde537e99a0dcf28a623e9f3
```

Stimmt mit der Spalte "SHA-256 nachher" in `UEBERNAHME.md` (Zeile 319) ueberein.
Der Lauf ist damit aussagekraeftig fuer die uebernommenen Alpha-Objekte.

## Vision-Gate

```bash
/opt/data/local/comi-hd-repo/venv/bin/python3 harness/vision_gate.py gate \
  --issue 34 --raum 87 --sicht "$PWD/reports/sicht/34" --fenster 300,180,560,400 \
  --frage "Zeigt das rechte HD-Bild im Fenster das Holzschild als zusammenhaengende, deckende Holztextur ohne vereinzelte schwarze Pixel oder schwarze Punktloecher?"
```

- Erster Aufruf: Exit 3, `meta_fehlt` (`reports/sicht/34/meta.json`), weil `meta.json` noch nicht geschrieben war.
- Nach Anlage von `meta.json` erneut aufgerufen.
- Ergebnis: **Exitcode 0, Status `bestanden`** (Zeit `20261221-111244`)
- Beide Modelle einig: **ja / ja**
- `ja_nein`: `ja`, `ja_nein_gegenprobe`: `ja`, `magenta_anteil`: `0.0`
- `primary` (`xiaomi/mimo-v2.6-flash`): "Das rechte HD-Bild zeigt die Holztextur im Fenster als zusammenhängende, deckende Fläche ohne vereinzelte schwarze Pixel oder Punktlocher; die dunklen Linien sind Teil der Holzmaserung." (Konfidenz 0.85)
- `cross` (`xiaomi/mimo-v2.6-pro`): "JA, die Holztextur im rechten HD-Bild erscheint durchgehend und ohne schwarze Punktlöcher."
- `ergebnis.json` und `montage.png` nach `reports/sicht/34/vision_gate/` kopiert und mitcommittet.

## Einordnung

Sichtpaar und Gate sind bestanden (`ja`/`ja`, Exit 0). Die sichtbare Aenderung der
239 geglaetteten Alpha-Objekte im Produktionspack ist damit abgenommen. Kein Merge,
kein Push, kein Tag; Issue #34 bleibt offen.
