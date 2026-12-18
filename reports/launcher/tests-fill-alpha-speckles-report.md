# Lane tests-fill-alpha-speckles: unittest fuer scripts/fill_alpha_speckles.py

## Ergebnis

Neue Datei `tests/test_fill_alpha_speckles.py` mit 16 `def test_...`-Methoden,
stdlib `unittest`, `numpy` und `cv2` (ueber den Import des Skripts), ohne Netz,
ohne `subprocess`, ohne Datei-Ein-/Ausgabe und ohne `main()`-Aufruf.
`scripts/fill_alpha_speckles.py` bleibt unveraendert.

Testnamen:

- KleineInnenloecherTest.test_einzelner_mittelpunkt_ist_treffer
- KleineInnenloecherTest.test_einzelner_mittelpunkt_bei_schwelle_eins_kein_treffer
- KleineInnenloecherTest.test_randpixel_spalte_null_wird_nicht_gefunden
- KleineInnenloecherTest.test_block_vier_mit_schwelle_fuenf_ist_treffer
- KleineInnenloecherTest.test_block_vier_mit_schwelle_vier_kein_treffer
- KleineInnenloecherTest.test_maske_ganz_255_liefert_leere_trefferliste
- KleineInnenloecherTest.test_maske_ganz_0_liefert_leere_trefferliste
- NaechsterBekannterTest.test_nur_mitte_liefert_ueberall_mittelpunkt
- NaechsterBekannterTest.test_zwei_quellen_waehlt_die_naehere
- NaechsterBekannterTest.test_bekannter_pixel_zeigt_auf_sich_selbst
- RepariereTest.test_2x2_loch_wird_mit_umgebungsfarbe_gefuellt
- RepariereTest.test_schwelle_eins_laesst_unveraendert
- RepariereTest.test_none_liefert_none
- RepariereTest.test_2d_array_bleibt_unveraendert
- RepariereTest.test_alpha_null_rahmen_wird_nicht_gefuellt
- RepariereTest.test_eingabe_bleibt_bytegleich

## Hinweis zu Docstring vs. Code

Die CLI-Hilfe zu `--max-hole` sagt "maximale Flaeche in Pixeln, die noch
geschlossen wird". Der Code (`area >= max_hole: continue`) schliesst aber nur
Flaechen **echt kleiner** als die Schwelle; ein Loch mit Flaeche genau
`max_hole` wird nicht gefuellt. Die Tests halten dieses Verhalten fest. Keine
Aenderung am Produktionscode.

## Builder-Kommando und Ausgabe

Im Lane-Verzeichnis mit vorhandenem Build-Wrapper bzw. Repo-venv:

```
./venv/bin/python3 tests/test_fill_alpha_speckles.py
```

Ausgabe (im Worktree ueber die venv des Haupt-Repos ausgefuehrt, da der frische
Worktree kein lokales `venv/` hat):

```
................
----------------------------------------------------------------------
Ran 16 tests in 0.018s

OK
```

## git diff --stat (Code-Diff)

```
 tests/test_fill_alpha_speckles.py | 150 ++++++++++++++++++++++++++++++++++++++
 1 file changed, 150 insertions(+)
```
