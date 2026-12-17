use comi_hd_launcher::services::state::{self, StateDoc};
use std::collections::BTreeMap;
use std::path::PathBuf;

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

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-home-status-{tag}-{}",
        std::process::id()
    ));
    let _ = std::fs::remove_dir_all(&dir);
    std::fs::create_dir_all(&dir).expect("temp dir");
    dir
}

fn full_doc() -> StateDoc {
    StateDoc {
        schema: state::SCHEMA,
        launcher_version: "0.1.0".to_owned(),
        engine_version: "v0.0.75".to_owned(),
        engine_file_hashes: BTreeMap::new(),
        hd_version: "1.0.11".to_owned(),
        hd_path: Some("/games/COMI/hd".to_owned()),
        components: vec!["engine".to_owned()],
        patches: vec!["1.0.11".to_owned()],
        official_build: true,
        engine_channel: Some("beta".to_owned()),
        language: None,
        install_dir: Some("/opt/comi".to_owned()),
        game_dir: Some("/games/COMI".to_owned()),
        hd_base_version: Some("1.0.0".to_owned()),
        package_cache: Some("/opt/comi/cache".to_owned()),
        last_check: Some("2026-12-17T14:34:00Z".to_owned()),
    }
}

fn home_elements(ui: app::HomeUi) -> Vec<rune::ElementInfo> {
    let mut state = app::State::demo(app::Page::Home, app::Stage::Empty);
    state.home = ui;
    let text = rune::text::TextSystem::for_window(theme::FONT_BYTES, theme::FONT_FAMILIES);
    let mut rt: rune::Runtime<app::State> = rune::Runtime::with_text(
        state,
        app::view,
        (1280.0, 800.0),
        rune::Env::new(true, 1.0),
        text,
    );
    rt.frame(0.0);
    rt.elements().to_vec()
}

fn text_for(elements: &[rune::ElementInfo], key: &str) -> String {
    let element = elements
        .iter()
        .find(|el| el.key.as_deref() == Some(key))
        .unwrap_or_else(|| panic!("home status key {key} missing"));
    element.text.clone().unwrap_or_default()
}

fn assert_status_keys(elements: &[rune::ElementInfo], expected: [&str; 3]) {
    let keys = ["home-status-hd", "home-status-engine", "home-status-launcher"];
    for (key, value) in keys.iter().zip(expected) {
        let text = text_for(elements, key);
        assert!(
            text.contains(value),
            "{key} must contain {value:?}, got {text:?}"
        );
        let line_value = text.rsplit_once(':').map(|(_, v)| v.trim()).unwrap_or("");
        assert!(!line_value.is_empty(), "{key} must not be empty: {text:?}");
    }
    assert!(
        elements
            .iter()
            .any(|el| el.key.as_deref() == Some("home-status-title")),
        "home-status-title missing"
    );
}

#[test]
fn full_state_doc_shows_all_three_versions() {
    let dir = temp_dir("full");
    let path = dir.join("comi-hd-state.json");
    let doc = full_doc();
    state::write_state_atomic(&path, &doc).expect("write fixture state");

    let ui = app::home_ui_from_path(&path);
    assert_eq!(ui.hd_version, "1.0.11");
    assert_eq!(ui.engine_version, "v0.0.75");
    assert_eq!(ui.launcher_version, "0.1.0");

    let elements = home_elements(ui);
    assert_status_keys(&elements, ["1.0.11", "v0.0.75", "0.1.0"]);
    let _ = std::fs::remove_dir_all(&dir);
}

#[test]
fn empty_version_fields_fall_back_to_unknown() {
    let mut doc = full_doc();
    doc.hd_version = String::new();
    doc.engine_version = "   ".to_owned();
    doc.launcher_version = String::new();

    let ui = app::home_ui_from_doc(Some(&doc));
    assert_eq!(ui.hd_version, "unbekannt");
    assert_eq!(ui.engine_version, "unbekannt");
    assert_eq!(ui.launcher_version, "unbekannt");

    let elements = home_elements(ui);
    assert_status_keys(&elements, ["unbekannt", "unbekannt", "unbekannt"]);
}

#[test]
fn missing_file_or_invalid_json_falls_back_to_not_installed() {
    let dir = temp_dir("missing");
    let missing = dir.join("comi-hd-state.json");
    let ui = app::home_ui_from_path(&missing);
    assert_eq!(ui.hd_version, "nicht installiert");
    assert_eq!(ui.engine_version, "nicht installiert");
    assert_eq!(ui.launcher_version, "nicht installiert");
    let elements = home_elements(ui);
    assert_status_keys(&elements, ["nicht installiert"; 3]);

    let invalid = dir.join("broken.json");
    std::fs::write(&invalid, "{not valid json").expect("write invalid fixture");
    let ui = app::home_ui_from_path(&invalid);
    assert_eq!(ui.hd_version, "nicht installiert");
    assert_eq!(ui.engine_version, "nicht installiert");
    assert_eq!(ui.launcher_version, "nicht installiert");
    let elements = home_elements(ui);
    assert_status_keys(&elements, ["nicht installiert"; 3]);
    let _ = std::fs::remove_dir_all(&dir);
}
