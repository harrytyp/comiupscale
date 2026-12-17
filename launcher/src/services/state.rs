//! Zustandsfile `comi-hd-state.json`: versioniert, atomar geschrieben (tmp + rename).

use std::collections::BTreeMap;
use std::path::Path;

use super::json::{self, Json, obj};

pub const SCHEMA: u32 = 1;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct StateDoc {
    pub schema: u32,
    pub launcher_version: String,
    pub engine_version: String,
    pub engine_file_hashes: BTreeMap<String, String>,
    pub hd_version: String,
    pub hd_path: Option<String>,
    pub components: Vec<String>,
    pub patches: Vec<String>,
    pub official_build: bool,
    pub engine_channel: Option<String>,
    pub language: Option<String>,
    pub install_dir: Option<String>,
    pub game_dir: Option<String>,
    pub hd_base_version: Option<String>,
    pub package_cache: Option<String>,
    pub last_check: Option<String>,
}

impl StateDoc {
    pub fn fresh() -> Self {
        Self {
            schema: SCHEMA,
            launcher_version: String::new(),
            engine_version: String::new(),
            engine_file_hashes: BTreeMap::new(),
            hd_version: String::new(),
            hd_path: None,
            components: Vec::new(),
            patches: Vec::new(),
            official_build: true,
            engine_channel: None,
            language: None,
            install_dir: None,
            game_dir: None,
            hd_base_version: None,
            package_cache: None,
            last_check: None,
        }
    }
}

fn validate(doc: &StateDoc) -> Result<(), String> {
    if doc.schema != SCHEMA {
        return Err(format!(
            "state: unsupported schema {}, expected {SCHEMA}",
            doc.schema
        ));
    }
    if doc.hd_version.trim().is_empty() {
        return Err("state: hd_version is empty".to_owned());
    }
    if let Some(channel) = &doc.engine_channel {
        if !matches!(channel.as_str(), "stable" | "beta") {
            return Err(format!(
                "state: unsupported engine_channel {channel:?}; supported channels: stable, beta"
            ));
        }
    }
    if let Some(language) = &doc.language {
        if !matches!(language.as_str(), "en" | "de") {
            return Err(format!(
                "state: unsupported language {language:?}; supported languages: de, en"
            ));
        }
    }
    Ok(())
}

pub fn parse_state(text: &str) -> Result<StateDoc, String> {
    let root = json::parse(text).map_err(|e| format!("state: {e}"))?;
    let field = |key: &str| -> Result<String, String> {
        root.str_field(key)
            .map(|s| s.to_owned())
            .ok_or_else(|| format!("state: missing field `{key}`"))
    };
    let schema = root
        .num_field("schema")
        .ok_or_else(|| "state: missing field `schema`".to_owned())?;
    if schema.fract() != 0.0 || schema < 0.0 {
        return Err("state: schema must be an integer".to_owned());
    }
    let schema = schema as u32;
    if schema != SCHEMA {
        return Err(format!("state: unsupported schema {schema}, expected {SCHEMA}"));
    }
    let official_build = match root.get("official_build") {
        None | Some(Json::Null) => true,
        Some(Json::Bool(flag)) => *flag,
        Some(_) => return Err("state: field `official_build` must be a boolean".to_owned()),
    };
    let doc = StateDoc {
        schema,
        launcher_version: field("launcher_version")?,
        engine_version: field("engine_version")?,
        engine_file_hashes: str_map(&root, "engine_file_hashes")?,
        hd_version: field("hd_version")?,
        hd_path: root.str_field("hd_path").map(|s| s.to_owned()),
        components: str_list(&root, "components")?,
        patches: str_list(&root, "patches")?,
        official_build,
        engine_channel: parse_engine_channel(&root)?,
        language: parse_language(&root)?,
        install_dir: optional_path_field(&root, "install_dir")?,
        game_dir: optional_path_field(&root, "game_dir")?,
        hd_base_version: optional_str_field(&root, "hd_base_version")?,
        package_cache: optional_path_field(&root, "package_cache")?,
        last_check: optional_str_field(&root, "last_check")?,
    };
    validate(&doc)?;
    Ok(doc)
}

