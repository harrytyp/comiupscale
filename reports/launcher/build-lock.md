# Launcher-Builds serialisieren (OOM 15.12.2026)

## Vorfall

Der Host hat 15,8 GB RAM und keinen Swap; frei sind wegen anderer Container
dauerhaft nur ca. 1,5 bis 2,1 GB. Der Hermes-Container laeuft ohne eigene
Speichergrenze (cgroup `memory.max = max`, Spitze 7,3 GB, `oom_kill = 73`
kumuliert). Am Abend des 15.12. liefen zwei Rust-Builds gleichzeitig (opencode-
Lane in `/opt/data/worktrees/comi-b` mit Standard-Profil und eigenem 1,3-GB-
Target, dazu `cargo test` im Hauptcheckout). Folge:

- 21:56:15 Hermes: `event loop stalled 6.6s`; 21:56:58: 44,1 s, MCP-Keepalives
  liefen in Timeouts.
- 21:56:59 Gateway-Prozess starb abrupt (Watchdog-Faulthandler-Dump,
  `gateway-exit-diag.log` nur neuer Start), s6 startete 21:57:09 neu,
  Telegram wieder verbunden 21:58:06 (ca. 1 Minute Ausfall).
- 21:59:43 letzter Eintrag der opencode-Lane (`cargo test`), danach kein
  Ergebnis, kein Commit: Lane vom OOM-Killer erwischt.

## Massnahme

`launcher/cargo.sh` (neu, ausfuehrbar): einziger Aufrufweg fuer Launcher-Builds.

```
launcher/cargo.sh check
launcher/cargo.sh test --bin comi-hd-launcher
launcher/cargo.sh run -- --selftest
```

- `flock -w 3600` auf `$COMI_BUILD_LOCK`, Standard
  `/opt/data/projects/comi-hd/autopilot/build.lock`; ohne `flock` (macOS) direkt
  `cargo`.
- `CARGO_TARGET_DIR=/opt/data/cache/rune-target-launcher` (gemeinsam, kein
  Target je Worktree), `CARGO_BUILD_JOBS=1`, `CARGO_PROFILE_DEV_DEBUG=0`,
  `CARGO_PROFILE_TEST_DEBUG=0`, `CARGO_INCREMENTAL=0`,
  `VK_ICD_FILENAMES` fuer Headless.
- Getestet: `launcher/cargo.sh check` Exit 0, 8 s.

Hinweis in `comi-hd/references/launcher-builds.md` abgelegt (SKILL.md ist
bereits ueber 100 kB, Patch abgelehnt).

## Lane-Entwurf zu Phase 2.5

Der OOM-getroffene opencode-Lauf (`ses_d84564306ffe77GXBfuXHgO46O`, Branch
`launcher-components`, Worktree `/opt/data/worktrees/comi-b`) hatte eine
eigene `launcher/src/services/components.rs` (1099 Zeilen, 39 KB) plus
`mod.rs`-Eintrag gebaut, aber nicht committet. Nichts geloescht: der Entwurf
liegt unveraendert im Worktree. Auf `main` gilt die getestete Fassung
`f3bed5fa` (45 Tests gruen); ein spaeterer Vergleich beider Fassungen bleibt
moeglich.
