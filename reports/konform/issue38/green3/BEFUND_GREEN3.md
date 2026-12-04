# Befund Green3 (Issue #38): engerer Gruensaumfilter

Messprogramm (absoluter Pfad):
`/opt/data/worktrees/comi-c/reports/konform/issue38/green3/measure_green3.py`

Exakter Befehl:

```
/opt/data/local/comi-hd-repo/.venv-upscale/bin/python \
    /opt/data/worktrees/comi-c/reports/konform/issue38/green3/measure_green3.py
```

Rohausgabe: `messung.txt`. Die vor dem Schutz entstandene, ungueltige Ausgabe liegt
unveraendert als `messung_vor_schutz.txt` daneben. Grundlage sind alle 982 PNGs unter
`hd/objects`; der Schutz `if kg <= kr + 40 or kg <= kb + 40: return ...` ist in beiden
Filtern aktiv, bei nicht-gruenem Schluessel filtert also keiner der beiden.

## Kennzahlen

| Kennzahl | Wert |
|---|---|
| Texturen mit `old > 0` | 119 |
| Summe `old` (DIST 80) | 96203 |
| davon `key20 == 0` (verlieren Saumbereinigung ganz) | 101 |
| davon `key20 > 0` (behalten Restpunkte) | 18 |
| Summe `key20` ueber diese 18 Texturen | 9414 |
| Summe `key20` ueber alle 982 Texturen | 9414 |
| Summe `key12` ueber alle 982 Texturen | 3128 |

Pruefanker: `old`-Dateien 119 stimmt exakt. Summe `old` weicht mit 96203 gegen den
Anker ~96201 um +2 ab; die Abweichung wird nicht geglaettet.

## Kontrollpunkte

| Textur | Randpunkte | `old` | `key<20` | `key<12` | Schluesselfarbe |
|---|---:|---:|---:|---:|---|
| `0023_clearing-b-rubber-tree-anim-obj_0000.png` | 8465 | 11082 | 0 | 0 | `[109, 198, 23]` |
| `0009_hook-object_0000.png` | 42 | 59 | 46 | 16 | `[108, 200, 10]` |

## Haken: Herkunft der key-Punkte im Original-Cel

| Filter | Punkte | Quelle transparent/Halo | Quelle Bildinhalt |
|---|---:|---:|---:|
| `key<20` | 46 | 2 | 44 |
| `key<12` | 16 | 0 | 16 |

## Urteil

Am Haken loescht der enge Filter `key20` 46 der 59 alten Punkte, aber nur 2 dieser 46
liegen im Original-Cel auf transparentem Grund und 44 auf Bildinhalt; er trifft dort
also ueberwiegend Bildinhalt statt Upscaler-Halo.
Bei `0023_clearing-b-rubber-tree-anim-obj` faellt die alte Bereinigung von 11082 Punkten
auf `key20 = 0`, waehrend insgesamt 101 der 119 betroffenen Texturen ihre
Saumbereinigung ganz verlieren und nur 18 Restpunkte mit zusammen 9414 Punkten behalten.
Der gemeldete Saum am Haken verschwindet mit `key20` nicht sauber, weil die verbleibenden
13 alten Punkte und die 44 auf Bildinhalt liegenden Loeschungen den Saum nicht als
reinen Halo abgrenzen.