fn optional_str_field(root: &Json, key: &str) -> Result<Option<String>, String> {
    match root.get(key) {
        None | Some(Json::Null) => Ok(None),
        Some(Json::Str(text)) => Ok(Some(text.clone())),
        Some(_) => Err(format!(
            "state: field `{key}` must be a string or null"
        )),
    }
}

fn optional_path_field(root: &Json, key: &str) -> Result<Option<String>, String> {
    match optional_str_field(root, key)? {
        Some(text) if text.trim().is_empty() => Ok(None),
        other => Ok(other),
    }
}

fn parse_engine_channel(root: &Json) -> Result<Option<String>, String> {
    let Some(value) = optional_str_field(root, "engine_channel")? else {
        return Ok(None);
    };
    let channel = match value.trim().to_ascii_lowercase().as_str() {
        "stable" | "default" => "stable",
        "beta" | "prerelease" | "pre" => "beta",
        other => {
            return Err(format!(
                "state: unsupported engine_channel {other:?}; supported channels: stable, beta"
            ))
        }
    };
    Ok(Some(channel.to_owned()))
}

fn parse_language(root: &Json) -> Result<Option<String>, String> {
    let Some(value) = optional_str_field(root, "language")? else {
        return Ok(None);
    };
    let trimmed = value.trim();
    if trimmed.is_empty() {
        return Ok(None);
    }
    match trimmed.to_ascii_lowercase().as_str() {
        "en" => Ok(Some("en".to_owned())),
        "de" => Ok(Some("de".to_owned())),
        other => Err(format!(
            "state: unsupported language {other:?}; supported languages: de, en"
        )),
    }
}

fn str_map(root: &Json, key: &str) -> Result<BTreeMap<String, String>, String> {
    match root.get(key) {
        None | Some(Json::Null) => Ok(BTreeMap::new()),
        Some(value) => {
            let fields = value
                .fields()
                .map_err(|e| format!("state: {key}: {e}"))?;
            let mut out = BTreeMap::new();
            for (name, item) in fields {
                match item {
                    Json::Str(text) => {
                        out.insert(name.clone(), text.clone());
                    }
                    _ => return Err(format!("state: {key} must contain strings")),
                }
            }
            Ok(out)
        }
    }
}

fn str_list(root: &Json, key: &str) -> Result<Vec<String>, String> {
    match root.get(key) {
        None | Some(Json::Null) => Ok(Vec::new()),
        Some(value) => value
            .arr()
            .map_err(|e| format!("state: {key}: {e}"))?
            .iter()
            .map(|item| match item {
                Json::Str(s) => Ok(s.clone()),
                _ => Err(format!("state: {key} must contain strings")),
            })
            .collect(),
    }
}


pub const VIDEOS_FIELD: &str = "videos";

fn parse_videos_field(root: &Json) -> Result<BTreeMap<String, String>, String> {
    match root.get(VIDEOS_FIELD) {
        None | Some(Json::Null) => Ok(BTreeMap::new()),
        Some(Json::Obj(fields)) => {
            let mut out = BTreeMap::new();
            for (name, item) in fields {
                match item {
                    Json::Str(status) => {
                        out.insert(name.clone(), status.clone());
                    }
                    _ => return Err(format!("state: videos.{name} must be a string")),
                }
            }
            Ok(out)
        }
        Some(_) => Err("state: field `videos` must be an object or null".to_owned()),
    }
}

/// Reads the optional `videos` map (name -> status) from a state document.
/// A missing or null field counts as empty; existing state files without it stay readable.
pub fn parse_video_status(text: &str) -> Result<BTreeMap<String, String>, String> {
    let root = json::parse(text).map_err(|e| format!("state: {e}"))?;
    root.fields().map_err(|e| format!("state: {e}"))?;
    parse_videos_field(&root)
}

pub fn read_video_status(path: &Path) -> Result<BTreeMap<String, String>, String> {
    match std::fs::read_to_string(path) {
        Ok(text) => parse_video_status(&text),
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => Ok(BTreeMap::new()),
        Err(err) => Err(format!("state: cannot read {}: {err}", path.display())),
    }
}

