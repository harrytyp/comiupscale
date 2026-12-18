# COMI Launcher: Einzelassets je HD-Version auf der Versionsseite

Branch: `versions-einzelassets` (Basis `origin/main`, Stand `be6fd68e`).
Rolle: coder. Kein Build, kein `cargo`, keine Emulation, keine Messung.

## Ziel und Ergebnis

`versions_window` in `launcher/src/screens.rs` zeigt je Version mit nicht leerer
`version.assets` einen Kopf `version-assets-{i}` mit der Anzahl (`Assets: N`) und je
Asset eine Zeile `version-asset-{i}-{j}`. Die Zeile enthaelt Dateiname, Bausteine
(`components.join("/")`), Verwendung (`usage`) und den Marker `optional` genau dann,
wenn `asset.optional` true ist. Ohne Assets bleibt die Zeile unveraendert.

Vorhandene Keys bleiben erhalten: `version-row-{i}`, `version-meta-{i}`,
`version-installed`, `version-selected`, `version-unavailable`; `version-row-` zaehlt
im Demo-Katalog weiter 9 Zeilen. Da `demo_catalog()` weiterhin `assets: Vec::new()`
setzt, bleibt der Snapshot `versions-640x400.png` unveraendert.

## Diff (`launcher/src/screens.rs`)

```diff
diff --git a/launcher/src/screens.rs b/launcher/src/screens.rs
index f4207fe1..91c79697 100644
--- a/launcher/src/screens.rs
+++ b/launcher/src/screens.rs
@@ -1658,6 +1658,19 @@ fn logs(stage: Stage, compact: bool, state: &State) -> El {
         .child(actions)
 }
 
+fn asset_line(a: &crate::services::catalog::CatalogAsset) -> String {
+    let mut line = format!(
+        "{} · {} · {}",
+        a.filename,
+        a.components.join("/"),
+        a.usage
+    );
+    if a.optional {
+        line.push_str(" · optional");
+    }
+    line
+}
+
 fn versions_window(compact: bool, state: &State) -> El {
     let p = theme::palette();
     let ui = &state.hd_versions;
@@ -1702,6 +1715,23 @@ fn versions_window(compact: bool, state: &State) -> El {
                 .font(theme::body_style(11.0, 400.0))
                 .color(p.parchment_dim),
             );
+        if !version.assets.is_empty() {
+            item = item.child(
+                text(format!("Assets: {}", version.assets.len()))
+                    .key(format!("version-assets-{i}"))
+                    .font(theme::body_style(11.0, 600.0))
+                    .color(p.parchment_dim),
+            );
+            for (j, asset) in version.assets.iter().enumerate() {
+                item = item.child(
+                    text(asset_line(asset))
+                        .key(format!("version-asset-{i}-{j}"))
+                        .font(theme::body_style(10.0, 400.0))
+                        .color(p.parchment_dim)
+                        .wrap(),
+                );
+            }
+        }
         if row.installed {
             item = item.child(
                 text("installiert")
@@ -3539,3 +3569,72 @@ fn update(stage: Stage, compact: bool, state: &State) -> El {
         .child(actions)
 }
 
+#[cfg(test)]
+mod tests {
+    use super::*;
+    use crate::services::catalog::CatalogAsset;
+
+    fn asset(
+        filename: &str,
+        components: &[&str],
+        usage: &str,
+        optional: bool,
+    ) -> CatalogAsset {
+        CatalogAsset {
+            filename: filename.to_owned(),
+            url: format!("https://example.invalid/{filename}"),
+            size: 123,
+            sha256: "0".repeat(64),
+            components: components.iter().map(|c| (*c).to_owned()).collect(),
+            usage: usage.to_owned(),
+            optional,
+        }
+    }
+
+    #[test]
+    fn asset_line_shows_components_usage_and_optional_marker() {
+        let optional = asset("hd_assets_part2.zip", &["backgrounds", "objects"], "optional", true);
+        assert_eq!(
+            asset_line(&optional),
+            "hd_assets_part2.zip · backgrounds/objects · optional · optional"
+        );
+        let required = asset("hd_patch_v1.0.9.zip", &[], "recipe", false);
+        assert_eq!(asset_line(&required), "hd_patch_v1.0.9.zip ·  · recipe");
+        assert!(!asset_line(&required).contains("· optional"));
+    }
+
+    #[test]
+    fn versions_window_lists_assets_of_first_version() {
+        let mut state = crate::app::State::demo(crate::app::Page::Versions, crate::app::Stage::Empty);
+        state.hd_versions.catalog.versions.truncate(1);
+        state.hd_versions.catalog.versions[0].assets = vec![
+            asset("hd_assets_part2.zip", &["costumes"], "optional", true),
+            asset("hd_patch_v1.0.9.zip", &["backgrounds", "objects"], "recipe", false),
+        ];
+        let text = rune::text::TextSystem::for_window(
+            crate::theme::FONT_BYTES,
+            crate::theme::FONT_FAMILIES,
+        );
+        let mut rt: rune::Runtime<crate::app::State> = rune::Runtime::with_text(
+            state,
+            crate::app::view,
+            (640.0, 400.0),
+            rune::Env::new(true, 1.0),
+            text,
+        );
+        rt.frame(0.0);
+        let els = rt.elements();
+        let keys: Vec<&str> = els.iter().filter_map(|e| e.key.as_deref()).collect();
+        for key in ["version-row-0", "version-meta-0", "version-assets-0", "version-asset-0-0", "version-asset-0-1"] {
+            assert!(keys.contains(&key), "missing key {key}");
+        }
+        let asset0 = els
+            .iter()
+            .find(|e| e.key.as_deref() == Some("version-asset-0-0"))
+            .and_then(|e| e.text.as_deref())
+            .unwrap_or("");
+        assert!(asset0.contains("hd_assets_part2.zip"), "{asset0}");
+        assert!(asset0.contains("costumes"), "{asset0}");
+        assert!(asset0.contains("optional"), "{asset0}");
+    }
+}
```

