# CI-Befund — Branch `fix/ci`

Stand: 2026-12-03, HEAD `c5f1c097`, Repo `harrytyp/comiupscale`.
Ziel war ein gruener Lauf aller drei Matrix-Jobs. Erreicht: Linux-Build und Windows-nativ
sind gruen; macOS und der Windows-Cross-Build aus Linux scheitern an **einem Quellcode-Fehler
in `scummvm/fork/engines/scumm/hd_asset_manager.cpp`**, der laut Auftrag nicht angefasst
werden darf. Das ist die benannte Blockade, keine Vermutung.

## Ergebnis des letzten Laufs

Run-ID **47071353962** (`workflow_dispatch`, Ref `fix/ci`, HEAD `c5f1c097`):

| Job | Ergebnis | letzter erfolgreicher/schuldiger Schritt |
|---|---|---|
| `Windows (MSYS2) -> Windows` | **success** | Binary + HD-Test + Artefakt |
| `Linux -> Linux + Windows` | **failure** | Linux nativ gruen, `Windows bauen (Cross aus Linux)` rot |
| `macOS -> macOS + Windows` | **failure** | `macOS bauen` rot (Quellcode, nicht Ziel/Configure) |

Frühere Läufe zur Diagnose: `47068682205` (macht den bisher verschluckten make-Fehler sichtbar),
`47069848761` (verworfener GCC-Versuch auf macOS).

## Linux — apt-Index (behoben und belegt)

Ursache im Ausgangslauf `47062469143`: `install-deps.sh` installierte ohne `apt-get update`.
Der Index im `ubuntu-22.04`-Image war älter als der Spiegel, deshalb:

```text
Err:7 ... jammy-updates/main amd64 libasound2-dev amd64 1.2.6.1-1ubuntu1.2
  404  Not Found [IP: 40.119.46.219 80]
E: Failed to fetch .../libasound2-dev_1.2.6.1-1ubuntu1.2_amd64.deb  404  Not Found
##[error]Process completed with exit code 100.
```

Fix in `build/install-deps.sh`: bei `apt` läuft jetzt sichtbar `apt-get update` vor
`apt-get install` (kein `--fix-missing`, kein `continue-on-error`). Beleg aus Run 47071353962:

```text
[INFO]  sudo apt-get update
Get:9 http://azure.archive.ubuntu.com/ubuntu jammy-updates/main amd64 libasound2-dev amd64 1.2.6.1-1ubuntu1.4 [110 kB]
[OK]    Abhaengigkeiten installiert. Jetzt: bash build/build-all.sh linux
```

Der Linux-Teil desselben Jobs ist danach wirklich gebaut und geprüft worden:

```text
[OK]    Linux binary built: 45M
ScummVM 2026.2.1gitdirty (Dec  3 2026 09:00:58)
ok: nur glibc, libstdc++, libz, libpng16, libasound und libfreetype sind dynamisch
hd-check: ok 2560x1920 bpp=4 px(10,20)=10,20,3,128 alpha=yes
ok: HD-Textur dekodiert, Alpha erhalten
```

## macOS — Zielerkennung repariert, echter Fehler ist Quellcode

Die alte Meldung „Configuring ScummVM for Linux“ war irreführend, aber nicht die Ursache des
Abbruchs. Nach dem Fix meldet der Job korrekt:

```text
[INFO]  Configuring ScummVM for macOS...
[OK]    ScummVM configured for macOS
```

`build/build-all.sh` leitet `native` jetzt aus `uname -s` ab (Darwin -> `macos`, Linux -> `linux`,
MSYS2 -> `windows`) und lehnt ein Ziel ab, das nicht zum Host passt. `_build-scummvm-linux.sh`
prüft nach dem Configure `MACOSX = 1` bzw. `WIN32 = 1` in `config.mk` und bricht bei falschem
Ziel ab, statt still weiterzubauen. Der Workflow prüft das Artefakt zusätzlich auf `Mach-O`
(macOS) bzw. `ELF` (Linux).

