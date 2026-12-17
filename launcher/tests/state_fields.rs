use comi_hd_launcher::services::state::{self, StateDoc};
use std::collections::BTreeMap;

fn temp_dir(tag: &str) -> std::path::PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-state-fields-test-{tag}-{}",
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

#[test]
fn old_state_without_new_fields_parses_as_none() {
    let old_without_fields = r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.75", "hd_version": "1.0.11"}"#;
    let parsed = state::parse_state(old_without_fields).unwrap();
    assert_eq!(parsed.engine_channel, None);
    assert_eq!(parsed.install_dir, None);
    assert_eq!(parsed.game_dir, None);
    assert_eq!(parsed.hd_base_version, None);
    assert_eq!(parsed.package_cache, None);
    assert_eq!(parsed.last_check, None);

    let explicit_nulls = r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.75", "hd_version": "1.0.11", "engine_channel": null, "install_dir": null, "game_dir": null, "hd_base_version": null, "package_cache": null, "last_check": null}"#;
    let parsed = state::parse_state(explicit_nulls).unwrap();
    assert_eq!(parsed.engine_channel, None);
    assert_eq!(parsed.install_dir, None);
    assert_eq!(parsed.game_dir, None);
    assert_eq!(parsed.hd_base_version, None);
    assert_eq!(parsed.package_cache, None);
    assert_eq!(parsed.last_check, None);
}

#[test]
fn full_state_roundtrips_all_new_fields() {
    let dir = temp_dir("roundtrip");
    let path = dir.join("comi-hd-state.json");
    let doc = full_doc();
    state::write_state_atomic(&path, &doc).unwrap();
    let text = std::fs::read_to_string(&path).unwrap();
    for key in [
        "engine_channel",
        "install_dir",
        "game_dir",
        "hd_base_version",
        "package_cache",
        "last_check",
    ] {
        assert!(text.contains(&format!("\"{key}\"")), "missing {key} in {text}");
    }
    assert_eq!(state::read_state(&path).unwrap(), Some(doc));
    assert!(!path.with_file_name("comi-hd-state.json.tmp").exists());
    let _ = std::fs::remove_dir_all(&dir);
}

#[test]
fn wrong_types_and_invalid_engine_channel_are_rejected() {
    let wrong_type = r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.75", "hd_version": "1.0.11", "install_dir": 42}"#;
    let err = state::parse_state(wrong_type).unwrap_err();
    assert!(err.contains("install_dir"), "{err}");

    let wrong_type_array = r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.75", "hd_version": "1.0.11", "game_dir": []}"#;
    let err = state::parse_state(wrong_type_array).unwrap_err();
    assert!(err.contains("game_dir"), "{err}");

    let wrong_type_bool = r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.75", "hd_version": "1.0.11", "last_check": true}"#;
    let err = state::parse_state(wrong_type_bool).unwrap_err();
    assert!(err.contains("last_check"), "{err}");

    let invalid_channel = r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.75", "hd_version": "1.0.11", "engine_channel": "nightly"}"#;
    let err = state::parse_state(invalid_channel).unwrap_err();
    assert!(err.contains("engine_channel"), "{err}");

    let wrong_channel_type = r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.75", "hd_version": "1.0.11", "engine_channel": 1}"#;
    let err = state::parse_state(wrong_channel_type).unwrap_err();
    assert!(err.contains("engine_channel"), "{err}");
}

#[test]
fn empty_paths_normalize_to_none_and_channel_aliases_map_to_canonical() {
    let input = r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.75", "hd_version": "1.0.11", "engine_channel": "default", "install_dir": "", "game_dir": "  ", "package_cache": ""}"#;
    let parsed = state::parse_state(input).unwrap();
    assert_eq!(parsed.engine_channel.as_deref(), Some("stable"));
    assert_eq!(parsed.install_dir, None);
    assert_eq!(parsed.game_dir, None);
    assert_eq!(parsed.package_cache, None);

    let beta = r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.75", "hd_version": "1.0.11", "engine_channel": "beta"}"#;
    assert_eq!(
        state::parse_state(beta).unwrap().engine_channel.as_deref(),
        Some("beta")
    );
}
