# Prueflauf Sicht-Branches 29, 35, 59 (2026-12-18), Merges zurueckgenommen

Der Build-Lauf `comi-build_20261218-165812` hat auf `origin/main` drei Sicht-Branches
mit `--no-ff` gemergt (`f236dfd3`, `6be6cacd`, `bf5a44af`) und den Bericht dazu
committet (`915a2e56`, `3234f73e`). Die Pruefung nach den Regeln ergibt fuer alle
drei Branches ein Merge-Verbot; die Merges und der Bericht sind mit fuenf
Revert-Commits zurueckgenommen, der Baum entspricht wieder `e0028d16`.

| Branch | Commit | Gate-Status | Grund fuer die Zuruecknahme |
|---|---|---|---|
| `sicht29-gate` | `d9db7c3c` | bestanden (beide Modelle "ja") | Gate-Antwort widerspricht der Messung (Fenster 520,520,240,180: deckend braune Pixel 1337 von 43200 = 3,1 % HD gegen 795 = 1,8 % 8-Bit, Schatten Luma 139,1 gegen 140,5); war bereits am 18.12. um 16:10 verweigert, Frage `comi-sicht-29.md` offen. |
| `sicht35-gate` | `3893e1e2` | unklar (Exit 2) | Regel: Gate-Status unklar wird nicht gemergt, sondern Kolja per Sicht-HTML vorgelegt (primaer ja, Gegenprobe nein). |
| `sicht59-gate` | `4e0d35d4` | bestanden (beide Modelle "nein") | Rohdump `reports/sicht/59/zug_state.log` mit 2530 Zeilen (210 KB) ueber der Grenze von 2000 Zeilen; Regel: Rohdumps ueber 2000 Zeilen nicht mergen. Ausserdem `run.log` 1168 Zeilen. |

Die drei Sicht-Branches aendern ausschliesslich `reports/sicht/<n>/`, keinen Code,
keine Assets, keine Sperrpfade. Die Sicht-Paare und Gate-Ergebnisse bleiben auf
den jeweiligen Branches erhalten; Kolja bekommt die Sicht-HTML zu #35 und die
offene Frage zu #29, #59 mit bereinigtem Lauf ohne Rohdump.

Arbeitsbaum comi-build: uncommittete Aenderung `scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat`
(CRLF, 210 Zeilen geaendert) nach `/opt/data/data/agent-runs/lost/comi-build_20261218-165812/`
gesichert und nicht gemergt.

Score bei der Pruefung: COMI 11 offene Issues, 982 HD-Objekte, 0 fehlende
State-Dateien; PSP matched 5/5 (0 leer, 3 Inhalte), SSIM 0,9922, FLIP 0,0536,
Kanten 0,0642; G1/G2/G3 offen.
