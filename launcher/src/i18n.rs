//! Central string catalog for the launcher.
//!
//! English is the default language. German is selected automatically when the
//! process locale starts with `de`, and can be switched at runtime with
//! [`I18n::set_language`]. The module is independent of the UI so it can be
//! tested without a window or renderer.

/// Supported launcher languages.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum Language {
    En,
    De,
}

impl Language {
    /// Derive the language from a POSIX locale string.
    ///
    /// Any locale whose first two ASCII bytes are `de` (case-insensitive)
    /// selects German. Everything else, including the empty string and `C`,
    /// falls back to English.
    pub fn from_locale(locale: &str) -> Language {
        let trimmed = locale.trim();
        let bytes = trimmed.as_bytes();
        if bytes.len() >= 2
            && bytes[0].eq_ignore_ascii_case(&b'd')
            && bytes[1].eq_ignore_ascii_case(&b'e')
        {
            Language::De
        } else {
            Language::En
        }
    }

    /// Detect the language from the environment in POSIX precedence order:
    /// `LC_ALL`, then `LC_MESSAGES`, then `LANG`. The first non-empty value
    /// wins. Missing or empty variables yield English.
    pub fn from_env() -> Language {
        for key in ["LC_ALL", "LC_MESSAGES", "LANG"] {
            if let Some(value) = env_value(key) {
                return Language::from_locale(&value);
            }
        }
        Language::En
    }
}

fn env_value(key: &str) -> Option<String> {
    std::env::var_os(key)
        .map(|value| value.to_string_lossy().into_owned())
        .filter(|value| !value.is_empty())
}

/// Every key that exists in the launcher catalog.
pub const KEYS: &[&str] = &[
    "app.title",
    "page.home",
    "page.setup",
    "page.packs",
    "page.upscaler",
    "page.extras",
    "page.settings",
    "page.update",
    "page.logs",
    "page.versions",
    "page.engine",
    "page.build",
    "nav.home",
    "nav.setup",
    "nav.packs",
    "nav.upscaler",
    "nav.extras",
    "nav.settings",
    "nav.update",
    "nav.logs",
    "nav.versions",
    "nav.engine",
    "nav.build",
    "action.play",
    "action.report_save",
    "action.issue_open",
    "action.start",
    "action.cancel",
    "action.retry",
    "action.refresh",
    "action.download",
    "action.import_music",
    "action.install",
    "action.update",
    "action.open_folder",
    "status.missing",
    "status.present",
    "status.skipped",
    "status.unknown",
    "status.not_installed",
    "status.ready",
    "status.running",
    "status.failed",
    "status.done",
    "status.aborted",
    "status.disabled",
    "status.empty",
    "status.success",
    "status.error",
    "log.launcher",
    "log.pipeline",
    "log.hd_state",
    "log.engine",
    "common.yes",
    "common.no",
];

const EN: &[(&str, &str)] = &[
    ("app.title", "COMI HD Launcher"),
    ("page.home", "Overview"),
    ("page.setup", "Setup"),
    ("page.packs", "HD Packs"),
    ("page.upscaler", "Upscaler"),
    ("page.extras", "Extras"),
    ("page.settings", "Settings"),
    ("page.update", "Update"),
    ("page.logs", "Logs"),
    ("page.versions", "Versions"),
    ("page.engine", "Engine"),
    ("page.build", "Build"),
    ("nav.home", "Overview"),
    ("nav.setup", "Setup"),
    ("nav.packs", "HD Packs"),
    ("nav.upscaler", "Upscaler"),
    ("nav.extras", "Extras"),
    ("nav.settings", "Settings"),
    ("nav.update", "Update"),
    ("nav.logs", "Logs"),
    ("nav.versions", "Versions"),
    ("nav.engine", "Engine"),
    ("nav.build", "Build"),
    ("action.play", "Play"),
    ("action.report_save", "Save report"),
    ("action.issue_open", "Open issue"),
    ("action.start", "Start"),
    ("action.cancel", "Cancel"),
    ("action.retry", "Retry"),
    ("action.refresh", "Refresh"),
    ("action.download", "Download"),
    ("action.import_music", "Import music"),
    ("action.install", "Install"),
    ("action.update", "Update"),
    ("action.open_folder", "Open folder"),
    ("status.missing", "missing"),
    ("status.present", "present"),
    ("status.skipped", "skipped"),
    ("status.unknown", "unknown"),
    ("status.not_installed", "not installed"),
    ("status.ready", "ready"),
    ("status.running", "running"),
    ("status.failed", "failed"),
    ("status.done", "done"),
    ("status.aborted", "aborted"),
    ("status.disabled", "disabled"),
    ("status.empty", "empty"),
    ("status.success", "success"),
    ("status.error", "error"),
    ("log.launcher", "Launcher log"),
    ("log.pipeline", "Pipeline log"),
    ("log.hd_state", "hd_state.log"),
    ("log.engine", "Engine log"),
    ("common.yes", "yes"),
    ("common.no", "no"),
];