Der eigentliche Abbruch ist aber ein Compilerfehler, den das Skript bisher mit `tail -40`
verschluckt hat. Mit der neuen Fehlerausgabe steht er im Log:

```text
[ERROR] make failed — Fehlerzeilen aus .../scummvm/fork/build-linux/make.log:
395:.../engines/scumm/hd_asset_manager.cpp:116:38: error: member reference base type
    'Common::FSNode (Common::Path (*))' is not a structure or union
398:.../engines/scumm/hd_asset_manager.cpp:116:51: error: member reference base type
    'Common::FSNode (Common::Path (*))' is not a structure or union
```

Ursache: In `engines/scumm/hd_asset_manager.cpp:114` steht

```cpp
Common::FSNode a(Common::Path(namedFiles[it->_key]));
```

Apple clang (und LLVM 19, lokal reproduziert) parst das als Funktionsdeklaration
(Most Vexing Parse). GCC akzeptiert die Zeile; deshalb liefen Linux-nativ und Windows-MSYS2.
Beide gescheiterten Ziele nutzen clang: Apple clang auf macOS und `llvm-mingw` beim
Windows-Cross-Build aus Linux. Entsprechend derselbe Fehler im Linux-Job:

```text
[INFO]  Configuring ScummVM for Windows (cross-compile)...
[OK]    ScummVM configured for Windows
[ERROR] make failed — Fehlerzeilen aus .../scummvm/fork/build-windows/make.log:
398:.../engines/scumm/hd_asset_manager.cpp:116:38: error: member reference base type
    'Common::FSNode (Common::Path (*))' is not a structure or union
```

Ein Build-Skript-Workaround wurde geprüft und **verworfen**: Homebrew-GCC auf macOS scheitert
an den modernen SDK-/Objective-C++-Headern (`CKDatabase.h`, `NSStagedMigrationManager.h`,
`macosx-touchbar.mm`: `unknown property attribute 'strong'`, `'nullable' does not name a type`).
Run `47069848761` belegt das. GCC ist auf macOS für diesen Baum keine Alternative.

## Blockade

Genau Stelle: `scummvm/fork/engines/scumm/hd_asset_manager.cpp:114` (Fehler gemeldet in Zeile 116).
Der Auftrag verbietet Änderungen unter `scummvm/fork/engines/`. Deshalb wurde diese Datei
**nicht** verändert und der Lauf bleibt für macOS und Windows-Cross rot.

Minimaler Fix für den Eigentümer des Engine-Codes (nur Syntaxdisambiguierung, keine Logik):

```diff
-            Common::FSNode a(Common::Path(namedFiles[it->_key]));
-            Common::FSNode b(Common::Path(it->_value));
+            Common::FSNode a{Common::Path(namedFiles[it->_key])};
+            Common::FSNode b{Common::Path(it->_value)};
```

Danach ist mit den hier gemachten CI-/Build-Fixes ein vollständig grüner Lauf zu erwarten;
Linux-nativ und Windows-nativ sind bereits grün, die Artefakt-/HD-Prüfungen laufen.

## Windows nativ (grün, mit Artefakt)

Run 47071353962:

```text
[OK]    Windows binary built: 109M
[OK]    Windows binary: .../build/out/scummvm.exe (30M)
ScummVM 2026.2.1gitc5f1c097 (Dec  3 2026 09:04:37)
hd-check: ok 2560x1920 bpp=4 px(10,20)=10,20,3,128 alpha=yes
ok: HD-Textur dekodiert, Alpha erhalten
Artifact windows-binary-native has been successfully uploaded! Final size is 11314601 bytes.
```

## Commits auf `fix/ci`

- `d7182b8c` — apt-Index aktualisieren, Build-Ziel hart prüfen, make-Fehler aus `error:`/`Error`-Zeilen zeigen.
- `71333e9c` — Windows-Makefile beim Reconfigure erhalten, Windows-Cross-Fehler excerpten (enthielt den später verworfenen GCC-Versuch).
- `c5f1c097` — GCC-Workaround für macOS zurückgenommen, weil er an ObjC++/SDK scheitert.

`main` wurde nicht verändert, nichts gemerged.
