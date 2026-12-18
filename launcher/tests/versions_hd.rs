use std::fs;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

mod services {
    pub use comi_hd_launcher::services::*;
}

mod platform {
    pub use comi_hd_launcher::platform::*;
}

#[path = "../src/theme.rs"]
mod theme;

#[path = "../src/screens.rs"]
mod screens;

#[path = "../src/app.rs"]
mod app;

static COUNTER: AtomicU64 = AtomicU64::new(0);

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-versions-hd-{tag}-{}-{}",
        std::process::id(),
        COUNTER.fetch_add(1, Ordering::Relaxed)
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).expect("temp dir");
    dir
}

fn repo_root() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .parent()
        .expect("repo root")
        .to_path_buf()
}

fn load_from_repo(install_dir: &Path, cache_dir: &Path) -> app::HdVersionsUi {
    app::HdVersionsUi::load(
        install_dir.to_path_buf(),
        cache_dir.to_path_buf(),
        Some(&repo_root()),
    )
}

fn render(state: app::State, size: (f32, f32)) -> Vec<rune::ElementInfo> {
    let text = rune::text::TextSystem::for_window(theme::FONT_BYTES, theme::FONT_FAMILIES);
    let mut rt: rune::Runtime<app::State> = rune::Runtime::with_text(
        state,
        app::view,
        size,
        rune::Env::new(true, 1.0),
        text,
    );
    rt.frame(0.0);
    rt.elements().to_vec()
}

fn with_ui(ui: app::HdVersionsUi, size: (f32, f32)) -> Vec<rune::ElementInfo> {
    let mut state = app::State::demo(app::Page::Versions, app::Stage::Success);
    state.hd_versions = ui;
    render(state, size)
}

fn texts_for(elements: &[rune::ElementInfo], key: &str) -> Vec<String> {
    elements
        .iter()
        .filter(|el| el.key.as_deref() == Some(key))
        .map(|el| el.text.clone().unwrap_or_default())
        .collect()
}

fn count_prefix(elements: &[rune::ElementInfo], prefix: &str) -> usize {
    elements
        .iter()
        .filter(|el| {
            el.key
                .as_deref()
                .is_some_and(|key| key.starts_with(prefix))
        })
        .count()
}

#[test]
fn production_catalog_has_nine_versions_three_selectable_six_incomplete() {
    let dir = temp_dir("repo-catalog");
    let ui = load_from_repo(&dir.join("install"), &dir.join("cache"));
    assert_eq!(ui.catalog_error, None);
    assert_eq!(ui.catalog.versions.len(), 9);
    let rows = services::catalog::version_rows(&ui.catalog, None, None);
    assert_eq!(rows.len(), 9);
    let selectable: Vec<&str> = rows
        .iter()
        .filter(|row| row.selectable)
        .map(|row| row.version.version.as_str())
        .collect();
    assert_eq!(selectable, vec!["1.0.10", "1.0.9", "1.0.8"]);
    assert_eq!(rows.iter().filter(|row| !row.selectable).count(), 6);

    let elements = with_ui(ui, (1280.0, 800.0));
    assert_eq!(count_prefix(&elements, "version-row-"), 9);
    let unavailable = texts_for(&elements, "version-unavailable");
    assert_eq!(unavailable.len(), 6);
    assert!(unavailable
        .iter()
        .all(|text| text == "nicht auswählbar: unvollständige Assets"));
    assert_eq!(texts_for(&elements, "version-installed").len(), 0);
    assert_eq!(texts_for(&elements, "version-list-title"), vec!["Versionen (9)"]);
}

#[test]
fn state_doc_version_marks_installed_row() {
    let dir = temp_dir("installed");
    let install = dir.join("install");
    fs::create_dir_all(&install).expect("install dir");
    fs::write(
        install.join("comi-hd-state.json"),
        r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.75", "hd_version": "1.0.10"}"#,
    )
    .expect("write state");
    let ui = load_from_repo(&install, &dir.join("cache"));
    assert_eq!(ui.catalog_error, None);
    assert_eq!(ui.installed_version.as_deref(), Some("1.0.10"));
    let rows = services::catalog::version_rows(
        &ui.catalog,
        ui.installed_version.as_deref(),
        ui.installed_version.as_deref(),
    );
    let installed: Vec<&str> = rows
        .iter()
        .filter(|row| row.installed)
        .map(|row| row.version.version.as_str())
        .collect();
    assert_eq!(installed, vec!["1.0.10"]);
    assert_eq!(rows.iter().filter(|row| row.selected).count(), 1);

    let elements = with_ui(ui, (1280.0, 800.0));
    let installed_texts = texts_for(&elements, "version-installed");
    assert_eq!(installed_texts, vec!["installiert"]);
    assert_eq!(count_prefix(&elements, "version-row-"), 9);
}

#[test]
fn missing_catalog_shows_error_with_zero_rows() {
    let dir = temp_dir("missing");
    let ui = app::HdVersionsUi::load(
        dir.join("install"),
        dir.join("cache"),
        None,
    );
    assert!(ui.catalog.versions.is_empty());
    let error = ui.catalog_error.clone().expect("catalog error");
    assert!(error.contains("hd_versions.json"), "{error}");

    let elements = with_ui(ui, (1280.0, 800.0));
    assert_eq!(count_prefix(&elements, "version-row-"), 0);
    assert_eq!(texts_for(&elements, "version-list-title"), vec!["Versionen (0)"]);
    let errors = texts_for(&elements, "version-catalog-error");
    assert_eq!(errors.len(), 1);
    assert!(errors[0].contains("hd_versions.json"), "{errors:?}");
}

#[test]
fn corrupt_catalog_shows_error_with_zero_rows() {
    let dir = temp_dir("corrupt");
    let install = dir.join("install");
    fs::create_dir_all(&install).expect("install dir");
    fs::write(install.join("hd_versions.json"), "{ not json").expect("write corrupt catalog");
    let ui = app::HdVersionsUi::load(install, dir.join("cache"), None);
    assert!(ui.catalog.versions.is_empty());
    let error = ui.catalog_error.clone().expect("catalog error");
    assert!(!error.trim().is_empty());

    let elements = with_ui(ui, (1280.0, 800.0));
    assert_eq!(count_prefix(&elements, "version-row-"), 0);
    assert_eq!(texts_for(&elements, "version-list-title"), vec!["Versionen (0)"]);
    let errors = texts_for(&elements, "version-catalog-error");
    assert_eq!(errors.len(), 1);
    assert!(!errors[0].trim().is_empty());
}

#[test]
fn demo_state_keeps_demo_catalog_unchanged() {
    let state = app::State::demo(app::Page::Versions, app::Stage::Success);
    assert_eq!(state.hd_versions.catalog, services::catalog::demo_catalog());
    assert_eq!(state.hd_versions.catalog_error, None);
    assert_eq!(state.hd_versions.installed_version.as_deref(), Some("1.0.11"));

    let elements = render(state, (1280.0, 800.0));
    assert_eq!(count_prefix(&elements, "version-row-"), 9);
    assert_eq!(texts_for(&elements, "version-installed"), vec!["installiert"]);
    assert_eq!(texts_for(&elements, "version-selected"), vec!["gewählt"]);
    assert_eq!(texts_for(&elements, "version-unavailable").len(), 1);
    assert_eq!(texts_for(&elements, "version-list-title"), vec!["Versionen (9)"]);
    assert_eq!(texts_for(&elements, "version-catalog-error").len(), 0);
}