/// Updates the optional `videos` field in an existing state file while
/// preserving all other fields and the schema. Missing video status is empty.
pub fn write_video_status(path: &Path, videos: &BTreeMap<String, String>) -> Result<(), String> {
    let root = match std::fs::read_to_string(path) {
        Ok(text) => json::parse(&text).map_err(|e| format!("state: {e}"))?,
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
            let mut doc = StateDoc::fresh();
            doc.launcher_version = env!("CARGO_PKG_VERSION").to_owned();
            doc.hd_version = "none".to_owned();
            to_json(&doc)
        }
        Err(err) => return Err(format!("state: cannot read {}: {err}", path.display())),
    };
    let mut fields = match root {
        Json::Obj(fields) => fields,
        _ => return Err("state: expected JSON object".to_owned()),
    };
    fields.retain(|(key, _)| key != VIDEOS_FIELD);
    fields.push((
        VIDEOS_FIELD.to_owned(),
        Json::Obj(
            videos
                .iter()
                .map(|(name, status)| (name.clone(), Json::Str(status.clone())))
                .collect(),
        ),
    ));
    write_json_atomic(path, &Json::Obj(fields))
}

pub const MUSIC_FIELD: &str = "music";

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct MusicState {
    pub status: String,
    pub covered: usize,
    pub missing: usize,
    pub total: usize,
    pub ost_dir: Option<String>,
}

fn parse_music_field(root: &Json) -> Result<Option<MusicState>, String> {
    match root.get(MUSIC_FIELD) {
        None | Some(Json::Null) => Ok(None),
        Some(value) => {
            value
                .fields()
                .map_err(|e| format!("state: music: {e}"))?;
            let status = match value.get("status") {
                Some(Json::Str(text)) => text.clone(),
                _ => return Err("state: music.status must be a string".to_owned()),
            };
            let count = |key: &str| -> Result<usize, String> {
                match value.get(key) {
                    Some(Json::Num(n))
                        if n.is_finite()
                            && *n >= 0.0
                            && n.fract() == 0.0
                            && *n <= usize::MAX as f64 =>
                    {
                        Ok(*n as usize)
                    }
                    _ => Err(format!(
                        "state: music.{key} must be a non-negative integer"
                    )),
                }
            };
            let ost_dir = match value.get("ost_dir") {
                None | Some(Json::Null) => None,
                Some(Json::Str(text)) => Some(text.clone()),
                Some(_) => {
                    return Err("state: music.ost_dir must be a string or null".to_owned())
                }
            };
            Ok(Some(MusicState {
                status,
                covered: count("covered")?,
                missing: count("missing")?,
                total: count("total")?,
                ost_dir,
            }))
        }
    }
}

/// Reads the optional `music` object from a state document.
/// A missing or null field counts as empty; existing state files stay readable.
pub fn parse_music_state(text: &str) -> Result<Option<MusicState>, String> {
    let root = json::parse(text).map_err(|e| format!("state: {e}"))?;
    root.fields().map_err(|e| format!("state: {e}"))?;
    parse_music_field(&root)
}

pub fn read_music_state(path: &Path) -> Result<Option<MusicState>, String> {
    match std::fs::read_to_string(path) {
        Ok(text) => parse_music_state(&text),
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => Ok(None),
        Err(err) => Err(format!("state: cannot read {}: {err}", path.display())),
    }
}

fn music_to_json(music: &MusicState) -> Json {
    obj(vec![
        ("status", Json::Str(music.status.clone())),
        ("covered", Json::Num(music.covered as f64)),
        ("missing", Json::Num(music.missing as f64)),
        ("total", Json::Num(music.total as f64)),
        (
            "ost_dir",
            match &music.ost_dir {
                Some(path) => Json::Str(path.clone()),
                None => Json::Null,
            },
        ),
    ])
}

/// Updates the optional `music` field in an existing state file while
/// preserving all other fields and the schema. Missing music state is empty.
pub fn write_music_state(path: &Path, music: &MusicState) -> Result<(), String> {
    let root = match std::fs::read_to_string(path) {
        Ok(text) => json::parse(&text).map_err(|e| format!("state: {e}"))?,
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
            let mut doc = StateDoc::fresh();
            doc.launcher_version = env!("CARGO_PKG_VERSION").to_owned();
            doc.hd_version = "none".to_owned();
            to_json(&doc)
        }
        Err(err) => return Err(format!("state: cannot read {}: {err}", path.display())),
    };
    let mut fields = match root {
        Json::Obj(fields) => fields,
        _ => return Err("state: expected JSON object".to_owned()),
    };
    fields.retain(|(key, _)| key != MUSIC_FIELD);
    fields.push((MUSIC_FIELD.to_owned(), music_to_json(music)));
    write_json_atomic(path, &Json::Obj(fields))
}

