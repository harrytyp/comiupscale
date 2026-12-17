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

const PACKS_KEYS: [&str; 6] = [
    "packs-hd-version",
    "packs-hd-base",
    "packs-patches",
    "packs-components",
    "packs-hd-path",
    "packs-package-cache",
];

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-packs-state-{tag}-{}",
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
        components: vec!["Hintergründe".to_owned(), "Objekte".to_owned()],
        patches: vec![
            "1.0.7".to_owned(),
            "1.0.9".to_owned(),
            "1.0.10".to_owned(),
            "1.0.11".to_owned(),
        ],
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

fn packs_elements(ui: app::PacksUi) -> Vec<rune::ElementInfo> {
    let mut state = app::State::demo(app::Page::Packs, app::Stage::Empty);
    state.packs = ui;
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
        .unwrap_or_else(|| panic!("packs key {key} missing"));
    element.text.clone().unwrap_or_default()
}

fn assert_packs_keys(elements: &[rune::ElementInfo], expected: [&str; 6]) {
    for (key, value) in PACKS_KEYS.iter().zip(expected) {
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
fn full_state_doc_shows_all_six_packs_values() {
    let dir = temp_dir("full");
    let path = dir.join("comi-hd-state.json");
    let doc = full_doc();
    state::write_state_atomic(&path, &doc).expect("write fixture state");

    let ui = app::packs_ui_from_path(&path);
    assert_eq!(ui.hd_version, "1.0.11");
    assert_eq!(ui.hd_base, "1.0.0");
    assert_eq!(ui.patches, "4 (1.0.7, 1.0.9, 1.0.10, 1.0.11)");
    assert_eq!(ui.components, "2 (Hintergründe, Objekte)");
    assert_eq!(ui.hd_path, "/games/COMI/hd");
    assert_eq!(ui.package_cache, "/opt/comi/cache");

    let elements = packs_elements(ui);
    assert_packs_keys(
        &elements,
        [
            "1.0.11",
            "1.0.0",
            "4 (1.0.7, 1.0.9, 1.0.10, 1.0.11)",
            "2 (Hintergründe, Objekte)",
            "/games/COMI/hd",
            "/opt/comi/cache",
        ],
    );
    let _ = std::fs::remove_dir_all(&dir);
}

#[test]
fn empty_or_none_fields_fall_back_to_unknown() {
    let mut doc = full_doc();
    doc.hd_version = "   ".to_owned();
    doc.hd_base_version = Some(String::new());
    doc.patches = Vec::new();
    doc.components = vec![String::new(), "  ".to_owned()];
    doc.hd_path = None;
    doc.package_cache = Some("\t ".to_owned());

    let ui = app::packs_ui_from_doc(Some(&doc));
    assert_eq!(ui.hd_version, "unbekannt");
    assert_eq!(ui.hd_base, "unbekannt");
    assert_eq!(ui.patches, "unbekannt");
    assert_eq!(ui.components, "unbekannt");
    assert_eq!(ui.hd_path, "unbekannt");
    assert_eq!(ui.package_cache, "unbekannt");

    let elements = packs_elements(ui);
    assert_packs_keys(&elements, ["unbekannt"; 6]);
}

#[test]
fn missing_file_or_invalid_json_falls_back_to_not_installed() {
    let dir = temp_dir("missing");
    let missing = dir.join("comi-hd-state.json");
    let ui = app::packs_ui_from_path(&missing);
    assert_eq!(ui.hd_version, "nicht installiert");
    assert_eq!(ui.hd_base, "nicht installiert");
    assert_eq!(ui.patches, "nicht installiert");
    assert_eq!(ui.components, "nicht installiert");
    assert_eq!(ui.hd_path, "nicht installiert");
    assert_eq!(ui.package_cache, "nicht installiert");
    let elements = packs_elements(ui);
    assert_packs_keys(&elements, ["nicht installiert"; 6]);

    let invalid = dir.join("broken.json");
    std::fs::write(&invalid, "{not valid json").expect("write invalid fixture");
    let ui = app::packs_ui_from_path(&invalid);
    assert_eq!(ui.hd_version, "nicht installiert");
    assert_eq!(ui.hd_base, "nicht installiert");
    assert_eq!(ui.patches, "nicht installiert");
    assert_eq!(ui.components, "nicht installiert");
    assert_eq!(ui.hd_path, "nicht installiert");
    assert_eq!(ui.package_cache, "nicht installiert");
    let elements = packs_elements(ui);
    assert_packs_keys(&elements, ["nicht installiert"; 6]);
    let _ = std::fs::remove_dir_all(&dir);
}
