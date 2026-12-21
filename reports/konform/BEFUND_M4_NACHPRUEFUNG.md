# Nachpruefung M4: Zielnamen in Daten (Etappe 4, Gruppen 3+4)

Stand 21.12.2026. Lane `m4-daten` wurde beim Start auf `origin/main`
`08178822` nachgezogen (vorher `d2aef534`, 815 Commits hinter
`origin/main`, keine eigenen Commits). Etappe 4 ist dort bereits
enthalten: Commit `45d76253` (`M4: Einzelfaelle in Daten ueberfuehren`),
Beleg `reports/konform/BEFUND_M4.md`. Keine Code-Aenderung in diesem
Lauf.

## Zaehlung am Stand `08178822`

- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` -> **21**
  (17 Zeilen mit `getenv(`-Aufrufen, uebrige Treffer sind
  Kommentare/Erwaehnungen; Datei 11098 Zeilen, zuletzt geaendert in
  `ab6a3f46`).
- Abgleich mit dem Einwand vom 19.12.: dessen Zahl 21 stimmt; die
  Ausgangslage 13.12. (124 `getenv`-Aufrufe) ist ueberholt.
- Alle 13 Zielnamen haben in `scummvm/fork/engines/scumm/gfx.cpp`
  **0 Treffer**, also keine verbliebenen Schalter umzuziehen:

| Zielname | Treffer in `gfx.cpp` | Datei:Zeile |
|---|---:|---|
| `HD_66_FIX` | 0 | 0 |
| `HD_OBJ_QUEUE` | 0 | 0 |
| `HD_OBJ_TREFFER_MIN` | 0 | 0 |
| `HD_SUPPRESS_OBJ` | 0 | 0 |
| `HD_OFF_UNTIL` | 0 | 0 |
| `HD_HEAL_SKIP_INV` | 0 | 0 |
| `HD_LEGACY_CAMX` | 0 | 0 |
| `HD_PF_*` | 0 | 0 |
| `HD_CURSOR_*` | 0 | 0 |
| `HD_MOUSE_AT` | 0 | 0 |
| `HD_MOUSE_AT2` | 0 | 0 |
| `HD_SD_CURSOR_ONLY` | 0 | 0 |
| `HD_SUPPRESS_CURSOR` | 0 | 0 |

Verwendete Kommandos (im Lane-Verzeichnis):

    grep -c getenv scummvm/fork/engines/scumm/gfx.cpp
    for n in HD_66_FIX HD_OBJ_QUEUE HD_OBJ_TREFFER_MIN HD_SUPPRESS_OBJ \
             HD_OFF_UNTIL HD_HEAL_SKIP_INV HD_LEGACY_CAMX HD_PF_ \
             HD_CURSOR_ HD_MOUSE_AT HD_MOUSE_AT2 HD_SD_CURSOR_ONLY \
             HD_SUPPRESS_CURSOR; do
        printf '%s: %s\n' "$n" \
            "$(grep -c "$n" scummvm/fork/engines/scumm/gfx.cpp)"
    done

`HD_LAYER_MODEL` ist weiter der einzige erlaubte Umschalter
(`gfx.cpp:237`, Bit 52); es wurde kein neuer `getenv`-Name eingefuehrt.
Die Namensreste ausserhalb von `gfx.cpp` (z.B. `HD_PF_THREADS` in
`hd_costume_manager.cpp:574`, `HD_CURSOR_BLIT_DUMP` in
`surfacesdl-graphics.cpp:2584`) sind nicht Teil der Zielliste dieser
Etappe und wurden nicht angefasst.

## Pruefung

- `git diff --check` Exit 0.
- Keine Code-, Daten- oder Testaenderung; der bereits auf `origin/main`
  gemergte Stand `45d76253` ist in `harness/regress.py` mit Exit 0 und
  in `reports/konform/BEFUND_M4.md` mit Sichtbelegen R19/R30 dokumentiert.
- Coder baut und emuliert nicht; fuer die Build-Lane ist kein neuer
  Lauf noetig, da nur dieser Bericht hinzukommt. Falls ein
  Gesamtlauf gewuenscht ist: `make` im Build-Wrapper und
  `harness/regress.py` auf `08178822`.
- Fremde Arbeitsbaum-Aenderungen (`scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat`
  modifiziert, `run/` untracked) wurden nicht angefasst und nicht
  versioniert.