pub fn read_state(path: &Path) -> Result<Option<StateDoc>, String> {
    match std::fs::read_to_string(path) {
        Ok(text) => parse_state(&text).map(Some),
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => Ok(None),
        Err(err) => Err(format!("state: cannot read {}: {err}", path.display())),
    }
}

fn to_json(doc: &StateDoc) -> Json {
    let list = |items: &[String]| Json::Arr(items.iter().cloned().map(Json::Str).collect());
    let map = |items: &BTreeMap<String, String>| {
        Json::Obj(
            items
                .iter()
                .map(|(k, v)| (k.clone(), Json::Str(v.clone())))
                .collect(),
        )
    };
    let opt = |value: &Option<String>| match value {
        Some(text) => Json::Str(text.clone()),
        None => Json::Null,
    };
    obj(vec![
        ("schema", Json::Num(doc.schema as f64)),
        ("launcher_version", Json::Str(doc.launcher_version.clone())),
        ("engine_version", Json::Str(doc.engine_version.clone())),
        ("engine_file_hashes", map(&doc.engine_file_hashes)),
        ("hd_version", Json::Str(doc.hd_version.clone())),
        (
            "hd_path",
            match &doc.hd_path {
                Some(p) => Json::Str(p.clone()),
                None => Json::Null,
            },
        ),
        ("components", list(&doc.components)),
        ("patches", list(&doc.patches)),
        ("official_build", Json::Bool(doc.official_build)),
        ("engine_channel", opt(&doc.engine_channel)),
        ("language", opt(&doc.language)),
        ("install_dir", opt(&doc.install_dir)),
        ("game_dir", opt(&doc.game_dir)),
        ("hd_base_version", opt(&doc.hd_base_version)),
        ("package_cache", opt(&doc.package_cache)),
        ("last_check", opt(&doc.last_check)),
    ])
}

pub fn write_language(path: &Path, language: &str) -> Result<(), String> {
    if !matches!(language, "en" | "de") {
        return Err(format!(
            "state: unsupported language {language:?}; supported languages: de, en"
        ));
    }
    let mut doc = read_state(path)?
        .ok_or_else(|| format!("state: missing state file {}", path.display()))?;
    doc.language = Some(language.to_owned());
    validate(&doc)?;
    let text = std::fs::read_to_string(path)
        .map_err(|err| format!("state: cannot read {}: {err}", path.display()))?;
    let root = json::parse(&text).map_err(|e| format!("state: {e}"))?;
    let mut fields = match root {
        Json::Obj(fields) => fields,
        _ => return Err("state: expected JSON object".to_owned()),
    };
    match fields.iter_mut().find(|(key, _)| key == "language") {
        Some((_, value)) => *value = Json::Str(language.to_owned()),
        None => fields.push(("language".to_owned(), Json::Str(language.to_owned()))),
    }
    write_json_atomic(path, &Json::Obj(fields))
}

/// Writes to a sibling `.tmp` file, syncs, and renames over the target.
pub fn write_state_atomic(path: &Path, doc: &StateDoc) -> Result<(), String> {
    validate(doc)?;
    write_json_atomic(path, &to_json(doc))
}

fn write_json_atomic(path: &Path, value: &Json) -> Result<(), String> {
    let json = value.to_string();
    if let Some(parent) = path.parent().filter(|p| !p.as_os_str().is_empty()) {
        std::fs::create_dir_all(parent)
            .map_err(|e| format!("state: cannot create {}: {e}", parent.display()))?;
    }
    let tmp = path.with_file_name(format!(
        "{}.tmp",
        path.file_name()
            .and_then(|n| n.to_str())
            .ok_or_else(|| format!("state: bad path {}", path.display()))?
    ));
    {
        use std::io::Write;
        let mut file = std::fs::File::create(&tmp)
            .map_err(|e| format!("state: cannot create {}: {e}", tmp.display()))?;
        file.write_all(json.as_bytes())
            .map_err(|e| format!("state: cannot write {}: {e}", tmp.display()))?;
        file.sync_all()
            .map_err(|e| format!("state: cannot sync {}: {e}", tmp.display()))?;
    }
    std::fs::rename(&tmp, path)
        .map_err(|e| format!("state: cannot rename {} to {}: {e}", tmp.display(), path.display()))?;
    Ok(())
}

