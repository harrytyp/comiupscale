# HD packs: manifest, selection in the ScummVM menu, validation

Specification. Status 2026-11-21. None of this is built; this is the basis for the C++ work.

## Goal

The player should be able to see HD packs in the normal ScummVM menu, switch between them and check them,
without moving files and without reading the README. The game should also notice when a pack
is missing or incomplete, and say so instead of silently falling back to 8-bit.

## Non-goals

- No Rust rewrite of the pipeline. Extraction (NUTcracker) and upscaling (RealESRGAN/torch) stay
  Python. A reimplementation costs months and changes nothing about the result.
- No second updater. ScummVM is the surface the player sees anyway.
- No change to `release/linux/hd/` (binding asset storage) and no publishing without approval.

## Pack format

A pack is a directory with `hd.json` and the subfolders `backgrounds/`, `objects/`,
`objects_layers/`, `costumes/`, `fonts/`, `videos/`.

```json
{
  "schema": 1,
  "name": "esrgan-anime",
  "title": "RealESRGAN Anime 4x",
  "version": "1.0.5",
  "engine_min": "2026.2.1",
  "scale": 4,
  "created": "2026-11-20",
  "rooms": 93,
  "objects": 982,
  "videos": { "langs": ["en", "de", "es"], "resolution": "3840x2160" },
  "checksums": { "backgrounds": "sha256:...", "objects": "sha256:..." }
}
```

Required fields for display: `name`, `title`, `version`, `scale`. Everything else is optional and
is checked if present. Without `hd.json`, a directory counts as "unknown" and is
offered, but marked.

## Locations and precedence

1. `--hd-pack=<name>` or `[<domain>] hd_pack=<name>` (name in the search path)
2. `[<domain>] hd_path=<pfad>` (existing)
3. Pack directories under `<gamedir>/packs/*` and `~/.local/share/scummvm/packs/*`
4. Sibling directory `<gamedir>/../hd` (existing behavior as fallback)

## Bug that must be fixed first

Measured on 2026-11-21: `hd_path` in the ini is ignored because `ScummEngine::init()` resolves the path
before the config domain is active. The log showed `HD path from game-dir sibling: ./hd`,
although the ini named a different path. A pack switcher cannot work without this fix.

Solution: resolve later, when the room is loaded for the first time (in `room.cpp` before
`hasBackground`); there `ConfMan.getActiveDomainName()` is set. Cache the result, do not
re-resolve on room change. Alternatively in `loadGFX`, when the domain is safely set.

## Menu

Location: existing "Graphics" tab in `gui/options.cpp`, `addGraphicControls()`. Only
standard widgets, so no theme file has to be touched.

| Element | Type | Config key | Effect |
|---|---|---|---|
| "HD assets" | Checkbox | `hd_enabled` | switches off the HD layer (pure 8-bit mode) |
| "HD pack" | Popup | `hd_pack` | list of found packs with version |
| "Rescan packs" | Button | - | re-reads the directories |
| Status line | StaticText | - | "esrgan-anime 1.0.5, 93 rooms, 982 objects" or error text |

Behavior: changing `hd_pack` reloads on the next room change, no restart. If
`hd_enabled` is off, no HD texture is loaded, the game runs like original ScummVM.

## Validation

When opening the menu and when loading a pack:

1. Read `hd.json`. If missing, status "unknown pack".
2. Count required folders: `backgrounds` at least 1, `objects` at least 1.
3. Check `engine_min` against the running version. Too old: warning, loading refused.
4. Coverage: compare number of backgrounds against `rooms`. Deviation: warning.
5. Checksums, if present: only over the manifest file itself, not over 5 GB of assets.

On error: dialog with plain text and path, no silent fallback. That is the class of bug from
Issue #32 (fresh setup, unclear versions) and #25 (room without background, no message).

## Videos

From the code (`hd_video_player.cpp`), not guessed: videos are looked up via the **SAN base name**
of the game, as `<SAN>.mp4` in the pack's `videos/` folder. There are no language suffixes;
language versions differ via the game data, not via the file names. Three spellings are searched
(original, lower case, upper case), plus a rename table
(`SINKSHP` -> `SINKSHIP`), because some archive.org files are named differently.

Consequence for manifest and check:

- Field `videos.files` (number of mp4) and `videos.naming: "san"`, no language list. The language list
  from the first draft of this spec was wrong.
- Check: folder `videos/` present, at least one mp4, file names without language suffix
  (patterns like `_de`, `-es` count as suspicious and are reported).
- Fallback: if the matching mp4 is missing, the fork plays the original video. That is not an error,
  but the normal case for a pack without videos.

Affects Issue #21 (Spanish version): the mp4s for the SAN names of that version
are simply missing, and the fallback applies.

## Command line

`--hd-pack=<name>` and `--hd-path=<pfad>` for scripts and measurement runs. The
conformance runs need this anyway because they work with changing packs.

## Test plan

1. Select pack in the menu, start game, conformance run against pack: control rooms 47 and 52
   must remain pixel-exact.
2. Rename pack directory: clear message on start, game continues in 8-bit.
3. `hd.json` with wrong `engine_min`: loading refused, message names both versions.
4. `hd_enabled` off: no HD texture loaded, image identical to the original.
5. Pack change in the menu without restart: next room loads from the new pack (log line with
   pack name).

## Effort, rough

- Lazy path resolution: small, one function, high value (blocks everything else).
- Read and validate manifest: small to medium.
- Menu tab with four widgets: medium, mostly copy-paste patterns from `addGraphicControls`.
- Videos: medium, because language mapping and fallback must be checked.
- Multiple packs in parallel: almost free with the manifest, just directory logic.

## Order

1. Lazy path resolution, so that `hd_path`/`hd_pack` work at all.
2. Manifest and validation, without GUI (only log and dialog on start).
3. Menu: checkbox, popup, status line.
4. Videos and language fallback.
5. Pack management for multiple packs including rescan.
