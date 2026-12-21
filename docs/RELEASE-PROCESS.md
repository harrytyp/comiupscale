# Texture updates: the process

Binding for every change to shipped textures (backgrounds, objects, object layers,
costumes, fonts). Goal: the user never downloads a pack again that they already have, and every change
arrives via the updater without anyone copying files by hand.

## Rules

1. **Do not rebuild a pack when only files change.** A change package contains exactly the
   changed files, usually a few kilobytes to megabytes. 922 MB upload for two files is an
   error, not thoroughness.
2. **Full packs only at a cut:** new base pack, new folder structure, or when
   more than about a third of all files change. Then record a new version in
   `scripts/assets_manifest.txt` and build the change packages on top of it.
3. **Every change package is checked before it counts as done:** download into an empty target,
   compare checksums of the swapped files, second run reports "angewendet: 0".
4. **Checksums are mandatory.** The ZIP carries a `SHA256SUMS`, and the manifest carries the
   SHA-256 of the ZIP itself. `patch_apply.sh` aborts on deviation.
5. **Visual review is part of it.** Every texture change gets an HTML at original resolution with
   before/after from the running game, not just a file diff. Procedure:
   `skills/comi-hd/references/visual-review-html.md`.
6. **Nothing gets deleted.** Old releases and assets stay in place until Kolja approves.
7. **Pipeline first.** If the same bug occurs in several files, the cause is fixed in the
   pipeline and a check step is added, not every file repped individually.

## Procedure in five steps

```bash
# 1. Replace file(s) in the release directory (and in the production pack if the two are separate)
cp neu.png release/linux/hd/costumes/...

# 2. Update the manifest of shipped assets
.venv-upscale/bin/python scripts/asset_manifest.py

# 3. Build change package, create release, update manifest (one command)
bash scripts/release_patch.sh hd_assets_v1.0.10 \
     --notiz "Short note on what was swapped and which issue" \
     -- costumes/LFLF_0013_AKOS_0063_aframe_9.png costumes/LFLF_0013_AKOS_0063_aframe_10.png

# 4. Counter-check into an empty target
T=$(mktemp -d)
bash scripts/install.sh --aktualisieren --ziel "$T"
md5sum "$T/hd/costumes/<datei>" release/linux/hd/costumes/<datei>   # must be identical
bash scripts/install.sh --aktualisieren --ziel "$T"                 # must report "angewendet: 0"

# 5. Commit and push
git add scripts/patches_manifest.txt docs/asset-manifest.txt
git commit -m "assets: <what> swapped (<issue>)"
```

## Who reads what

- The user path is the launcher (`launcher/`, `docs/LAUNCHER.md`). It runs the
  HD version catalog `hd_versions.json` with recipes and the update/patch services
  (`launcher/src/services/catalog.rs:436`, `launcher/src/services/catalog.rs:1048`,
  `launcher/src/services/patch.rs:386`, `launcher/src/services/updater.rs:1005`).
  At this state, the Setup, Packs and Update screens are not yet wired to real
  runs (`reports/launcher/phase32-bericht.md:97-100`,
  `reports/launcher/phase51-report.md:82-86`,
  `reports/launcher/phase52-report.md:100-102`,
  `reports/launcher/phase53-report.md:93-95`).
- Until these screens are wired, the documented counter-check remains the
  existing developer wrapper `scripts/install.sh` (deprecated, but
  functional; `scripts/install.sh:2-4`): `--holen` installs,
  `--aktualisieren` pulls only change packages. The buttons **Texturen holen** and
  **Texturen aktualisieren** belong to the also deprecated developer GUI
  `setup_wizard/gui.py` (`reports/launcher/phase83-report.md:12-13`) and call
  the same commands (`scripts/install.sh:40-43`).
- Applied packages are listed in `<ziel>/hd/.patches`, so nothing is loaded twice.
- If a change package is missing from the manifest, it never arrives. That line is the delivery switch.
- A new texture version becomes `complete: true` in the launcher catalog only if its
  recipe is in `scripts/patches_manifest.txt` and
  `scripts/generate_release_catalog.py` checks all assets; otherwise it remains visible as
  `complete: false` (`reports/launcher/phase54-report.md:12-26`,
  `reports/launcher/phase54-report.md:132-135`).

## Limits

- Change packages only replace files. Deleted files are not removed by the updater.
- The same path applies to videos and music, but they live in their own packages.
- A change package is not a rollback. Going back works only via a new package with the old state.
