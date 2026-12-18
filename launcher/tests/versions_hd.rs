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

fn runtime(state: app::State, size: (f32, f32)) -> rune::Runtime<app::State> {
    let text = rune::text::TextSystem::for_window(theme::FONT_BYTES, theme::FONT_FAMILIES);
    let mut rt: rune::Runtime<app::State> = rune::Runtime::with_text(
        state,
        app::view,
        size,
        rune::Env::new(true, 1.0),
        text,
    );
    rt.frame(0.0);
    rt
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
    assert_eq!(state.hd_versions.selected_version.as_deref(), Some("1.0.11"));
    assert_eq!(state.hd_versions.report, None);
    assert_eq!(state.hd_versions.error, None);
    assert!(!state.hd_versions.confirmed);

    let elements = render(state, (1280.0, 800.0));
    assert_eq!(count_prefix(&elements, "version-row-"), 9);
    assert_eq!(texts_for(&elements, "version-installed"), vec!["installiert"]);
    assert_eq!(texts_for(&elements, "version-selected"), vec!["gewählt"]);
    assert_eq!(texts_for(&elements, "version-unavailable").len(), 1);
    assert_eq!(texts_for(&elements, "version-list-title"), vec!["Versionen (9)"]);
    assert_eq!(texts_for(&elements, "version-catalog-error").len(), 0);
}

#[test]
fn selectable_row_is_clickable_incomplete_row_is_not() {
    let dir = temp_dir("row-click");
    let ui = load_from_repo(&dir.join("install"), &dir.join("cache"));
    let rows = services::catalog::version_rows(&ui.catalog, None, None);
    let selectable_index = rows
        .iter()
        .position(|row| row.selectable)
        .expect("selectable row");
    let incomplete_index = rows
        .iter()
        .position(|row| !row.selectable)
        .expect("incomplete row");
    let target = rows[selectable_index].version.version.clone();

    let mut state = app::State::demo(app::Page::Versions, app::Stage::Empty);
    state.hd_versions = ui;
    let mut rt = runtime(state, (1280.0, 800.0));
    rt.click(&format!("version-item-{selectable_index}"));
    assert_eq!(rt.state.hd_versions.selected_version.as_deref(), Some(target.as_str()));
    assert_eq!(rt.state.stage, app::Stage::Empty);

    rt.click(&format!("version-item-{incomplete_index}"));
    assert_eq!(
        rt.state.hd_versions.selected_version.as_deref(),
        Some(target.as_str()),
        "clicking an incomplete row must keep the selection"
    );
    let elements = rt.elements().to_vec();
    assert_eq!(texts_for(&elements, "version-selected"), vec!["gewählt"]);

    let _ = fs::remove_dir_all(&dir);
}

#[test]
fn version_rows_marks_selected_version_as_selected() {
    let dir = temp_dir("selected-row");
    let mut ui = load_from_repo(&dir.join("install"), &dir.join("cache"));
    ui.selected_version = Some("1.0.9".to_owned());
    let rows = services::catalog::version_rows(
        &ui.catalog,
        ui.installed_version.as_deref(),
        ui.selected_version.as_deref(),
    );
    let selected: Vec<&str> = rows
        .iter()
        .filter(|row| row.selected)
        .map(|row| row.version.version.as_str())
        .collect();
    assert_eq!(selected, vec!["1.0.9"]);

    let elements = with_ui(ui, (1280.0, 800.0));
    assert_eq!(texts_for(&elements, "version-selected"), vec!["gewählt"]);
    assert_eq!(count_prefix(&elements, "version-row-"), 9);

    let _ = fs::remove_dir_all(&dir);
}

#[test]
fn hd_switch_action_without_target_or_confirmation_sets_error_and_never_loads() {
    let mut state = app::State::demo(app::Page::Versions, app::Stage::Success);
    state.hd_versions.selected_version = None;
    app::hd_switch_action(&mut state);
    assert!(state.hd_versions.error.is_some());
    assert_ne!(state.stage, app::Stage::Success);
    assert_eq!(state.hd_versions.report, None);
    assert!(!state.hd_versions.confirmed);

    let mut state = app::State::demo(app::Page::Versions, app::Stage::Success);
    state.hd_versions.installed_version = Some("1.0.11".to_owned());
    state.hd_versions.selected_version = Some("1.0.10".to_owned());
    state.hd_versions.confirmed = false;
    app::hd_switch_action(&mut state);
    assert!(state.hd_versions.confirmed, "first press asks for confirmation");
    assert_eq!(state.hd_versions.report, None);
    assert_eq!(state.hd_versions.error, None);
    assert_ne!(state.stage, app::Stage::Success);

    let elements = render(state, (1280.0, 800.0));
    let message = texts_for(&elements, "state-message").join(" ");
    assert!(message.contains("bestätigen"), "{message}");
    assert!(texts_for(&elements, "version-switch-report").is_empty());
    assert!(texts_for(&elements, "version-switch-error").is_empty());

    let mut state = app::State::demo(app::Page::Versions, app::Stage::Empty);
    state.hd_versions.selected_version = Some("1.0.11".to_owned());
    state.hd_versions.installed_version = Some("1.0.11".to_owned());
    app::hd_switch_action(&mut state);
    assert!(state.hd_versions.error.is_some());
    assert_eq!(state.hd_versions.report, None);
    assert_ne!(state.stage, app::Stage::Success);
}

#[test]
fn switch_report_and_error_are_visible_on_versions_screen() {
    let mut state = app::State::demo(app::Page::Versions, app::Stage::Success);
    state.hd_versions.report = Some(services::catalog::SwitchReport {
        previous_version: Some("1.0.10".to_owned()),
        version: "1.0.11".to_owned(),
        kind: services::catalog::DeltaKind::Update,
        downloaded_packages: vec!["p11.zip".to_owned()],
        cached_packages: Vec::new(),
        applied_packages: vec!["p11.zip".to_owned()],
        patches: vec!["p11.zip".to_owned()],
        components: vec!["engine".to_owned(), "hd-express".to_owned()],
        download_bytes: 100,
        total_bytes: 100,
    });
    let elements = render(state, (1280.0, 800.0));
    let report = texts_for(&elements, "version-switch-report");
    assert_eq!(report.len(), 1);
    assert!(report[0].contains("1.0.10 -> 1.0.11"), "{report:?}");
    assert!(texts_for(&elements, "version-switch-error").is_empty());

    let mut state = app::State::demo(app::Page::Versions, app::Stage::Error);
    state.hd_versions.report = None;
    state.hd_versions.error = Some("Hash passt nicht.".to_owned());
    let elements = render(state, (1280.0, 800.0));
    assert_eq!(texts_for(&elements, "version-switch-error"), vec!["Hash passt nicht."]);
    assert!(texts_for(&elements, "version-switch-report").is_empty());
}