## Erwartete Keys

- `version-assets-{i}`: Kopf mit `Assets: <Anzahl>`, nur bei `!version.assets.is_empty()`.
- `version-asset-{i}-{j}`: Zeile je Asset mit Dateiname, `components.join("/")`,
  `usage`, Marker `optional` nur bei `asset.optional == true`.
- Unveraendert vorhanden: `version-row-{i}` (Demo-Katalog: 9), `version-meta-{i}`,
  `version-installed`, `version-selected`, `version-unavailable`.
- Im Test mit einer Version und 2 Assets: `version-row-0`, `version-meta-0`,
  `version-assets-0`, `version-asset-0-0`, `version-asset-0-1`.

## Tests

In `launcher/src/screens.rs` als `#[cfg(test)] mod tests` (keine neue Datei unter
`launcher/tests/`):

- `asset_line_shows_components_usage_and_optional_marker`: `optional=true` mit zwei
  Bausteinen und `optional=false` mit leeren Bausteinen.
- `versions_window_lists_assets_of_first_version`: `State::demo` mit gesetztem
  Katalog, zwei Assets an Index 0, Keys werden ohne Dateisystemzugriff geprueft. Der
  Test baut den Rune-Runtime direkt auf (nicht ueber den Bindungs-Helper), damit
  `screens.rs` auch in den Integrationstests mit `#[path] mod screens;` kompiliert.

## Builder-Auftrag

```
./launcher/cargo.sh test --bin comi-hd-launcher
./launcher/cargo.sh test --test snapshots
```

Kein Score bewegt: COMI 12 offene Issues / 982 HD-Objekte / 0 fehlende State-Dateien
(`scores.md` 09:03Z). Keine Produktionskatalog-Aenderung (`hd_versions.json` hat
weiterhin kein `assets`).

## Builder-Pruefung (18.12.2026)

Im Lane-Worktree auf `ff2f7b73` (Basis `be6fd68e`), vorher `touch
launcher/src/screens.rs` gegen den gemeinsamen `CARGO_TARGET_DIR`:

- `./launcher/cargo.sh check`: rc=0.
- `./launcher/cargo.sh test --bin comi-hd-launcher -- --list`: 114 Tests; nach
  `touch` sind die neuen `screens::tests` enthalten.
- `./launcher/cargo.sh test --bin comi-hd-launcher`: rc=0, 114 passed / 0 failed;
  `screens::tests::asset_line_shows_components_usage_and_optional_marker` und
  `screens::tests::versions_window_lists_assets_of_first_version` je genau einmal
  mit `ok`. Ein erster Lauf traf den bekannten vorbestehenden Temp-Datei-Flake in
  `services::components::tests::repair_features_music_only_needs_only_ffmpeg_spec`
  (`sha()` PID+Laenge); Wiederholung gruen.
- `./launcher/cargo.sh test`: rc=0, 39 Testgruppen, 496 passed / 0 failed / 0
  ignored. Darin `versions_hd`, `versions_sicht` (u.a.
  `full_state_doc_shows_all_three_versions`, `smoke_selftest_tree_and_headless_png`,
  `versions_page_headless_png_and_tree_nodes`) und `snapshots_match_with_pixel_tolerance`
  gruen; `versions-640x400.png` unveraendert. Die zwei neuen `screens`-Tests laufen
  wegen `#[path = "../src/screens.rs"] mod screens;` zusaetzlich in 15
  Integrationstests (464 + 2*16 = 496).
- C++-Build: Slot-Worktree hat kein `build-x11`; im Haupt-Repo
  `scummvm/fork/build-x11` `flock /opt/data/projects/comi-hd/autopilot/build.lock
  make -j1`: rc=0 (Branch aendert kein C++).
