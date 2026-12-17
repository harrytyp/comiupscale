//! Manifeste: Release-Metadaten (`release.json`) und HD-Pakete (`hd_packages.json`).
//!
//! Unbekannte Felder werden toleriert, Pflichtfelder lehnen ab, Schemaversion wird geprueft.

use std::collections::BTreeMap;

use super::json::{self, Json};

pub const SCHEMA: u32 = 1;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Asset {
    pub url: String,
    pub size: u64,
    pub sha256: String,
}

impl Asset {
    pub fn validate(&self) -> Result<(), String> {
        if !(self.url.starts_with("https://") || self.url.starts_with("http://")) {
            return Err(format!("asset url must be http(s): {:?}", self.url));
        }
        if self.size == 0 {
            return Err(format!("asset {:?} has size 0", self.url));
        }
        if !is_sha256(&self.sha256) {
            return Err(format!(
                "asset {:?} has invalid sha256 {:?} (expected 64 lowercase hex characters)",
                self.url, self.sha256
            ));
        }
        Ok(())
    }
}

pub fn is_sha256(value: &str) -> bool {
    value.len() == 64 && value.bytes().all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ReleaseManifest {
    pub launcher: LauncherRelease,
    pub engines: Vec<EngineRelease>,
    pub build: BuildMetadata,
}

impl ReleaseManifest {
    pub fn official_build(&self) -> bool {
        self.build.official_build
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct BuildMetadata {
    pub official_build: bool,
    pub commit: Option<String>,
    pub ref_name: Option<String>,
    pub built_at: Option<String>,
}

impl Default for BuildMetadata {
    fn default() -> Self {
        Self {
            official_build: true,
            commit: None,
            ref_name: None,
            built_at: None,
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LauncherRelease {
    pub version: String,
    pub assets: BTreeMap<String, Asset>,
    pub helper_assets: BTreeMap<String, Asset>,
    pub pipeline_assets: BTreeMap<String, Asset>,
    pub official_build: bool,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EngineRelease {
    pub version: String,
    pub assets: BTreeMap<String, Asset>,
    pub official_build: bool,
}

fn field_str<'a>(value: &'a Json, key: &str, ctx: &str) -> Result<&'a str, String> {
    value
        .str_field(key)
        .ok_or_else(|| format!("{ctx}: missing field `{key}`"))
}

pub(crate) fn parse_asset(value: &Json, ctx: &str) -> Result<Asset, String> {
    value
        .fields()
        .map_err(|e| format!("{ctx}: asset: {e}"))?;
    let url = field_str(value, "url", ctx)?.to_owned();
    let size = value
        .num_field("size")
        .ok_or_else(|| format!("{ctx}: missing field `size`"))?;
    if size < 0.0 || size.fract() != 0.0 {
        return Err(format!("{ctx}: size must be a non-negative integer"));
    }
    let sha256 = field_str(value, "sha256", ctx)?.to_owned();
    Ok(Asset {
        url,
        size: size as u64,
        sha256,
    })
}

fn parse_assets(value: &Json, ctx: &str) -> Result<BTreeMap<String, Asset>, String> {
    let fields = value
        .fields()
        .map_err(|e| format!("{ctx}: assets: {e}"))?;
    let mut assets = BTreeMap::new();
    for (platform, entry) in fields {
        let asset = parse_asset(entry, &format!("{ctx} platform {platform}"))?;
        assets.insert(platform.clone(), asset);
    }
    Ok(assets)
}

/// Optional platform map for the separate update helper binary. Accepted shapes:
/// `launcher.helper_assets` / `launcher.helper` / `launcher.update_helper`
/// directly as `{platform: asset}` or wrapped as `{"assets": {platform: asset}}`;
/// `update_helper` may also sit at the top level.
fn parse_helper_assets(launcher: &Json, root: &Json) -> Result<BTreeMap<String, Asset>, String> {
    let value = launcher
        .get("helper_assets")
        .or_else(|| launcher.get("helper"))
        .or_else(|| launcher.get("update_helper"))
        .or_else(|| root.get("update_helper"))
        .or_else(|| root.get("helper_assets"));
    let Some(value) = value else {
        return Ok(BTreeMap::new());
    };
    if matches!(value, Json::Null) {
        return Ok(BTreeMap::new());
    }
    value
        .fields()
        .map_err(|e| format!("release.json update helper: {e}"))?;
    let assets_value = match value.get("assets") {
        Some(inner) => {
            if value.str_field("version").is_some()
                || value.str_field("url").is_none() && value.get("sha256").is_none()
            {
                inner
            } else {
                value
            }
        }
        None => value,
    };
    parse_assets(assets_value, "release.json update helper")
}

/// Optional platform map for the full-upscaler pipeline package. Accepted shapes:
/// `launcher.pipeline_assets` / `launcher.pipeline` or top-level `pipeline_assets` /
/// `pipeline`, directly as `{platform: asset}` or wrapped as `{"assets": {platform: asset}}`.
fn parse_pipeline_assets(launcher: &Json, root: &Json) -> Result<BTreeMap<String, Asset>, String> {
    let value = launcher
        .get("pipeline_assets")
        .or_else(|| launcher.get("pipeline"))
        .or_else(|| root.get("pipeline_assets"))
        .or_else(|| root.get("pipeline"));
    let Some(value) = value else {
        return Ok(BTreeMap::new());
    };
    if matches!(value, Json::Null) {
        return Ok(BTreeMap::new());
    }
    value
        .fields()
        .map_err(|e| format!("release.json pipeline: {e}"))?;
    let assets_value = match value.get("assets") {
        Some(inner) => {
            if value.str_field("version").is_some()
                || value.str_field("url").is_none() && value.get("sha256").is_none()
            {
                inner
            } else {
                value
            }
        }
        None => value,
    };
    parse_assets(assets_value, "release.json pipeline")
}

fn parse_schema(root: &Json, file: &str) -> Result<(), String> {
    let schema = root
        .num_field("schema")
        .ok_or_else(|| format!("{file}: missing field `schema`"))?;
    if schema.fract() != 0.0 || schema < 0.0 {
        return Err(format!("{file}: schema must be an integer"));
    }
    let schema = schema as u32;
    if schema != SCHEMA {
        return Err(format!("{file}: unsupported schema {schema}, expected {SCHEMA}"));
    }
    Ok(())
}

fn check_platform_assets(what: &str, assets: &BTreeMap<String, Asset>) -> Result<(), String> {
    if assets.is_empty() {
        return Err(format!("{what}: no platform assets"));
    }
    for (platform, asset) in assets {
        asset
            .validate()
            .map_err(|e| format!("{what} platform {platform}: {e}"))?;
    }
    Ok(())
}

fn parse_bool_field(value: &Json, key: &str, ctx: &str) -> Result<Option<bool>, String> {
    match value.get(key) {
        None | Some(Json::Null) => Ok(None),
        Some(Json::Bool(flag)) => Ok(Some(*flag)),
        Some(_) => Err(format!("{ctx}: field `{key}` must be a boolean")),
    }
}

fn parse_build_metadata(value: &Json, ctx: &str) -> Result<BuildMetadata, String> {
    value.fields().map_err(|e| format!("{ctx}: {e}"))?;
    let official_build = parse_bool_field(value, "official_build", ctx)?.unwrap_or(true);
    let opt_str = |key: &str| -> Result<Option<String>, String> {
        match value.get(key) {
            None | Some(Json::Null) => Ok(None),
            Some(Json::Str(s)) => Ok(Some(s.clone())),
            Some(_) => Err(format!("{ctx}: field `{key}` must be a string")),
        }
    };
    Ok(BuildMetadata {
        official_build,
        commit: opt_str("commit")?,
        ref_name: opt_str("ref")?.or(opt_str("ref_name")?),
        built_at: opt_str("built_at")?.or(opt_str("date")?),
    })
}

fn parse_entry_build(
    value: &Json,
    ctx: &str,
    default: &BuildMetadata,
) -> Result<bool, String> {
    let mut official_build = default.official_build;
    if let Some(build) = value.get("build") {
        build.fields().map_err(|e| format!("{ctx} build: {e}"))?;
        if let Some(flag) = parse_bool_field(build, "official_build", &format!("{ctx} build"))? {
            official_build = flag;
        }
    }
    if let Some(flag) = parse_bool_field(value, "official_build", ctx)? {
        official_build = flag;
    }
    Ok(official_build)
}

pub fn parse_release(text: &str) -> Result<ReleaseManifest, String> {
    let root = json::parse(text).map_err(|e| format!("release.json: {e}"))?;
    root.fields().map_err(|e| format!("release.json: {e}"))?;
    parse_schema(&root, "release.json")?;
    let mut build = match root.get("build") {
        None | Some(Json::Null) => BuildMetadata::default(),
        Some(value) => parse_build_metadata(value, "release.json build")?,
    };
    if let Some(flag) = parse_bool_field(&root, "official_build", "release.json")? {
        build.official_build = flag;
    }
    let launcher = root
        .get("launcher")
        .ok_or("release.json: missing field `launcher`")?;
    let assets = parse_assets(
        launcher
            .get("assets")
            .ok_or("release.json: launcher: missing field `assets`")?,
        "release.json launcher",
    )?;
    let helper_assets = parse_helper_assets(launcher, &root)?;
    let pipeline_assets = parse_pipeline_assets(launcher, &root)?;
    let launcher = LauncherRelease {
        version: field_str(launcher, "version", "release.json launcher")?.to_owned(),
        assets,
        helper_assets,
        pipeline_assets,
        official_build: parse_entry_build(launcher, "release.json launcher", &build)?,
    };
    if launcher.version.trim().is_empty() {
        return Err("release.json: launcher version is empty".to_owned());
    }
    check_platform_assets("release.json launcher", &launcher.assets)?;
    if !launcher.helper_assets.is_empty() {
        check_platform_assets("release.json update helper", &launcher.helper_assets)?;
    }
    if !launcher.pipeline_assets.is_empty() {
        check_platform_assets("release.json pipeline", &launcher.pipeline_assets)?;
    }

    let engines_json = root
        .get("engines")
        .ok_or("release.json: missing field `engines`")?;
    let engines_raw = engines_json
        .arr()
        .map_err(|e| format!("release.json: engines: {e}"))?;
    let mut engines = Vec::new();
    for entry in engines_raw {
        let version = field_str(entry, "version", "release.json engine")?.to_owned();
        if version.trim().is_empty() {
            return Err("release.json: engine version is empty".to_owned());
        }
        let assets = parse_assets(
            entry
                .get("assets")
                .ok_or_else(|| format!("release.json engine {version}: missing field `assets`"))?,
            &format!("release.json engine {version}"),
        )?;
        check_platform_assets(&format!("release.json engine {version}"), &assets)?;
        let official_build = parse_entry_build(
            entry,
            &format!("release.json engine {version}"),
            &build,
        )?;
        engines.push(EngineRelease {
            version,
            assets,
            official_build,
        });
    }
    Ok(ReleaseManifest {
        launcher,
        engines,
        build,
    })
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct HdPackages {
    pub packages: Vec<HdPackage>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PackageKind {
    Base,
    Patch,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct HdPackage {
    pub id: String,
    pub kind: PackageKind,
    pub patch_from: Option<String>,
    pub asset: Asset,
    pub components: Vec<String>,
}

pub fn parse_hd_packages(text: &str) -> Result<HdPackages, String> {
    let root = json::parse(text).map_err(|e| format!("hd_packages.json: {e}"))?;
    parse_schema(&root, "hd_packages.json")?;
    let entries = root
        .get("packages")
        .ok_or("hd_packages.json: missing field `packages`")?
        .arr()
        .map_err(|e| format!("hd_packages.json: packages: {e}"))?;
    if entries.is_empty() {
        return Err("hd_packages.json: no packages".to_owned());
    }
    let mut packages = Vec::new();
    for entry in entries {
        let id = field_str(entry, "id", "hd_packages.json package")?.to_owned();
        if id.trim().is_empty() {
            return Err("hd_packages.json: package id is empty".to_owned());
        }
        let ctx = format!("hd_packages.json package {id}");
        let kind_text = field_str(entry, "kind", &ctx)?;
        let kind = match kind_text {
            "base" => PackageKind::Base,
            "patch" => PackageKind::Patch,
            other => return Err(format!("{ctx}: unknown kind {other:?}")),
        };
        let patch_from = match entry.str_field("patch_from") {
            Some(s) => Some(s.to_owned()),
            None => None,
        };
        if kind == PackageKind::Patch && patch_from.is_none() {
            return Err(format!("{ctx}: patch needs patch_from"));
        }
        let asset = parse_asset(
            entry.get("asset").ok_or_else(|| format!("{ctx}: missing field `asset`"))?,
            &ctx,
        )?;
        asset.validate().map_err(|e| format!("{ctx}: {e}"))?;
        let components = match entry.get("components") {
            Some(value) => value
                .arr()
                .map_err(|e| format!("{ctx}: components: {e}"))?
                .iter()
                .map(|item| match item {
                    Json::Str(s) => Ok(s.clone()),
                    _ => Err(format!("{ctx}: components must be strings")),
                })
                .collect::<Result<Vec<_>, _>>()?,
            None => Vec::new(),
        };
        packages.push(HdPackage {
            id,
            kind,
            patch_from,
            asset,
            components,
        });
    }
    Ok(HdPackages { packages })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn asset() -> Asset {
        Asset {
            url: "https://example.invalid/hd.zip".to_owned(),
            size: 1024,
            sha256: "a".repeat(64),
        }
    }

    #[test]
    fn valid_release_and_hd_packages_parse() {
        let release = r#"{
            "schema": 1,
            "comment": "unknown top-level field is tolerated",
            "launcher": {
                "version": "0.1.0",
                "assets": {"linux": {"url": "https://example.invalid/launcher.tar.gz", "size": 10, "sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"}}
            },
            "engines": [
                {"version": "v0.0.75", "assets": {"windows": {"url": "https://example.invalid/engine.zip", "size": 20, "sha256": "1111111111111111111111111111111111111111111111111111111111111111", "extra": true}}}
            ]
        }"#;
        let manifest = parse_release(release).expect("valid release manifest");
        assert_eq!(manifest.launcher.version, "0.1.0");
        assert_eq!(manifest.engines.len(), 1);
        assert_eq!(manifest.engines[0].version, "v0.0.75");

        let hd = r#"{
            "schema": 1,
            "packages": [
                {"id": "base-1.0.11", "kind": "base", "asset": {"url": "https://example.invalid/base.zip", "size": 100, "sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}, "components": ["backgrounds", "objects"]},
                {"id": "patch-1.0.11", "kind": "patch", "patch_from": "1.0.10", "asset": {"url": "https://example.invalid/patch.zip", "size": 50, "sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}}
            ]
        }"#;
        let parsed = parse_hd_packages(hd).expect("valid hd packages");
        assert_eq!(parsed.packages.len(), 2);
        assert_eq!(parsed.packages[0].kind, PackageKind::Base);
        assert_eq!(parsed.packages[0].components, vec!["backgrounds", "objects"]);
        assert_eq!(parsed.packages[1].patch_from.as_deref(), Some("1.0.10"));
    }

    #[test]
    fn missing_required_fields_and_broken_json_are_rejected() {
        let missing = r#"{"schema": 1, "launcher": {"assets": {}}, "engines": []}"#;
        let err = parse_release(missing).unwrap_err();
        assert!(err.contains("release.json"), "{err}");
        assert!(err.contains("version"), "{err}");

        let broken = r#"{"schema": 1, "launcher": {"version": "x", "assets": {"#;
        assert!(parse_release(broken).unwrap_err().contains("release.json"));

        let bad_sha = r#"{"schema": 1, "packages": [{"id": "base", "kind": "base", "asset": {"url": "https://example.invalid/a.zip", "size": 1, "sha256": "ABC"}}]}"#;
        let err = parse_hd_packages(bad_sha).unwrap_err();
        assert!(err.contains("sha256"), "{err}");

        let patch_without_from = r#"{"schema": 1, "packages": [{"id": "p", "kind": "patch", "asset": {"url": "https://example.invalid/a.zip", "size": 1, "sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}}]}"#;
        let err = parse_hd_packages(patch_without_from).unwrap_err();
        assert!(err.contains("patch_from"), "{err}");

        let wrong_schema = r#"{"schema": 2, "launcher": {"version": "x", "assets": {}}, "engines": []}"#;
        assert!(parse_release(wrong_schema).unwrap_err().contains("schema"));
    }

    #[test]
    fn release_pipeline_assets_are_optional_and_parse() {
        let without = r#"{
            "schema": 1,
            "launcher": {
                "version": "0.1.0",
                "assets": {"linux-x64": {"url": "https://example.invalid/launcher", "size": 10, "sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"}}
            },
            "engines": []
        }"#;
        let old = parse_release(without).expect("old release without pipeline");
        assert!(old.launcher.pipeline_assets.is_empty());

        let with_launcher = r#"{
            "schema": 1,
            "launcher": {
                "version": "0.1.0",
                "assets": {"linux-x64": {"url": "https://example.invalid/launcher", "size": 10, "sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"}},
                "pipeline_assets": {"linux-x64": {"url": "https://example.invalid/pipeline-linux.zip", "size": 30, "sha256": "2222222222222222222222222222222222222222222222222222222222222222"}}
            },
            "engines": []
        }"#;
        let manifest = parse_release(with_launcher).expect("launcher.pipeline_assets parses");
        let pipeline = manifest
            .launcher
            .pipeline_assets
            .get("linux-x64")
            .expect("pipeline asset present");
        assert_eq!(pipeline.url, "https://example.invalid/pipeline-linux.zip");
        assert_eq!(pipeline.size, 30);
        assert_eq!(pipeline.sha256, "2".repeat(64));

        let top_level = r#"{
            "schema": 1,
            "launcher": {
                "version": "0.1.0",
                "assets": {"linux-x64": {"url": "https://example.invalid/launcher", "size": 10, "sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"}}
            },
            "pipeline_assets": {"assets": {"macos-arm64": {"url": "https://example.invalid/pipeline-mac.zip", "size": 40, "sha256": "3333333333333333333333333333333333333333333333333333333333333333"}}},
            "engines": []
        }"#;
        let manifest = parse_release(top_level).expect("top-level wrapped pipeline_assets parses");
        assert_eq!(manifest.launcher.pipeline_assets.len(), 1);
        assert!(manifest.launcher.pipeline_assets.contains_key("macos-arm64"));
    }

    #[test]
    fn release_pipeline_assets_reject_invalid_sha256_and_size() {
        let bad_sha = r#"{
            "schema": 1,
            "launcher": {
                "version": "0.1.0",
                "assets": {"linux-x64": {"url": "https://example.invalid/launcher", "size": 10, "sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"}},
                "pipeline_assets": {"linux-x64": {"url": "https://example.invalid/pipeline.zip", "size": 30, "sha256": "ABC"}}
            },
            "engines": []
        }"#;
        let err = parse_release(bad_sha).unwrap_err();
        assert!(err.contains("sha256"), "{err}");

        let zero_size = r#"{
            "schema": 1,
            "launcher": {
                "version": "0.1.0",
                "assets": {"linux-x64": {"url": "https://example.invalid/launcher", "size": 10, "sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"}},
                "pipeline_assets": {"linux-x64": {"url": "https://example.invalid/pipeline.zip", "size": 0, "sha256": "4444444444444444444444444444444444444444444444444444444444444444"}}
            },
            "engines": []
        }"#;
        let err = parse_release(zero_size).unwrap_err();
        assert!(err.contains("size"), "{err}");
    }

    #[test]
    fn asset_validation_rejects_bad_values() {
        let mut a = asset();
        a.size = 0;
        assert!(a.validate().unwrap_err().contains("size 0"));
        let mut a = asset();
        a.url = "ftp://example.invalid/x".to_owned();
        assert!(a.validate().unwrap_err().contains("http"));
        let mut a = asset();
        a.sha256 = "z".repeat(64);
        assert!(a.validate().unwrap_err().contains("sha256"));
    }
}
