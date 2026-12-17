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

const SETTINGS_KEYS: [&str; 8] = [
    "settings-channel",
    "settings-install-dir",
    "settings-game-dir",
    "settings-hd-path",
    "settings-hd-base",
    "settings-package-cache",
    "settings-last-check",
    "settings-official-build",
];

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-settings-state-{tag}-{}",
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

fn settings_elements(ui: app::SettingsUi) -> Vec<rune::ElementInfo> {
    let mut state = app::State::demo(app::Page::Settings, app::Stage::Empty);
    state.settings = ui;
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
        .unwrap_or_else(|| panic!("settings key {key} missing"));
    element.text.clone().unwrap_or_default()
}

fn assert_settings_keys(elements: &[rune::ElementInfo], expected: [&str; 8]) {
    for (key, value) in SETTINGS_KEYS.iter().zip(expected) {
        let text = text_for(elements, key);
        assert!(
            text.contains(value),
            "{key} must contain {value:?}, got {text:?}"
        );
        let line_value = text.rsplit_once(':').map(|(_, v)| v.trim()).unwrap_or("");
        assert!(!line_value.is_empty(), "{key} must not be empty: {text:?}");
    }
    for key in ["state-card", "state-message"] {
        assert!(
            elements.iter().any(|el| el.key.as_deref() == Some(key)),
            "{key} missing"
        );
    }
}

#[test]
fn full_state_doc_shows_all_eight_settings_values() {
    let dir = temp_dir("full");
    let path = dir.join("comi-hd-state.json");
    let doc = full_doc();
    state::write_state_atomic(&path, &doc).expect("write fixture state");

    let ui = app::settings_ui_from_path(&path);
    assert_eq!(ui.channel, "beta");
    assert_eq!(ui.install_dir, "/opt/comi");
    assert_eq!(ui.game_dir, "/games/COMI");
    assert_eq!(ui.hd_path, "/games/COMI/hd");
    assert_eq!(ui.hd_base, "1.0.0");
    assert_eq!(ui.package_cache, "/opt/comi/cache");
    assert_eq!(ui.last_check, "2026-12-17T14:34:00Z");
    assert_eq!(ui.official_build, "ja");

    let elements = settings_elements(ui);
    assert_settings_keys(
        &elements,
        [
            "beta",
            "/opt/comi",
            "/games/COMI",
            "/games/COMI/hd",
            "1.0.0",
            "/opt/comi/cache",
            "2026-12-17T14:34:00Z",
            "ja",
        ],
    );
    let _ = std::fs::remove_dir_all(&dir);
}

#[test]
fn empty_or_none_fields_fall_back_to_unknown() {
    let mut doc = full_doc();
    doc.engine_channel = None;
    doc.install_dir = None;
    doc.game_dir = Some("   ".to_owned());
    doc.hd_path = None;
    doc.hd_base_version = Some(String::new());
    doc.package_cache = None;
    doc.last_check = Some("\t ".to_owned());
    doc.official_build = false;

    let ui = app::settings_ui_from_doc(Some(&doc));
    assert_eq!(ui.channel, "unbekannt");
    assert_eq!(ui.install_dir, "unbekannt");
    assert_eq!(ui.game_dir, "unbekannt");
    assert_eq!(ui.hd_path, "unbekannt");
    assert_eq!(ui.hd_base, "unbekannt");
    assert_eq!(ui.package_cache, "unbekannt");
    assert_eq!(ui.last_check, "unbekannt");
    assert_eq!(ui.official_build, "nein");

    let elements = settings_elements(ui);
    assert_settings_keys(
        &elements,
        [
            "unbekannt",
            "unbekannt",
            "unbekannt",
            "unbekannt",
            "unbekannt",
            "unbekannt",
            "unbekannt",
            "nein",
        ],
    );
}

#[test]
fn missing_file_or_invalid_json_falls_back_to_not_installed() {
    let dir = temp_dir("missing");
    let missing = dir.join("comi-hd-state.json");
    let ui = app::settings_ui_from_path(&missing);
    assert_eq!(ui.channel, "nicht installiert");
    assert_eq!(ui.install_dir, "nicht installiert");
    assert_eq!(ui.game_dir, "nicht installiert");
    assert_eq!(ui.hd_path, "nicht installiert");
    assert_eq!(ui.hd_base, "nicht installiert");
    assert_eq!(ui.package_cache, "nicht installiert");
    assert_eq!(ui.last_check, "nicht installiert");
    assert_eq!(ui.official_build, "nicht installiert");
    let elements = settings_elements(ui);
    assert_settings_keys(&elements, ["nicht installiert"; 8]);

    let invalid = dir.join("broken.json");
    std::fs::write(&invalid, "{not valid json").expect("write invalid fixture");
    let ui = app::settings_ui_from_path(&invalid);
    assert_eq!(ui.channel, "nicht installiert");
    assert_eq!(ui.install_dir, "nicht installiert");
    assert_eq!(ui.game_dir, "nicht installiert");
    assert_eq!(ui.hd_path, "nicht installiert");
    assert_eq!(ui.hd_base, "nicht installiert");
    assert_eq!(ui.package_cache, "nicht installiert");
    assert_eq!(ui.last_check, "nicht installiert");
    assert_eq!(ui.official_build, "nicht installiert");
    let elements = settings_elements(ui);
    assert_settings_keys(&elements, ["nicht installiert"; 8]);
    let _ = std::fs::remove_dir_all(&dir);
}
