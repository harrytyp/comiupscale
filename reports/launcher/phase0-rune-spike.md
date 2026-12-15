# COMI Launcher Phase 0.1 + 0.2 — Rune-Spike

## Pin

- Rune: `https://github.com/anomalyco/rune`
- Rev: `10bb7a6ce9b1091a23865652ffe6fefdb19ce8fd` (`launcher/RUNE_REV`, Git-Dependency und alle vier `[patch.crates-io]`-Eintraege `wgpu`, `wgpu-hal`, `naga`, `parley_engine` auf demselben Rev)
- Rust: stable `1.100.1` (`rustc 1.100.1`), `launcher/rust-toolchain.toml` auf `channel = "stable"`
- Rune-Features: `default-features = false, features = ["embedded-fonts", "json"]`

## Rune-API (aus der gepinnten Quelle)

- Headless-GPU-Weg: `Gpu::headless()` (`crates/rune/src/render/device.rs:254`), `Renderer::new` (`crates/rune-render/src/lib.rs:507`), `Offscreen::new` (`crates/rune-render/src/offscreen.rs:26`), `Renderer::render_runtime_to_offscreen` (`crates/rune/src/render/offscreen.rs:7`), Readback `Offscreen::read` (`crates/rune-render/src/offscreen.rs:160`), PNG `render::write_png` (`crates/rune/src/render/offscreen.rs:196`). Beispiel: `examples/site-scenes/src/main.rs:398`.
- Runes `HeadlessStepper` (`crates/rune/src/tooling/headless/stepper.rs:406`) wurde bewusst nicht genutzt: Im gepinnten Rev liefert die Kombination `debug_assertions + json` ohne `devtools/test` den Stub (`crates/rune/src/tooling/headless.rs:133-139`), und `devtools` fuehrte auf dieser Maschine beim Kompilieren des `rune`-Crates zu OOM (siehe unten).
- Elementbaum: `Runtime::elements() -> Vec<ElementInfo>` (`crates/rune/src/runtime/elements.rs:301`, `ElementInfo` ab `:35`). `tree_json` ist in diesem Rev `pub(crate)` (`crates/rune/src/tooling/trace/tree.rs:31`), daher druckt die CLI deterministisch `index / role / path / rect / key / label / text` je Element.

## Gates (alle Exit 0)

Shell-Env fuer alle Befehle: `PATH=/opt/data/home/.npm-global/bin:$PATH CARGO_TARGET_DIR=/opt/data/cache/rune-target-launcher CARGO_BUILD_JOBS=1 CARGO_PROFILE_DEV_DEBUG=0 CARGO_INCREMENTAL=0`

1. `cargo check --manifest-path launcher/Cargo.toml` — Exit 0 (final inkrementell 3 s; erster erfolgreicher Lauf 87 s)
2. `cargo test --manifest-path launcher/Cargo.toml` — Exit 0: 5 Unit-Tests + 1 Smoke-Test (`smoke_selftest_tree_and_headless_png`) bestanden; erster vollstaendiger Build 7m55s, final inkrementell 9 s
3. `cargo run --manifest-path launcher/Cargo.toml -- --selftest` — Exit 0: `selftest ok: page=home elements=5`
4. `cargo run --manifest-path launcher/Cargo.toml -- --headless --page home --size 640x400 --out launcher/tests/snapshots/hello.png` — Exit 0: `headless ok: page=home size=640x400 out=launcher/tests/snapshots/hello.png`
   - Datei: `launcher/tests/snapshots/hello.png`, 1.024.556 Bytes, 640x400
   - Signatur: `89504e470d0a1a0a` (`\x89PNG\r\n\x1a\n`; `file`/`xxd` sind auf dem Host nicht installiert, daher per Python/`od`-Weg geprueft)
   - `cargo run --manifest-path launcher/Cargo.toml -- --dump-tree` — Exit 0, 5 Elemente, enthaelt `app`, `title`, `page-title`, `play-button`

PNG-Pfad: `launcher/tests/snapshots/hello.png`. `--dump-tree` schreibt standardmaessig nach stdout, mit `--out <file>` auch in eine Datei.

## Hinweise / Blocker unterwegs

- Volles Rune-Default-Feature-Set und `devtools`/`cpu-boot` liefen beim `rune`-Crate in `SIGKILL` (OOM) bei ~2,6 GiB freiem RAM. Mit minimalen Features (`embedded-fonts`, `json`) und `CARGO_PROFILE_DEV_DEBUG=0` baut es stabil.
- Auf diesem Host gibt es keine System-Vulkan-ICD (`/etc/vulkan/icd.d` leer). Die Binary nutzt daher fuer `--headless` die vorhandene SwiftShader-ICD (`/usr/lib/chromium/vk_swiftshader_icd.json`) per Re-Exec mit `VK_ICD_FILENAMES`, falls weder System-ICD noch Env-Variable gesetzt sind. Das ist ein Host-Workaround, kein Teil der UI. Reproduzierbar auch explizit mit `VK_ICD_FILENAMES=/usr/lib/chromium/vk_swiftshader_icd.json`.

## Offene Punkte fuer Phase 0.3/0.4

- CI- und Release-Feature-Set festlegen: `tooling`/`devtools` fuer Runes `HeadlessStepper` und `--snap`/`--tree` braucht mehr RAM/Platte; auf CI entweder mehr RAM oder schlanken Offscreen-Weg wie hier dokumentieren.
- Linux-CI braucht eine Vulkan-ICD (`mesa-vulkan-drivers`/lavapipe) oder ein gepflegtes `VK_ICD_FILENAMES`; SwiftShader-Pfad nicht als Produktabhaengigkeit uebernehmen.
- Phase 0.3 (Ordnerdialog, Prozessstart/-baum, Tray, URL-Oeffnen, Benachrichtigungen, Icon) ist in diesem Lauf nicht geprueft; `x11`-Feature wurde aus RAM-Gruenden nicht aktiviert, Plattform-Shims separat bewerten.
- `--dump-tree` ist aktuell eine eigene deterministische Textausgabe aus `Runtime::elements()`; falls spaeter Runes JSON-Baum (`--tree`/`tree_json_core`) gewuenscht ist, braucht es das `tooling`-Feature oder einen Upstream-Pin mit oeffentlicher API.
