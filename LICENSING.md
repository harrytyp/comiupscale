# Licensing

COMI-HD is a fan project. This file states what is licensed, what is not, and how the game
art is handled.

## Code and documentation

The whole repository is distributed under the **GNU General Public License v3.0**, the same
license ScummVM uses. `LICENSE` carries the license text, `scummvm/fork/COPYING`,
`scummvm/fork/COPYRIGHT` and `scummvm/fork/LICENSES/` are untouched upstream files.

That covers the ScummVM fork, the helper scripts, the tools and the documentation.

The separate MIT license that earlier versions shipped for `docs/`, `scripts/` and `tools/`
is withdrawn as of 2026-12-03. Two licenses on one repository only raised the question of
which file falls under which, and scripts that build the fork are part of the same work.

Third-party components bundled with ScummVM keep their own licenses, listed in
`scummvm/fork/LICENSES/`. Nothing there is changed.

## Game data and art

**No license is granted for any game data or game art.** Turning the original art into 4x
textures is a modification of material owned by LucasArts and Disney. We hold no rights in
that material and cannot license it to anyone.

That applies to the extracted originals (backgrounds, objects, object layers, costumes,
fonts, cutscene frames) and equally to everything derived from them, including the upscaled
HD packs.

What follows from that:

- This repository contains no game data and no game art. `.gitignore` keeps it out.
- The HD packs offered in the releases are builds made from a copy of the game. They are
  meant for use with a legally acquired copy of the game, for personal use.
- No right to redistribute, publish or sell those packs is granted. Passing them on is not
  covered by this project.
- Nobody involved in this project claims authorship of the artwork.
- If a rights holder objects, the packs are removed.

The upscaling pipeline itself, meaning the scripts that read a legally acquired copy and
produce the packs, is part of the GPL-licensed code.

## Trademarks

Curse of Monkey Island, LucasArts and Disney are trademarks of their respective owners.
ScummVM is a trademark of the ScummVM team. This project is not affiliated with, endorsed
by or supported by any of them.