/// Ergebnis des letzten Full-Upscaler-Laufs; liegt als State-Teil neben `comi-hd-state.json`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct UpscalerResult {
    pub status: String,
    pub target: String,
    pub step: Option<String>,
    pub steps_done: usize,
    pub steps_total: usize,
    pub exit_code: i32,
}

pub const UPSCALER_STATE_FILE: &str = "comi-hd-upscaler.json";

pub fn upscaler_result_path(state_path: &Path) -> std::path::PathBuf {
    state_path.with_file_name(UPSCALER_STATE_FILE)
}

pub fn parse_upscaler_result(text: &str) -> Result<UpscalerResult, String> {
    let root = json::parse(text).map_err(|e| format!("upscaler-state: {e}"))?;
    let status = root
        .str_field("status")
        .ok_or_else(|| "upscaler-state: missing field `status`".to_owned())?
        .to_owned();
    if !matches!(status.as_str(), "ok" | "aborted" | "failed") {
        return Err(format!(
            "upscaler-state: unsupported status {status:?}"
        ));
    }
    let target = root
        .str_field("target")
        .ok_or_else(|| "upscaler-state: missing field `target`".to_owned())?
        .to_owned();
    let step = match root.get("step") {
        None | Some(Json::Null) => None,
        Some(Json::Str(value)) => Some(value.clone()),
        Some(_) => return Err("upscaler-state: field `step` must be a string or null".to_owned()),
    };
    let number = |key: &str| -> Result<i64, String> {
        let value = root
            .num_field(key)
            .ok_or_else(|| format!("upscaler-state: missing field `{key}`"))?;
        if !value.is_finite() || value.fract() != 0.0 {
            return Err(format!("upscaler-state: field `{key}` must be an integer"));
        }
        Ok(value as i64)
    };
    let steps_done_raw = number("steps_done")?;
    let steps_done = (u64::try_from(steps_done_raw)
        .map_err(|_| "upscaler-state: `steps_done` must be non-negative".to_owned())?)
        as usize;
    let steps_total_raw = number("steps_total")?;
    let steps_total = (u64::try_from(steps_total_raw)
        .map_err(|_| "upscaler-state: `steps_total` must be non-negative".to_owned())?)
        as usize;
    let exit_code = i32::try_from(number("exit_code")?)
        .map_err(|_| "upscaler-state: `exit_code` out of range".to_owned())?;
    Ok(UpscalerResult {
        status,
        target,
        step,
        steps_done,
        steps_total,
        exit_code,
    })
}

fn upscaler_to_json(result: &UpscalerResult) -> Json {
    obj(vec![
        ("status", Json::Str(result.status.clone())),
        ("target", Json::Str(result.target.clone())),
        (
            "step",
            match &result.step {
                Some(step) => Json::Str(step.clone()),
                None => Json::Null,
            },
        ),
        ("steps_done", Json::Num(result.steps_done as f64)),
        ("steps_total", Json::Num(result.steps_total as f64)),
        ("exit_code", Json::Num(result.exit_code as f64)),
    ])
}

pub fn read_upscaler_result(state_path: &Path) -> Result<Option<UpscalerResult>, String> {
    let path = upscaler_result_path(state_path);
    match std::fs::read_to_string(&path) {
        Ok(text) => parse_upscaler_result(&text).map(Some),
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => Ok(None),
        Err(err) => Err(format!(
            "upscaler-state: cannot read {}: {err}",
            path.display()
        )),
    }
}