const DE: &[(&str, &str)] = &[
    ("app.title", "COMI HD Launcher"),
    ("page.home", "Übersicht"),
    ("page.setup", "Einrichtung"),
    ("page.packs", "HD-Pakete"),
    ("page.upscaler", "Upscaler"),
    ("page.extras", "Extras"),
    ("page.settings", "Einstellungen"),
    ("page.update", "Update"),
    ("page.logs", "Logs"),
    ("page.versions", "Versionen"),
    ("page.engine", "Engine"),
    ("page.build", "Quellcode-Build"),
    ("nav.home", "Übersicht"),
    ("nav.setup", "Einrichtung"),
    ("nav.packs", "HD-Pakete"),
    ("nav.upscaler", "Upscaler"),
    ("nav.extras", "Extras"),
    ("nav.settings", "Einstellungen"),
    ("nav.update", "Update"),
    ("nav.logs", "Logs"),
    ("nav.versions", "Versionen"),
    ("nav.engine", "Engine"),
    ("nav.build", "Quellcode-Build"),
    ("action.play", "Spielen"),
    ("action.report_save", "Report speichern"),
    ("action.issue_open", "Issue öffnen"),
    ("action.start", "Starten"),
    ("action.cancel", "Abbrechen"),
    ("action.retry", "Erneut versuchen"),
    ("action.refresh", "Aktualisieren"),
    ("action.download", "Herunterladen"),
    ("action.import_music", "Musik importieren"),
    ("action.install", "Installieren"),
    ("action.update", "Aktualisieren"),
    ("action.open_folder", "Ordner öffnen"),
    ("status.missing", "fehlend"),
    ("status.present", "vorhanden"),
    ("status.skipped", "uebersprungen"),
    ("status.unknown", "unbekannt"),
    ("status.not_installed", "nicht installiert"),
    ("status.ready", "bereit"),
    ("status.running", "läuft"),
    ("status.failed", "fehlgeschlagen"),
    ("status.done", "fertig"),
    ("status.aborted", "abgebrochen"),
    ("status.disabled", "gesperrt"),
    ("status.empty", "leer"),
    ("status.success", "erfolgreich"),
    ("status.error", "Fehler"),
    ("log.launcher", "Launcher-Log"),
    ("log.pipeline", "Pipeline-Log"),
    ("log.hd_state", "hd_state.log"),
    ("log.engine", "Engine-Log"),
    ("common.yes", "ja"),
    ("common.no", "nein"),
];

/// Return the complete catalog for a language.
pub fn catalog(language: Language) -> &'static [(&'static str, &'static str)] {
    match language {
        Language::En => EN,
        Language::De => DE,
    }
}

fn lookup(catalog: &'static [(&'static str, &'static str)], key: &str) -> Option<&'static str> {
    catalog
        .iter()
        .find(|(candidate, _)| *candidate == key)
        .map(|(_, value)| *value)
}

/// Look up `key` for `lang`.
///
/// A German lookup prefers the German entry, then the English entry, and
/// finally returns `key` itself when the key is unknown.
pub fn t<'a>(lang: Language, key: &'a str) -> &'a str {
    match lang {
        Language::En => lookup(EN, key).unwrap_or(key),
        Language::De => lookup(DE, key).or_else(|| lookup(EN, key)).unwrap_or(key),
    }
}

/// Runtime language state for manual switching without touching the UI.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct I18n {
    language: Language,
}

impl I18n {
    pub fn new(language: Language) -> Self {
        Self { language }
    }

