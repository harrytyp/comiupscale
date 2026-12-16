//! Zustandsfile `comi-hd-state.json`: versioniert, atomar geschrieben (tmp + rename).

use std::path::Path;

use super::json::{self, Json, obj};

pub const SCHEMA: u32 = 1;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct StateDoc {
    pub schema: u32,
    pub launcher_version: String,
    pub engine_version: String,
    pub hd_version: String,
    pub hd_path: Option<String>,
    pub components: Vec<String>,
    pub patches: Vec<String>,
    pub official_build: bool,
}

impl StateDoc {
    pub fn fresh() -> Self {
        Self {
            schema: SCHEMA,
            launcher_version: String::new(),
            engine_version: String::new(),
            hd_version: String::new(),
            hd_path: None,
            components: Vec::new(),
            patches: Vec::new(),
            official_build: true,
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
        hd_version: field("hd_version")?,
        hd_path: root.str_field("hd_path").map(|s| s.to_owned()),
        components: str_list(&root, "components")?,
        patches: str_list(&root, "patches")?,
        official_build,
    };
    validate(&doc)?;
    Ok(doc)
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

pub fn read_state(path: &Path) -> Result<Option<StateDoc>, String> {
    match std::fs::read_to_string(path) {
        Ok(text) => parse_state(&text).map(Some),
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => Ok(None),
        Err(err) => Err(format!("state: cannot read {}: {err}", path.display())),
    }
}

fn to_json(doc: &StateDoc) -> Json {
    let list = |items: &[String]| Json::Arr(items.iter().cloned().map(Json::Str).collect());
    obj(vec![
        ("schema", Json::Num(doc.schema as f64)),
        ("launcher_version", Json::Str(doc.launcher_version.clone())),
        ("engine_version", Json::Str(doc.engine_version.clone())),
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
    ])
}

/// Writes to a sibling `.tmp` file, syncs, and renames over the target.
pub fn write_state_atomic(path: &Path, doc: &StateDoc) -> Result<(), String> {
    validate(doc)?;
    let json = to_json(doc).to_string();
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
            hd_version: "1.0.11".to_owned(),
            hd_path: Some("/games/COMI/hd".to_owned()),
            components: vec!["engine".to_owned(), "hd".to_owned()],
            patches: vec!["1.0.11".to_owned()],
            official_build: true,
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
