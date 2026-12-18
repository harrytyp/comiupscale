# Bericht: Baum in `docs/STRUCTURE.md` aktualisiert

Branch: `doku-structure`
Basis: `6de31959` (`origin/main`)
Geändert: nur `docs/STRUCTURE.md` und dieser Bericht. Kein Build, kein `cargo`, keine
Emulation, keine Messung.

## Prüfbefehl

Geprüft wurden alle im Baum genannten Strukturpfade ohne die bewusst ungetrackten
Nutzerordner aus der Tabelle "What's Untracked" (`assets/`, `game/`, `dumps/`) sowie ohne
die beiden ausdrücklich als "nicht mehr im Repo" markierten Altpfade. Die Prüfung lief
gegen `/opt/data/local/comi-hd-repo`, weil `scummvm/fork/config.h` und
`scummvm/fork/config.mk` gitignoriert sind und in einem frischen Worktree nicht
ausgecheckt vorliegen.

```bash
python3 - <<'EOF'
import os
root = "/opt/data/local/comi-hd-repo"
paths = [
"scummvm/fork/engines/scumm/gfx.cpp",
"scummvm/fork/engines/scumm/scumm.cpp",
"scummvm/fork/engines/scumm/charset.cpp",
"scummvm/fork/engines/scumm/module.mk",
"scummvm/fork/config.h",
"scummvm/fork/config.mk",
"scummvm/patches",
"config/hd_manifest.json",
"config/object_map.json",
"config/upscale",
"docs",
"scripts",
"setup_wizard",
"setup.py",
"setup.sh",
"tests",
"tools/nutcracker",
"tools/nutcracker-Windows_X64",
"tools/fonts",
"tools/realesrgan-ncnn-vulkan-*",
"README.md",
"requirements.txt",
".gitignore",
]
missing = []
for p in paths:
    if '*' in p:
        import glob
        ok = bool(glob.glob(os.path.join(root, p)))
    else:
        ok = os.path.exists(os.path.join(root, p))
    print(("OK  " if ok else "MISS"), p)
    if not ok: missing.append(p)
print("missing:", len(missing))
EOF
```

### Vorher

```text
OK   scummvm/fork/engines/scumm/gfx.cpp
OK   scummvm/fork/engines/scumm/scumm.cpp
OK   scummvm/fork/engines/scumm/charset.cpp
OK   scummvm/fork/engines/scumm/module.mk
OK   scummvm/fork/config.h
OK   scummvm/fork/config.mk
OK   scummvm/patches
OK   config/hd_manifest.json
OK   config/object_map.json
OK   config/upscale
OK   docs
OK   scripts
OK   setup_wizard
OK   setup.py
OK   setup.sh
OK   tests
OK   tools/nutcracker
MISS tools/nutcracker-Windows_X64
OK   tools/fonts
MISS tools/realesrgan-ncnn-vulkan-*
OK   README.md
OK   requirements.txt
OK   .gitignore
missing: 2
```

### Nachher

```text
OK   scummvm/fork/engines/scumm/gfx.cpp
OK   scummvm/fork/engines/scumm/scumm.cpp
OK   scummvm/fork/engines/scumm/charset.cpp
OK   scummvm/fork/engines/scumm/module.mk
OK   scummvm/fork/config.h
OK   scummvm/fork/config.mk
OK   scummvm/patches
OK   config/hd_manifest.json
OK   config/object_map.json
OK   config/upscale
OK   docs
OK   launcher
OK   scripts
OK   setup_wizard
OK   setup.py
OK   setup.sh
OK   tests
OK   tools/nutcracker
OK   tools/fonts
OK   README.md
OK   requirements.txt
OK   .gitignore
missing: 0
```

Die beiden Altpfade `tools/nutcracker-Windows_X64/` und
`tools/realesrgan-ncnn-vulkan-*` stehen nach der Änderung ausdrücklich als "nicht mehr im
Repo" im Baum; `tools/nutcracker/` und `tools/fonts/` existieren und sind gelistet.

## Geänderte Stellen (alt/neu)

### 1. Baum: `launcher/` aufgenommen

Alt:

```text
├── docs/                          ← All documentation
├── scripts/                       ← Pipeline scripts
```

Neu:

```text
├── docs/                          ← All documentation
├── launcher/                      ← COMI HD Launcher (Rust 2024 + Rune, Paket comi-hd-launcher)
├── scripts/                       ← Pipeline scripts
```

### 2. Baum: Werkzeugpfade berichtigt und `tools/fonts/` ergänzt

Alt:

```text
├── tools/                         ← Third-party tools
│   ├── nutcracker/                ← Export tool (Python source)
│   ├── nutcracker-Windows_X64/    ← Export tool (Windows binary)
│   └── realesrgan-ncnn-vulkan-*  ← AI upscaler
```

Neu:

```text
├── tools/                         ← Third-party tools
│   ├── nutcracker/                ← Export tool (Python source)
│   ├── fonts/                     ← Font-Sheet-Builder (Python)
│   ├── nutcracker-Windows_X64/    ← nicht mehr im Repo (heute tools/nutcracker/)
│   └── realesrgan-ncnn-vulkan-*  ← nicht mehr im Repo (kein Ersatz in tools/)
```

### 3. Tabelle "What's Tracked in Git": `launcher/` ergänzt

Alt:

```text
| `docs/` | All project documentation |
| `setup_wizard/` + `setup.py` | MI3-themed setup wizard |
```

Neu:

```text
| `docs/` | All project documentation |
| `launcher/` | COMI HD Launcher (Rust 2024 + Rune, Paket `comi-hd-launcher`) |
| `setup_wizard/` + `setup.py` | MI3-themed setup wizard |
```

## Builder-Prüfung

Kein Build, keine Emulation, kein `cargo`, keine Messung durchgeführt. Zu prüfen:
`git show --stat HEAD` nennt nur `docs/STRUCTURE.md` und
`reports/launcher/doku-structure-report.md`; obige Pfadprüfung liefert nachher
`missing: 0`; die drei geänderten Stellen stimmen mit dem Arbeitsbaum überein.
Fremde Arbeitsbaum-Änderungen (`opencode.json`, `run/`,
`scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat`) bleiben unberührt.