    pub fn language(&self) -> Language {
        self.language
    }

    pub fn set_language(&mut self, language: Language) {
        self.language = language;
    }

    pub fn t<'a>(&self, key: &'a str) -> &'a str {
        t(self.language, key)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn from_locale_de_exact() {
        assert_eq!(Language::from_locale("de"), Language::De);
    }

    #[test]
    fn from_locale_de_variants() {
        assert_eq!(Language::from_locale("de_DE.UTF-8"), Language::De);
        assert_eq!(Language::from_locale("DE_de"), Language::De);
    }

    #[test]
    fn from_locale_de_trims_whitespace() {
        assert_eq!(Language::from_locale(" de_DE "), Language::De);
    }

    #[test]
    fn from_locale_en_variants() {
        assert_eq!(Language::from_locale("en_US.UTF-8"), Language::En);
    }

    #[test]
    fn from_locale_empty_and_c_fall_back_to_en() {
        assert_eq!(Language::from_locale("C"), Language::En);
        assert_eq!(Language::from_locale(""), Language::En);
    }

    #[test]
    fn from_locale_french_falls_back_to_en() {
        assert_eq!(Language::from_locale("fr_FR"), Language::En);
    }

    #[test]
    fn from_env_is_en_or_de() {
        let language = Language::from_env();
        assert!(matches!(language, Language::En | Language::De));
    }

    #[test]
    fn catalog_has_55_entries_for_both_languages() {
        assert_eq!(KEYS.len(), 55);
        assert_eq!(catalog(Language::En).len(), 55);
        assert_eq!(catalog(Language::De).len(), 55);
    }

    #[test]
    fn catalog_contains_every_key_exactly_once() {
        for language in [Language::En, Language::De] {
            let entries = catalog(language);
            for key in KEYS {
                let count = entries.iter().filter(|(candidate, _)| candidate == key).count();
                assert_eq!(count, 1, "{language:?} key {key} count {count}");
            }
        }
    }

    #[test]
    fn lookup_finds_value() {
        const SAMPLE: &[(&str, &str)] = &[("a", "alpha"), ("b", "beta")];
        assert_eq!(lookup(SAMPLE, "a"), Some("alpha"));
        assert_eq!(lookup(SAMPLE, "b"), Some("beta"));
    }

    #[test]
    fn lookup_misses_unknown_key() {
        const SAMPLE: &[(&str, &str)] = &[("a", "alpha")];
        assert_eq!(lookup(SAMPLE, "missing"), None);
    }

    #[test]
    fn lookup_returns_first_match_for_duplicate_key() {
        const SAMPLE: &[(&str, &str)] = &[("dup", "first"), ("dup", "second")];
        assert_eq!(lookup(SAMPLE, "dup"), Some("first"));
    }

    #[test]
    fn t_english_known_key() {
        assert_eq!(t(Language::En, "common.yes"), "yes");
        assert_eq!(t(Language::En, "app.title"), "COMI HD Launcher");
    }

    #[test]
    fn t_unknown_key_returns_key_itself() {
        assert_eq!(t(Language::En, "no.such.key"), "no.such.key");
        assert_eq!(t(Language::De, "no.such.key"), "no.such.key");
    }

    #[test]
    fn t_german_returns_german_text() {
        assert_eq!(t(Language::De, "common.yes"), "ja");
        assert_eq!(t(Language::De, "status.done"), "fertig");
        assert_eq!(t(Language::De, "action.cancel"), "Abbrechen");
    }

    #[test]
    fn i18n_new_exposes_language() {
        let i18n = I18n::new(Language::De);
        assert_eq!(i18n.language(), Language::De);
    }

    #[test]
    fn i18n_set_language_switches_language() {
        let mut i18n = I18n::new(Language::En);
        i18n.set_language(Language::De);
        assert_eq!(i18n.language(), Language::De);
        i18n.set_language(Language::En);
        assert_eq!(i18n.language(), Language::En);
    }

    #[test]
    fn i18n_t_uses_current_language() {
        let mut i18n = I18n::new(Language::En);
        assert_eq!(i18n.t("common.yes"), "yes");
        i18n.set_language(Language::De);
        assert_eq!(i18n.t("common.yes"), "ja");
        assert_eq!(i18n.t("no.such.key"), "no.such.key");
    }
}
