use std::collections::BTreeSet;

use comi_hd_launcher::i18n::{catalog, t, I18n, Language, KEYS};
use comi_hd_launcher::services::state::{self, StateDoc};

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

#[test]
fn locale_detection_prefers_german_prefix() {
    for locale in ["de", "de_DE", "de_DE.UTF-8", "DE-at"] {
        assert_eq!(
            Language::from_locale(locale),
            Language::De,
            "locale {locale:?}"
        );
    }
}

#[test]
fn locale_detection_defaults_to_english() {
    for locale in ["", "C", "en_US.UTF-8", "fr_FR"] {
        assert_eq!(
            Language::from_locale(locale),
            Language::En,
            "locale {locale:?}"
        );
    }
}

#[test]
fn english_is_default() {
    assert_eq!(Language::from_locale("en_US"), Language::En);
    assert_eq!(Language::from_locale(""), Language::En);
    assert_eq!(I18n::new(Language::En).language(), Language::En);
}

#[test]
fn from_env_returns_supported_language_without_panicking() {
    let language = Language::from_env();
    assert!(matches!(language, Language::En | Language::De));
}

#[test]
fn catalogs_have_same_keys_and_complete_german() {
    let en = catalog(Language::En);
    let de = catalog(Language::De);

    assert!(en.len() >= 30, "english catalog keys: {}", en.len());
    assert_eq!(en.len(), de.len(), "EN and DE catalog sizes differ");
    assert_eq!(KEYS.len(), en.len(), "KEYS list and EN catalog differ");

    let key_set: BTreeSet<&str> = KEYS.iter().copied().collect();
    assert_eq!(
        key_set.len(),
        KEYS.len(),
        "KEYS contains duplicate key names"
    );

    let en_keys: BTreeSet<&str> = en.iter().map(|(key, _)| *key).collect();
    let de_keys: BTreeSet<&str> = de.iter().map(|(key, _)| *key).collect();

    assert_eq!(en_keys.len(), en.len(), "EN catalog contains duplicate keys");
    assert_eq!(de_keys.len(), de.len(), "DE catalog contains duplicate keys");
    assert_eq!(key_set, en_keys, "KEYS differs from EN catalog keys");
    assert_eq!(en_keys, de_keys, "EN and DE catalog key sets differ");

    for key in KEYS {
        let de_value = de
            .iter()
            .find(|(candidate, _)| candidate == key)
            .map(|(_, value)| *value)
            .unwrap_or_else(|| panic!("DE catalog is missing key {key:?}"));
        assert!(!de_value.is_empty(), "DE value for {key:?} is empty");
        assert!(
            !t(Language::De, key).is_empty(),
            "DE lookup for {key:?} is empty"
        );
    }
}

#[test]
fn unknown_key_falls_back_to_key_itself() {
    assert_eq!(t(Language::En, "does.not.exist"), "does.not.exist");
    assert_eq!(t(Language::De, "does.not.exist"), "does.not.exist");
    let i18n = I18n::new(Language::De);
    assert_eq!(i18n.t("does.not.exist"), "does.not.exist");
}

#[test]
fn set_language_switches_at_least_one_key() {
    let mut i18n = I18n::new(Language::En);
    let before = i18n.t("page.home");
    assert_eq!(i18n.t("page.home"), t(Language::En, "page.home"));

    i18n.set_language(Language::De);
    assert_eq!(i18n.language(), Language::De);
    let after = i18n.t("page.home");
    assert_ne!(before, after);
    assert_eq!(after, t(Language::De, "page.home"));

    i18n.set_language(Language::En);
    assert_eq!(i18n.t("page.home"), before);
}


fn temp_dir(tag: &str) -> std::path::PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-i18n-test-{tag}-{}",
        std::process::id()
    ));
    let _ = std::fs::remove_dir_all(&dir);
    std::fs::create_dir_all(&dir).expect("temp dir");
    dir
}

const MINIMAL_STATE: &str = r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.75", "hd_version": "1.0.11"}"#;

#[test]
fn state_doc_language_en_parses_and_writes_en_back() {
    let input = r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.75", "hd_version": "1.0.11", "language": "en"}"#;
    let doc = state::parse_state(input).expect("parse state with language");
    assert_eq!(doc.language.as_deref(), Some("en"));
    assert_eq!(
        app::language_from_doc(Some(&doc)),
        Language::En,
        "en state selects English"
    );

    let dir = temp_dir("language-en");
    let path = dir.join("comi-hd-state.json");
    state::write_state_atomic(&path, &doc).expect("write state");
    let text = std::fs::read_to_string(&path).expect("read written state");
    assert!(
        text.contains("\"language\": \"en\"") || text.contains("\"language\":\"en\""),
        "written state should contain language en: {text}"
    );
    let roundtrip: StateDoc = state::read_state(&path)
        .expect("read state")
        .expect("state present");
    assert_eq!(roundtrip, doc);
    assert_eq!(roundtrip.language.as_deref(), Some("en"));
    let _ = std::fs::remove_dir_all(&dir);
}

#[test]
fn missing_or_empty_state_language_defaults_to_de() {
    let doc = state::parse_state(MINIMAL_STATE).expect("parse state without language");
    assert_eq!(doc.language, None);
    assert_eq!(app::language_from_doc(Some(&doc)), Language::De);
    assert_eq!(app::language_from_doc(None), Language::De);
    assert_eq!(app::State::demo(app::Page::Home, app::Stage::Empty).language, Language::De);
    assert_eq!(app::settings_ui_from_doc(Some(&doc)).language, "de");

    let empty = r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.75", "hd_version": "1.0.11", "language": ""}"#;
    let parsed = state::parse_state(empty).expect("empty language counts as unset");
    assert_eq!(parsed.language, None);
    assert_eq!(app::language_from_doc(Some(&parsed)), Language::De);

    let en = state::parse_state(
        r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.75", "hd_version": "1.0.11", "language": "en"}"#,
    )
    .expect("parse en");
    assert_eq!(app::settings_ui_from_doc(Some(&en)).language, "en");
}

#[test]
fn unsupported_state_language_is_rejected() {
    let invalid = r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.75", "hd_version": "1.0.11", "language": "fr"}"#;
    let err = state::parse_state(invalid).unwrap_err();
    assert!(err.contains("language"), "{err}");
    let wrong_type = r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.75", "hd_version": "1.0.11", "language": 1}"#;
    let err = state::parse_state(wrong_type).unwrap_err();
    assert!(err.contains("language"), "{err}");
}

#[test]
fn page_titles_and_nav_keys_translate_for_en_and_de() {
    for page in app::Page::ALL {
        for language in [Language::En, Language::De] {
            assert_eq!(page.title(language), t(language, page.title_key()));
            let nav = page.nav_translation_key();
            assert_ne!(t(language, nav), nav, "nav key {nav:?} has no translation");
            assert_ne!(page.title(language), page.title_key());
        }
    }
    assert_eq!(app::Page::Home.title(Language::En), "Overview");
    assert_eq!(app::Page::Home.title(Language::De), "Übersicht");
    assert_eq!(
        t(Language::En, app::Page::Settings.nav_translation_key()),
        "Settings"
    );
    assert_eq!(
        t(Language::De, app::Page::Settings.nav_translation_key()),
        "Einstellungen"
    );
}
