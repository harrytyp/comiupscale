# Doku Launcher-Plan: tote Pfade berichtigen

Branch: `doku-launcher-plan` von `origin/main` (`919221d9`, Kopf beim Schreiben `fa8c7c31`).
Kein Build, kein `cargo`, keine Emulation, keine Messung. Keine Score-Zahl geaendert.

Geaendert wurde nur `docs/LAUNCHER_PLAN.md`: 14 betroffene Stellen (Mehrfachnennungen
derselben toten Pfadangabe in spaeteren Tasks sind in der Zeile zusammengefasst).
Aufgaben, Reihenfolge und Begruendungen des Plans blieben unveraendert; wo kein
eindeutiger Ersatz existiert, steht `entfallen` und die heutige Datei aus `ls` daneben.
Der Entwurfscharakter des Plans bleibt erhalten.

## Die 14 Stellen

| # | Zeile(n) | Alte Angabe | Neue Angabe |
|---|---|---|---|
| 1 | 196 | `launcher/rune.toml` | entfallen; heute `launcher/RUNE_REV` und `launcher/Cargo.toml` (`ls launcher`) |
| 2 | 198 | `launcher/src/screens/*.rs` | entfallen; heute `launcher/src/screens.rs` (`ls launcher/src`) |
| 3 | 200 | `launcher/src/platform/{mod,windows,linux,macos}.rs` | heute `launcher/src/platform/mod.rs`; weitere Plattform-Einzeldateien entfallen (`ls launcher/src/platform`) |
| 4 | 270, 371 | `launcher/src/screens/mod.rs`, `screens/home.rs`, `screens/settings.rs` | entfallen; heute `launcher/src/screens.rs` (`ls launcher/src`) |
| 5 | 274 | `launcher/src/screens/{setup,packs,upscaler,extras,update}.rs` | entfallen; heute `launcher/src/screens.rs` (`ls launcher/src`) |
| 6 | 278 | `reports/sicht/launcher-theme/index.html` | entfallen; heutige Sichtbelege unter `reports/sicht/` und `reports/launcher/` |
| 7 | 286 | `launcher/tests/fixtures/*.json` | entfallen; heute `launcher/tests/` ohne Fixture-Unterordner (`ls launcher/tests`) |
| 8 | 302 | `launcher/tests/components.rs` | entfallen; heutige Tests unter `launcher/tests/` (`ls launcher/tests`) |
| 9 | 315, 415 | `launcher/src/screens/setup.rs` | entfallen; heute `launcher/src/screens.rs` (`ls launcher/src`) |
| 10 | 315 | `launcher/tests/install_flow.rs` | entfallen; heutige Tests unter `launcher/tests/` (`ls launcher/tests`) |
| 11 | 323 | `screens/logs.rs` | entfallen; heute `launcher/src/screens.rs` (`ls launcher/src`) |
| 12 | 327, 331 | `launcher/src/screens/versions.rs` | entfallen; heute `launcher/src/screens.rs` (`ls launcher/src`) |
| 13 | 397, 418 | `launcher/src/screens/upscaler.rs`, `launcher/src/screens/build.rs` | entfallen; heute `launcher/src/screens.rs` (`ls launcher/src`) |
| 14 | 407, 411 | `screens/extras.rs` | entfallen; heute `launcher/src/screens.rs` (`ls launcher/src`) |

Bereits existierende relative Angaben (`services/install.rs`, `services/packcheck.rs`)
blieben unveraendert; sie liegen heute unter `launcher/src/services/`.

## Pruefbefehl

Aus Repo-Wurzel:

```bash
python3 - <<'PY'
from pathlib import Path
text = Path("docs/LAUNCHER_PLAN.md").read_text()
old = [
    "launcher/rune.toml",
    "launcher/src/screens/*.rs",
    "launcher/src/platform/{mod,windows,linux,macos}.rs",
    "launcher/src/screens/mod.rs",
    "screens/home.rs",
    "screens/settings.rs",
    "launcher/src/screens/{setup,packs,upscaler,extras,update}.rs",
    "reports/sicht/launcher-theme/index.html",
    "launcher/tests/fixtures/*.json",
    "launcher/tests/components.rs",
    "launcher/src/screens/setup.rs",
    "launcher/tests/install_flow.rs",
    "screens/logs.rs",
    "launcher/src/screens/versions.rs",
    "launcher/src/screens/upscaler.rs",
    "screens/extras.rs",
    "launcher/src/screens/build.rs",
]
print(sum(path in text for path in old))  # erwartet: 0
PY
```

Ergebnis: `0`. Zusaetzlich ergab eine Pruefung aller backtick-Pfade unter `launcher/`
und `reports/` ohne Platzhalter (`*`, `{`, `<`, `...`) gegen den Arbeitsbaum null
fehlende Dateien.

## Builder-Hinweis

Fuer diese reine Doku-Aenderung ist kein Build oder Emulatorlauf noetig. Der Builder
kann den Pruefbefehl und `git diff HEAD -- docs/LAUNCHER_PLAN.md` pruefen; die
fremden Arbeitsbaum-Aenderungen (`opencode.json`, `run/`, `scripts/setup_build_env.sh`,
`scripts/patches_manifest.txt`, `reports/konform/issue65b/scummvm_issue65.ini`,
`scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat`) wurden nicht angefasst.
