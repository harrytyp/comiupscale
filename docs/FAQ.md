# COMI-HD — FAQ und Probleme

Dieses Dokument enthält die Problemtabelle und die bekannten Fehler aus dem
früheren `README.md`. Die Installationswege stehen in
[`../README.md`](../README.md), die Details in
[`INSTALL-DETAILS.md`](INSTALL-DETAILS.md), der Launcher in
[`LAUNCHER.md`](LAUNCHER.md). Die offene Fehlerliste aus der Sichtprüfung steht
in [`OFFENE-FEHLER.md`](OFFENE-FEHLER.md).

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