pub fn write_upscaler_result(state_path: &Path, result: &UpscalerResult) -> Result<(), String> {
    let path = upscaler_result_path(state_path);
    if let Some(parent) = path.parent().filter(|p| !p.as_os_str().is_empty()) {
        std::fs::create_dir_all(parent)
            .map_err(|e| format!("upscaler-state: cannot create {}: {e}", parent.display()))?;
    }
    let file_name = path
        .file_name()
        .and_then(|n| n.to_str())
        .ok_or_else(|| format!("upscaler-state: bad path {}", path.display()))?;
    let tmp = path.with_file_name(format!("{file_name}.tmp"));
    let text = upscaler_to_json(result).to_string();
    {
        use std::io::Write;
        let mut file = std::fs::File::create(&tmp)
            .map_err(|e| format!("upscaler-state: cannot create {}: {e}", tmp.display()))?;
        file.write_all(text.as_bytes())
            .map_err(|e| format!("upscaler-state: cannot write {}: {e}", tmp.display()))?;
        file.sync_all()
            .map_err(|e| format!("upscaler-state: cannot sync {}: {e}", tmp.display()))?;
    }
    std::fs::rename(&tmp, &path)
        .map_err(|e| format!("upscaler-state: cannot rename {}: {e}", tmp.display()))?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn temp_dir(tag: &str) -> std::path::PathBuf {
        let dir = std::env::temp_dir().join(format!(
            "comi-hd-state-test-{tag}-{}",
            std::process::id()
        ));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).expect("temp dir");
        dir
    }

    fn doc() -> StateDoc {
        StateDoc {
            schema: SCHEMA,
            launcher_version: "0.1.0".to_owned(),
            engine_version: "v0.0.75".to_owned(),
            engine_file_hashes: BTreeMap::from([
                ("SDL2.dll".to_owned(), "dllhash".to_owned()),
                ("comi-hd".to_owned(), "binaryhash".to_owned()),
            ]),
            hd_version: "1.0.11".to_owned(),
            hd_path: Some("/games/COMI/hd".to_owned()),
            components: vec!["engine".to_owned(), "hd".to_owned()],
            patches: vec!["1.0.11".to_owned()],
            official_build: true,
            engine_channel: None,
            language: None,
            install_dir: None,
            game_dir: None,
            hd_base_version: None,
            package_cache: None,
            last_check: None,
        }
    }

    #[test]
    fn roundtrips_and_tolerates_unknown_fields() {
        let dir = temp_dir("roundtrip");
        let path = dir.join("comi-hd-state.json");
        assert_eq!(read_state(&path).unwrap(), None);
        write_state_atomic(&path, &doc()).unwrap();
        assert_eq!(read_state(&path).unwrap(), Some(doc()));
        assert!(!path.with_file_name("comi-hd-state.json.tmp").exists());

        let with_extra = r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.75", "hd_version": "1.0.11", "user_field": {"x": 1}}"#;
        let parsed = parse_state(with_extra).unwrap();
        assert_eq!(parsed.hd_version, "1.0.11");
        assert!(parsed.hd_path.is_none());
        assert!(parsed.engine_file_hashes.is_empty());

        let old_without_hashes = r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.74", "hd_version": "1.0.10"}"#;
        let parsed = parse_state(old_without_hashes).unwrap();
        assert_eq!(parsed.engine_version, "v0.0.74");
        assert!(parsed.engine_file_hashes.is_empty());

        let with_hashes = r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.75", "hd_version": "1.0.11", "engine_file_hashes": {"comi-hd": "abc", "SDL2.dll": "def"}}"#;
        let parsed = parse_state(with_hashes).unwrap();
        assert_eq!(parsed.engine_file_hashes.get("comi-hd").map(String::as_str), Some("abc"));
        assert_eq!(parsed.engine_file_hashes.get("SDL2.dll").map(String::as_str), Some("def"));

        let mut second = doc();
        second.hd_version = "1.0.12".to_owned();
        write_state_atomic(&path, &second).unwrap();
        assert_eq!(read_state(&path).unwrap(), Some(second));

        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn broken_state_reports_clear_error_and_keeps_file() {
        let dir = temp_dir("broken");
        let path = dir.join("comi-hd-state.json");
        std::fs::write(&path, "{not json").unwrap();
        let err = read_state(&path).unwrap_err();
        assert!(err.contains("state:"), "{err}");
        assert_eq!(std::fs::read_to_string(&path).unwrap(), "{not json");

        let missing_field = r#"{"schema": 1, "launcher_version": "x"}"#;
        let err = parse_state(missing_field).unwrap_err();
        assert!(err.contains("missing field"), "{err}");
        assert!(err.contains("engine_version") || err.contains("hd_version"), "{err}");

        let empty_hd = r#"{"schema": 1, "launcher_version": "x", "engine_version": "y", "hd_version": ""}"#;
        assert!(parse_state(empty_hd).unwrap_err().contains("hd_version"));
        let _ = std::fs::remove_dir_all(&dir);
    }
}
