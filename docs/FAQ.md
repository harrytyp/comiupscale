# COMI-HD - FAQ and Troubleshooting

This document contains the troubleshooting table and the known issues from the
earlier `README.md`. The installation paths are in
[`../README.md`](../README.md), the details in
[`INSTALL-DETAILS.md`](INSTALL-DETAILS.md), the launcher in
[`LAUNCHER.md`](LAUNCHER.md). The open issue list from the visual review is in
[`OFFENE-FEHLER.md`](OFFENE-FEHLER.md).

## Troubleshooting

| Problem | Cause | Fix |
|---------|-------|-----|
| No sound, no video | SDL2.dll built without audio | Rebuild SDL2 with `--enable-audio` |
| Black screen on startup | Missing game data | Check `game/` has `COMI.LA0` etc. |
| HD textures not loading | Missing `hd/` directory | Download or generate HD asset pack |
| Persistent dark overlay at top | Old build | Update to latest (includes inventory fix) |
| High GPU usage | No frame limiter in old builds | Update to latest (has ~30fps cap) |

## Known Issues

- **Inventory FLOBJ positioning:** Inventory HD textures all render at (0,0) because V8 uses a draw queue for positioning, not object coordinates. Items are visible but at the wrong position.
- **SMUSH video skip:** Fixed in latest build. `_hdDebugDumpCount` no longer affects the SMUSH player.
