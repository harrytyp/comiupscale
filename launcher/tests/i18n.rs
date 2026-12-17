use std::collections::BTreeSet;

use comi_hd_launcher::i18n::{catalog, t, I18n, Language, KEYS};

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
