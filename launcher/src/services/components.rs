//! On-Demand-Komponenten: Bedarf je Funktion, versionierter Cache, SHA-256-Pruefung,
//! Reparatur, Belegungsanzeige. Keine Komponente liegt im Launcher-Binary oder Release.

use std::collections::{BTreeMap, BTreeSet};
use std::fs;
use std::path::{Path, PathBuf};

use super::download::sha256_file;
use super::json::{self, Json};

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Component {
    Engine,
    HdExpress,
    Pipeline,
    AlphaBleed,
    Ffmpeg,
    Videos,
}

impl Component {
    pub const ALL: [Component; 6] = [
        Component::Engine,
        Component::HdExpress,
        Component::Pipeline,
        Component::AlphaBleed,
        Component::Ffmpeg,
        Component::Videos,
    ];

    pub fn id(self) -> &'static str {
        match self {
            Component::Engine => "engine",
            Component::HdExpress => "hd-express",
            Component::Pipeline => "full-pipeline",
            Component::AlphaBleed => "alpha-bleed",
            Component::Ffmpeg => "ffmpeg",
            Component::Videos => "videos",
        }
    }

    pub fn parse(id: &str) -> Option<Component> {
        Component::ALL.into_iter().find(|c| c.id() == id)
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Feature {
    BaseEngine,
    ExpressHd,
    FullPipeline,
    AlphaBleed,
    MusicFfmpeg,
    Videos,
}

impl Feature {
    pub const ALL: [Feature; 6] = [
        Feature::BaseEngine,
        Feature::ExpressHd,
        Feature::FullPipeline,
        Feature::AlphaBleed,
        Feature::MusicFfmpeg,
        Feature::Videos,
    ];

    pub fn id(self) -> &'static str {
        match self {
            Feature::BaseEngine => "base-engine",
            Feature::ExpressHd => "express-hd",
            Feature::FullPipeline => "full-pipeline",
            Feature::AlphaBleed => "alpha-bleed",
            Feature::MusicFfmpeg => "music-ffmpeg",
            Feature::Videos => "videos",
        }
    }

    pub fn needs(self) -> &'static [Component] {
        match self {
            Feature::BaseEngine => &[Component::Engine],
            Feature::ExpressHd => &[Component::Engine, Component::HdExpress],
            Feature::FullPipeline => &[
                Component::Engine,
                Component::Pipeline,
                Component::AlphaBleed,
            ],
            Feature::AlphaBleed => &[Component::AlphaBleed],
            Feature::MusicFfmpeg => &[Component::Ffmpeg],
            Feature::Videos => &[Component::Videos],
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ComponentSpec {
    pub component: Component,
    pub version: String,
    pub file_name: String,
    pub url: String,
    pub size: u64,
    pub sha256: String,
    /// Stable manifest id; empty falls back to `component.id()`.
    pub entry_id: String,
    /// Cache subfolder (and install target); empty falls back to `component.id()`.
    pub target_dir: String,
}

impl ComponentSpec {
    pub fn key(&self) -> String {
        if self.entry_id.is_empty() {
            self.component.id().to_owned()
        } else {
            self.entry_id.clone()
        }
    }

    fn cache_namespace(&self) -> &str {
        if self.target_dir.is_empty() {
            self.component.id()
        } else {
            &self.target_dir
        }
    }
}

pub const PIPELINE_COMPONENTS_SCHEMA: u32 = 1;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum EntryStatus {
    Complete,
    Incomplete,
}

impl EntryStatus {
    pub fn id(self) -> &'static str {
        match self {
            EntryStatus::Complete => "vollstaendig",
            EntryStatus::Incomplete => "unvollstaendig",
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct PipelineEntry {
    pub id: String,
    pub component: Component,
    pub version: Option<String>,
    pub urls: BTreeMap<String, Option<String>>,
    pub bytes: Option<u64>,
    pub sha256: Option<String>,
    pub license: Option<String>,
    pub license_required: bool,
    pub target_dir: String,
    pub file_name: Option<String>,
    pub optional: bool,
    pub status: EntryStatus,
    pub missing_fields: Vec<String>,
}

impl PipelineEntry {
    pub fn is_incomplete(&self) -> bool {
        self.status == EntryStatus::Incomplete
    }

    pub fn missing_fields(&self) -> &[String] {
        &self.missing_fields
    }

    pub fn url_for(&self, platform: &str) -> Option<&str> {
        self.urls
            .get(platform)
            .and_then(|value| value.as_deref())
    }

    pub fn to_spec(&self, platform: &str) -> Result<ComponentSpec, String> {
        if self.status != EntryStatus::Complete {
            let missing = if self.missing_fields.is_empty() {
                "status".to_owned()
            } else {
                self.missing_fields.join(", ")
            };
            return Err(format!(
                "component {} is unvollstaendig (missing: {missing}); refusing to install",
                self.id
            ));
        }
        if !self.missing_fields.is_empty() {
            return Err(format!(
                "component {} is unvollstaendig (missing: {}); refusing to install",
                self.id,
                self.missing_fields.join(", ")
            ));
        }
        let version = self
            .version
            .clone()
            .filter(|v| !v.trim().is_empty())
            .ok_or_else(|| format!("component {}: missing version", self.id))?;
        let url = self
            .url_for(platform)
            .filter(|url| !url.trim().is_empty())
            .ok_or_else(|| format!("component {}: no url for platform {platform}", self.id))?
            .to_owned();
        if !(url.starts_with("https://") || url.starts_with("http://")) {
            return Err(format!(
                "component {}: url must be http(s): {url:?}",
                self.id
            ));
        }
        let size = self
            .bytes
            .filter(|size| *size > 0)
            .ok_or_else(|| format!("component {}: missing bytes", self.id))?;
        let sha256 = self
            .sha256
            .clone()
            .filter(|sha| is_sha256(sha))
            .ok_or_else(|| format!("component {}: missing or invalid sha256", self.id))?;
        if self.license_required && self.license.as_deref().unwrap_or("").trim().is_empty() {
            return Err(format!(
                "component {}: license is required but missing",
                self.id
            ));
        }
        let file_name = match &self.file_name {
            Some(name) if !name.trim().is_empty() => name.clone(),
            _ => file_name_from_url(&url),
        };
        Ok(ComponentSpec {
            component: self.component,
            version,
            file_name,
            url,
            size,
            sha256,
            entry_id: self.id.clone(),
            target_dir: self.target_dir.clone(),
        })
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct PipelineManifest {
    pub schema: u32,
    pub entries: Vec<PipelineEntry>,
}

impl PipelineManifest {
    pub fn entry(&self, id: &str) -> Option<&PipelineEntry> {
        self.entries.iter().find(|entry| entry.id == id)
    }

    pub fn complete_specs(&self, platform: &str) -> Result<Vec<ComponentSpec>, String> {
        let mut specs = Vec::new();
        for entry in &self.entries {
            if entry.status == EntryStatus::Complete {
                specs.push(entry.to_spec(platform)?);
            }
        }
        Ok(specs)
    }

    pub fn status_report(&self, cache_dir: &Path, platform: &str) -> BTreeMap<String, String> {
        let mut report = BTreeMap::new();
        for entry in &self.entries {
            let text = if entry.status != EntryStatus::Complete {
                entry.status.id().to_owned()
            } else {
                match entry.to_spec(platform) {
                    Ok(spec) => {
                        let st = status(cache_dir, &spec);
                        match &st {
                            Status::Corrupt(reason) => format!("corrupt ({reason})"),
                            _ => st.id().to_owned(),
                        }
                    }
                    Err(err) => format!("unvollstaendig: {err}"),
                }
            };
            report.insert(entry.id.clone(), text);
        }
        report
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Status {
    Present,
    Missing,
    Corrupt(String),
    Outdated { have: String },
}

impl Status {
    pub fn id(&self) -> &'static str {
        match self {
            Status::Present => "present",
            Status::Missing => "missing",
            Status::Corrupt(_) => "corrupt",
            Status::Outdated { .. } => "outdated",
        }
    }
}

pub fn default_cache_dir() -> Option<PathBuf> {
    if cfg!(target_os = "windows") {
        std::env::var_os("LOCALAPPDATA")
            .map(|d| PathBuf::from(d).join("comi-hd-launcher").join("cache"))
    } else if cfg!(target_os = "macos") {
        std::env::var_os("HOME")
            .map(|h| PathBuf::from(h).join("Library").join("Caches").join("comi-hd-launcher"))
    } else {
        if let Some(dir) = std::env::var_os("XDG_CACHE_HOME") {
            if !dir.is_empty() {
                return Some(PathBuf::from(dir).join("comi-hd-launcher"));
            }
        }
        std::env::var_os("HOME").map(|h| PathBuf::from(h).join(".cache").join("comi-hd-launcher"))
    }
}

/// Versioned cache path: `<cache>/<target_dir | component>/<version>/<file>`.
pub fn component_path(cache_dir: &Path, spec: &ComponentSpec) -> PathBuf {
    cache_dir
        .join(spec.cache_namespace())
        .join(&spec.version)
        .join(&spec.file_name)
}

pub fn status(cache_dir: &Path, spec: &ComponentSpec) -> Status {
    let path = component_path(cache_dir, spec);
    let Ok(meta) = std::fs::metadata(&path) else {
        // another version present?
        let base = cache_dir.join(spec.cache_namespace());
        if let Ok(entries) = std::fs::read_dir(&base) {
            for entry in entries.flatten() {
                if entry.path().is_dir() && entry.file_name() != spec.version.as_str() {
                    return Status::Outdated {
                        have: entry.file_name().to_string_lossy().into_owned(),
                    };
                }
            }
        }
        return Status::Missing;
    };
    if meta.len() != spec.size {
        return Status::Corrupt(format!(
            "size {} instead of {}",
            meta.len(),
            spec.size
        ));
    }
    match sha256_file(&path) {
        Ok(actual) if actual == spec.sha256 => Status::Present,
        Ok(actual) => Status::Corrupt(format!("sha256 {actual} instead of {}", spec.sha256)),
        Err(e) => Status::Corrupt(e),
    }
}

pub fn usage_bytes(cache_dir: &Path, specs: &[ComponentSpec]) -> u64 {
    specs
        .iter()
        .filter_map(|spec| std::fs::metadata(component_path(cache_dir, spec)).ok())
        .map(|m| m.len())
        .sum()
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EnsureOutcome {
    pub downloaded: Vec<Component>,
    pub skipped: Vec<Component>,
    pub bytes_on_disk: u64,
}

fn specs_for<'a>(specs: &'a [ComponentSpec], component: Component) -> Vec<&'a ComponentSpec> {
    specs
        .iter()
        .filter(|s| s.component == component)
        .collect()
}

/// Makes sure every component the feature needs is present and intact.
/// `fetch(spec, target)` downloads into `target`; it is only called for missing,
/// corrupt or outdated components.
pub fn ensure_feature(
    cache_dir: &Path,
    feature: Feature,
    specs: &[ComponentSpec],
    fetch: &mut dyn FnMut(&ComponentSpec, &Path) -> Result<(), String>,
) -> Result<EnsureOutcome, String> {
    let mut needed: Vec<Component> = feature.needs().to_vec();
    needed.sort();
    needed.dedup();
    let mut downloaded = Vec::new();
    let mut skipped = Vec::new();
    for component in needed {
        let matching = specs_for(specs, component);
        if matching.is_empty() {
            return Err(format!("no spec for component {}", component.id()));
        }
        for spec in matching {
            let status = status(cache_dir, spec);
            match status {
                Status::Present => {
                    skipped.push(component);
                    continue;
                }
                Status::Missing | Status::Corrupt(_) | Status::Outdated { .. } => {}
            }
            let label = spec.key();
            let target = component_path(cache_dir, spec);
            if let Some(parent) = target.parent() {
                std::fs::create_dir_all(parent)
                    .map_err(|e| format!("cannot create {}: {e}", parent.display()))?;
            }
            let tmp = target.with_file_name(format!("{}.download", spec.file_name));
            let _ = std::fs::remove_file(&tmp);
            fetch(spec, &tmp).map_err(|err| {
                format!(
                    "component {label} ({}) for feature {}: {err}",
                    component.id(),
                    feature.id()
                )
            })?;
            let meta = std::fs::metadata(&tmp).map_err(|e| {
                format!("component {label}: download missing: {e}")
            })?;
            if meta.len() != spec.size {
                let _ = std::fs::remove_file(&tmp);
                return Err(format!(
                    "component {label}: size {} instead of {}",
                    meta.len(),
                    spec.size
                ));
            }
            let actual = sha256_file(&tmp).map_err(|e| {
                let _ = std::fs::remove_file(&tmp);
                format!("component {label}: {e}")
            })?;
            if actual != spec.sha256 {
                let _ = std::fs::remove_file(&tmp);
                return Err(format!(
                    "component {label}: sha256 {actual} instead of {}",
                    spec.sha256
                ));
            }
            std::fs::rename(&tmp, &target).map_err(|e| {
                format!("component {label}: cannot move into cache: {e}")
            })?;
            downloaded.push(component);
        }
    }
    Ok(EnsureOutcome {
        downloaded,
        skipped,
        bytes_on_disk: usage_bytes(cache_dir, specs),
    })
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RepairReport {
    pub repaired: Vec<Component>,
    pub skipped: Vec<Component>,
    pub bytes_on_disk: u64,
}

/// Prueft die uebergebenen Features und stellt fehlende, korrupte oder veraltete
/// Komponenten ueber denselben Fetch-/SHA-Pfad wie `ensure_feature` wieder her.
/// Heil oder bereits in diesem Lauf reparierte Komponenten werden nicht erneut
/// geladen. `specs` muss alle von den Features benoetigten Komponenten abdecken.
pub fn repair_features(
    cache_dir: &Path,
    features: &[Feature],
    specs: &[ComponentSpec],
    fetch: &mut dyn FnMut(&ComponentSpec, &Path) -> Result<(), String>,
) -> Result<RepairReport, String> {
    let mut repaired: Vec<Component> = Vec::new();
    let mut skipped: Vec<Component> = Vec::new();
    for &feature in features {
        let outcome = ensure_feature(cache_dir, feature, specs, fetch)?;
        for component in outcome.downloaded {
            if !repaired.contains(&component) {
                repaired.push(component);
            }
        }
        for component in outcome.skipped {
            if !repaired.contains(&component) && !skipped.contains(&component) {
                skipped.push(component);
            }
        }
    }
    repaired.sort();
    repaired.dedup();
    skipped.retain(|component| !repaired.contains(component));
    skipped.sort();
    skipped.dedup();
    Ok(RepairReport {
        repaired,
        skipped,
        bytes_on_disk: usage_bytes(cache_dir, specs),
    })
}

/// Prueft alle sechs Features und stellt fehlende, korrupte oder veraltete
/// Komponenten ueber denselben Fetch-/SHA-Pfad wie `ensure_feature` wieder her.
/// Heil oder bereits in diesem Lauf reparierte Komponenten werden nicht erneut
/// geladen. `specs` muss alle Komponenten aus `Feature::ALL` abdecken.
pub fn repair_all(
    cache_dir: &Path,
    specs: &[ComponentSpec],
    fetch: &mut dyn FnMut(&ComponentSpec, &Path) -> Result<(), String>,
) -> Result<RepairReport, String> {
    repair_features(cache_dir, &Feature::ALL, specs, fetch)
}

pub fn status_report(cache_dir: &Path, specs: &[ComponentSpec]) -> BTreeMap<String, String> {
    specs
        .iter()
        .map(|spec| {
            let st = status(cache_dir, spec);
            let text = match &st {
                Status::Corrupt(reason) => format!("corrupt ({reason})"),
                _ => st.id().to_owned(),
            };
            (spec.key(), text)
        })
        .collect()
}

fn is_sha256(value: &str) -> bool {
    value.len() == 64 && value.bytes().all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

fn file_name_from_url(url: &str) -> String {
    let without_query = url.split(['?', '#']).next().unwrap_or(url);
    without_query
        .rsplit('/')
        .next()
        .filter(|name| !name.trim().is_empty())
        .unwrap_or("download")
        .to_owned()
}

fn valid_target_dir(value: &str) -> bool {
    if value.trim().is_empty() || value.starts_with('/') || value.contains('\\') {
        return false;
    }
    value.split('/').all(|part| {
        !part.is_empty()
            && part != "."
            && part != ".."
            && part
                .chars()
                .all(|c| c.is_ascii_alphanumeric() || matches!(c, '-' | '_' | '.'))
    })
}

fn required_string(value: &Json, key: &str, ctx: &str) -> Result<String, String> {
    match value.get(key) {
        Some(Json::Str(text)) if !text.trim().is_empty() => Ok(text.clone()),
        Some(Json::Str(_)) => Err(format!("{ctx}: field `{key}` must not be empty")),
        Some(_) => Err(format!("{ctx}: field `{key}` must be a string")),
        None => Err(format!("{ctx}: missing field `{key}`")),
    }
}

fn optional_string(value: &Json, key: &str, ctx: &str) -> Result<Option<String>, String> {
    match value.get(key) {
        None | Some(Json::Null) => Ok(None),
        Some(Json::Str(text)) if text.trim().is_empty() => Ok(None),
        Some(Json::Str(text)) => Ok(Some(text.clone())),
        Some(_) => Err(format!("{ctx}: field `{key}` must be a string or null")),
    }
}

fn optional_u64(value: &Json, key: &str, ctx: &str) -> Result<Option<u64>, String> {
    match value.get(key) {
        None | Some(Json::Null) => Ok(None),
        Some(Json::Num(number)) => {
            if !number.is_finite() || *number < 1.0 || number.fract() != 0.0 {
                return Err(format!("{ctx}: field `{key}` must be a positive integer"));
            }
            Ok(Some(*number as u64))
        }
        Some(_) => Err(format!("{ctx}: field `{key}` must be an integer or null")),
    }
}

fn optional_bool(value: &Json, key: &str, default: bool, ctx: &str) -> Result<bool, String> {
    match value.get(key) {
        None | Some(Json::Null) => Ok(default),
        Some(Json::Bool(flag)) => Ok(*flag),
        Some(_) => Err(format!("{ctx}: field `{key}` must be a boolean")),
    }
}

fn parse_urls(value: &Json, ctx: &str) -> Result<BTreeMap<String, Option<String>>, String> {
    let raw = value
        .get("url")
        .ok_or_else(|| format!("{ctx}: missing field `url`"))?;
    let mut urls = BTreeMap::new();
    match raw {
        Json::Null => {}
        Json::Obj(fields) => {
            for (platform, entry) in fields {
                if platform.trim().is_empty() {
                    return Err(format!("{ctx}: url platform name must not be empty"));
                }
                match entry {
                    Json::Null => {
                        urls.insert(platform.clone(), None);
                    }
                    Json::Str(url) if !url.trim().is_empty() => {
                        if !(url.starts_with("https://") || url.starts_with("http://")) {
                            return Err(format!(
                                "{ctx}: url for platform {platform} must be http(s): {url:?}"
                            ));
                        }
                        urls.insert(platform.clone(), Some(url.clone()));
                    }
                    Json::Str(_) => {
                        return Err(format!(
                            "{ctx}: url for platform {platform} must not be empty"
                        ));
                    }
                    _ => {
                        return Err(format!(
                            "{ctx}: url for platform {platform} must be a string or null"
                        ));
                    }
                }
            }
        }
        _ => return Err(format!("{ctx}: field `url` must be an object or null")),
    }
    Ok(urls)
}

fn parse_component_name(value: &str, ctx: &str) -> Result<Component, String> {
    match value {
        "pipeline" | "full-pipeline" => Ok(Component::Pipeline),
        "alpha-bleed" => Ok(Component::AlphaBleed),
        "ffmpeg" => Ok(Component::Ffmpeg),
        "engine" => Ok(Component::Engine),
        "hd-express" => Ok(Component::HdExpress),
        "videos" => Ok(Component::Videos),
        other => Err(format!("{ctx}: unknown component {other:?}")),
    }
}

pub fn parse_pipeline_components(text: &str) -> Result<PipelineManifest, String> {
    let file = "pipeline_components.json";
    let root = json::parse(text).map_err(|e| format!("{file}: {e}"))?;
    root.fields().map_err(|e| format!("{file}: {e}"))?;
    let schema = root
        .num_field("schema")
        .ok_or_else(|| format!("{file}: missing field `schema`"))?;
    if !schema.is_finite() || schema < 0.0 || schema.fract() != 0.0 {
        return Err(format!("{file}: schema must be an integer"));
    }
    let schema = schema as u32;
    if schema != PIPELINE_COMPONENTS_SCHEMA {
        return Err(format!(
            "{file}: unsupported schema {schema}, expected {PIPELINE_COMPONENTS_SCHEMA}"
        ));
    }
    let raw_entries = root
        .get("components")
        .ok_or_else(|| format!("{file}: missing field `components`"))?
        .arr()
        .map_err(|e| format!("{file}: components: {e}"))?;
    if raw_entries.is_empty() {
        return Err(format!("{file}: no components"));
    }
    let mut entries = Vec::new();
    let mut seen = BTreeSet::new();
    for (index, entry) in raw_entries.iter().enumerate() {
        entry
            .fields()
            .map_err(|e| format!("{file} components[{index}]: {e}"))?;
        let id = required_string(entry, "id", &format!("{file} components[{index}]"))?;
        if !seen.insert(id.clone()) {
            return Err(format!("{file}: duplicate component id {id}"));
        }
        let ctx = format!("{file} component {id}");
        let component =
            parse_component_name(&required_string(entry, "component", &ctx)?, &ctx)?;
        let version = optional_string(entry, "version", &ctx)?;
        let urls = parse_urls(entry, &ctx)?;
        let bytes = optional_u64(entry, "bytes", &ctx)?;
        let sha256 = match optional_string(entry, "sha256", &ctx)? {
            Some(sha) if is_sha256(&sha) => Some(sha),
            Some(sha) => {
                return Err(format!(
                    "{ctx}: invalid sha256 {sha:?} (expected 64 lowercase hex characters)"
                ));
            }
            None => None,
        };
        let license = optional_string(entry, "license", &ctx)?;
        let license_required = optional_bool(entry, "license_required", true, &ctx)?;
        let target_dir = required_string(entry, "target_dir", &ctx)?;
        if !valid_target_dir(&target_dir) {
            return Err(format!("{ctx}: invalid target_dir {target_dir:?}"));
        }
        let file_name = optional_string(entry, "file_name", &ctx)?;
        if let Some(name) = &file_name {
            if !valid_target_dir(name) {
                return Err(format!("{ctx}: invalid file_name {name:?}"));
            }
        }
        let optional = optional_bool(entry, "optional", false, &ctx)?;
        let status = match required_string(entry, "status", &ctx)?.as_str() {
            "vollstaendig" => EntryStatus::Complete,
            "unvollstaendig" => EntryStatus::Incomplete,
            other => {
                return Err(format!(
                    "{ctx}: unknown status {other:?} (expected vollstaendig or unvollstaendig)"
                ));
            }
        };
        let mut missing_fields = Vec::new();
        if version.is_none() {
            missing_fields.push("version".to_owned());
        }
        if !urls
            .values()
            .any(|url| url.as_deref().map(|u| !u.trim().is_empty()).unwrap_or(false))
        {
            missing_fields.push("url".to_owned());
        }
        if bytes.is_none() {
            missing_fields.push("bytes".to_owned());
        }
        if sha256.is_none() {
            missing_fields.push("sha256".to_owned());
        }
        if license_required && license.is_none() {
            missing_fields.push("license".to_owned());
        }
        if status == EntryStatus::Complete && !missing_fields.is_empty() {
            return Err(format!(
                "{ctx}: status vollstaendig but missing fields: {}",
                missing_fields.join(", ")
            ));
        }
        entries.push(PipelineEntry {
            id,
            component,
            version,
            urls,
            bytes,
            sha256,
            license,
            license_required,
            target_dir,
            file_name,
            optional,
            status,
            missing_fields,
        });
    }
    Ok(PipelineManifest { schema, entries })
}

pub fn load_pipeline_components_file(path: &Path) -> Result<PipelineManifest, String> {
    let text = fs::read_to_string(path)
        .map_err(|e| format!("pipeline_components.json: cannot read {}: {e}", path.display()))?;
    parse_pipeline_components(&text)
}

/// Turns the manifest entries for a feature into the existing `ComponentSpec`
/// list. Incomplete entries never become installable specs; mandatory ones
/// abort with their missing fields.
pub fn feature_specs(
    manifest: &PipelineManifest,
    feature: Feature,
    platform: &str,
    base_specs: &[ComponentSpec],
) -> Result<Vec<ComponentSpec>, String> {
    let needed = feature.needs();
    let mut specs = Vec::new();
    for spec in base_specs {
        if needed.contains(&spec.component) {
            specs.push(spec.clone());
        }
    }
    for entry in &manifest.entries {
        if !needed.contains(&entry.component) || entry.optional {
            continue;
        }
        if entry.status != EntryStatus::Complete {
            let missing = if entry.missing_fields.is_empty() {
                "status".to_owned()
            } else {
                entry.missing_fields.join(", ")
            };
            return Err(format!(
                "component {} is marked unvollstaendig (missing: {missing}); refusing to install",
                entry.id
            ));
        }
        specs.push(entry.to_spec(platform)?);
    }
    Ok(specs)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn temp_dir(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("comi-hd-comp-{tag}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        dir
    }

    fn sha(data: &[u8]) -> String {
        static COUNTER: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
        let seq = COUNTER.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        let path = std::env::temp_dir().join(format!(
            "comi-hd-comp-sha-{}-{}-{}",
            std::process::id(),
            seq,
            data.len()
        ));
        std::fs::write(&path, data).unwrap();
        let out = sha256_file(&path).unwrap();
        let _ = std::fs::remove_file(&path);
        out
    }

    fn spec(component: Component, payload: &[u8]) -> ComponentSpec {
        ComponentSpec {
            component,
            version: "1.0".to_owned(),
            file_name: format!("{}.bin", component.id()),
            url: format!("https://example.invalid/{}.bin", component.id()),
            size: payload.len() as u64,
            sha256: sha(payload),
            entry_id: String::new(),
            target_dir: String::new(),
        }
    }

    fn fetch_payloads(payloads: &BTreeMap<Component, Vec<u8>>) -> impl FnMut(&ComponentSpec, &Path) -> Result<(), String> + '_ {
        let mut calls = 0;
        move |spec: &ComponentSpec, target: &Path| {
            calls += 1;
            let _ = calls;
            let data = payloads
                .get(&spec.component)
                .ok_or_else(|| format!("no payload for {}", spec.component.id()))?;
            std::fs::write(target, data).map_err(|e| format!("write failed: {e}"))
        }
    }

    #[test]
    fn only_needed_component_is_fetched_and_second_call_fetches_nothing() {
        let dir = temp_dir("need");
        let cache = dir.join("cache");
        let engine = vec![1u8; 16];
        let ffmpeg = vec![2u8; 24];
        let hd = vec![3u8; 12];
        let specs = vec![
            spec(Component::Engine, &engine),
            spec(Component::Ffmpeg, &ffmpeg),
            spec(Component::HdExpress, &hd),
        ];
        let payloads: BTreeMap<Component, Vec<u8>> = [
            (Component::Engine, engine.clone()),
            (Component::Ffmpeg, ffmpeg.clone()),
            (Component::HdExpress, hd.clone()),
        ]
        .into_iter()
        .collect();

        let mut fetcher = fetch_payloads(&payloads);
        let first = ensure_feature(&cache, Feature::MusicFfmpeg, &specs, &mut fetcher).unwrap();
        assert_eq!(first.downloaded, vec![Component::Ffmpeg]);
        assert!(first.skipped.is_empty());
        assert_eq!(first.bytes_on_disk, ffmpeg.len() as u64);
        assert!(component_path(&cache, &specs[1]).is_file());
        assert!(!component_path(&cache, &specs[0]).exists());
        assert!(!component_path(&cache, &specs[2]).exists());

        let second = ensure_feature(&cache, Feature::MusicFfmpeg, &specs, &mut fetcher).unwrap();
        assert!(second.downloaded.is_empty());
        assert_eq!(second.skipped, vec![Component::Ffmpeg]);

        let express = ensure_feature(&cache, Feature::ExpressHd, &specs, &mut fetcher).unwrap();
        assert_eq!(
            express.downloaded,
            vec![Component::Engine, Component::HdExpress]
        );
        assert!(express.skipped.is_empty());
        let report = status_report(&cache, &specs);
        assert_eq!(report["engine"], "present");
        assert_eq!(report["hd-express"], "present");
        assert_eq!(report["ffmpeg"], "present");
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn manipulated_file_is_corrupt_and_reloaded() {
        let dir = temp_dir("corrupt");
        let cache = dir.join("cache");
        let payload = vec![9u8; 32];
        let specs = vec![spec(Component::Ffmpeg, &payload)];
        let payloads: BTreeMap<Component, Vec<u8>> =
            [(Component::Ffmpeg, payload.clone())].into_iter().collect();
        let mut fetcher = fetch_payloads(&payloads);
        ensure_feature(&cache, Feature::MusicFfmpeg, &specs, &mut fetcher).unwrap();

        // tamper with same length
        let path = component_path(&cache, &specs[0]);
        let mut bad = payload.clone();
        bad[0] ^= 0xff;
        std::fs::write(&path, bad).unwrap();
        assert!(matches!(status(&cache, &specs[0]), Status::Corrupt(_)));

        let outcome = ensure_feature(&cache, Feature::MusicFfmpeg, &specs, &mut fetcher).unwrap();
        assert_eq!(outcome.downloaded, vec![Component::Ffmpeg]);
        assert_eq!(std::fs::read(&path).unwrap(), payload);
        assert_eq!(status(&cache, &specs[0]), Status::Present);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn offline_works_with_cache_and_reports_need_without() {
        let dir = temp_dir("offline");
        let cache = dir.join("cache");
        let payload = vec![5u8; 20];
        let specs = vec![spec(Component::Ffmpeg, &payload)];
        let payloads: BTreeMap<Component, Vec<u8>> =
            [(Component::Ffmpeg, payload.clone())].into_iter().collect();
        let mut online = fetch_payloads(&payloads);

        // no component, no network -> clear message with component and feature
        let mut offline = |_spec: &ComponentSpec, _target: &Path| -> Result<(), String> {
            Err("offline".to_owned())
        };
        let err = ensure_feature(&cache, Feature::MusicFfmpeg, &specs, &mut offline).unwrap_err();
        assert!(err.contains("ffmpeg"), "{err}");
        assert!(err.contains("music-ffmpeg"), "{err}");
        assert!(err.contains("offline"), "{err}");

        // fill cache, then go offline -> works
        ensure_feature(&cache, Feature::MusicFfmpeg, &specs, &mut online).unwrap();
        let ok = ensure_feature(&cache, Feature::MusicFfmpeg, &specs, &mut offline).unwrap();
        assert!(ok.downloaded.is_empty());
        assert_eq!(ok.skipped, vec![Component::Ffmpeg]);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn outdated_version_is_detected_and_replaced() {
        let dir = temp_dir("outdated");
        let cache = dir.join("cache");
        let old = vec![1u8; 10];
        let new = vec![2u8; 10];
        let old_spec = spec(Component::Ffmpeg, &old);
        let mut new_spec = spec(Component::Ffmpeg, &new);
        new_spec.version = "2.0".to_owned();
        let payloads_old: BTreeMap<Component, Vec<u8>> =
            [(Component::Ffmpeg, old.clone())].into_iter().collect();
        let mut fetcher_old = fetch_payloads(&payloads_old);
        ensure_feature(&cache, Feature::MusicFfmpeg, &[old_spec.clone()], &mut fetcher_old).unwrap();
        let payloads: BTreeMap<Component, Vec<u8>> =
            [(Component::Ffmpeg, new.clone())].into_iter().collect();
        let mut fetcher = fetch_payloads(&payloads);
        assert_eq!(
            status(&cache, &new_spec),
            Status::Outdated { have: "1.0".to_owned() }
        );
        let outcome = ensure_feature(&cache, Feature::MusicFfmpeg, &[new_spec.clone()], &mut fetcher).unwrap();
        assert_eq!(outcome.downloaded, vec![Component::Ffmpeg]);
        assert_eq!(status(&cache, &new_spec), Status::Present);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn repair_features_music_only_needs_only_ffmpeg_spec() {
        let dir = temp_dir("repair-one");
        let cache = dir.join("cache");
        let payload = vec![7u8; 24];
        let specs = vec![spec(Component::Ffmpeg, &payload)];
        let payloads: BTreeMap<Component, Vec<u8>> =
            [(Component::Ffmpeg, payload.clone())].into_iter().collect();
        let mut fetcher = fetch_payloads(&payloads);

        let report =
            repair_features(&cache, &[Feature::MusicFfmpeg], &specs, &mut fetcher).unwrap();
        assert_eq!(report.repaired, vec![Component::Ffmpeg]);
        assert!(report.skipped.is_empty());
        assert_eq!(report.bytes_on_disk, payload.len() as u64);

        let err = repair_all(&cache, &specs, &mut fetcher).unwrap_err();
        assert!(err.contains("no spec for component engine"), "{err}");
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn repair_features_sorts_dedupes_and_skips_present_components() {
        let dir = temp_dir("repair-sort");
        let cache = dir.join("cache");
        let engine = vec![1u8; 16];
        let hd = vec![3u8; 12];
        let specs = vec![
            spec(Component::HdExpress, &hd),
            spec(Component::Engine, &engine),
        ];
        let payloads: BTreeMap<Component, Vec<u8>> = [
            (Component::Engine, engine.clone()),
            (Component::HdExpress, hd.clone()),
        ]
        .into_iter()
        .collect();
        let mut fetcher = fetch_payloads(&payloads);

        let first = repair_features(
            &cache,
            &[Feature::ExpressHd, Feature::BaseEngine],
            &specs,
            &mut fetcher,
        )
        .unwrap();
        assert_eq!(
            first.repaired,
            vec![Component::Engine, Component::HdExpress]
        );
        assert!(first.skipped.is_empty());

        let second = repair_features(
            &cache,
            &[Feature::BaseEngine, Feature::ExpressHd],
            &specs,
            &mut fetcher,
        )
        .unwrap();
        assert!(second.repaired.is_empty());
        assert_eq!(second.skipped, vec![Component::Engine, Component::HdExpress]);
        assert_eq!(
            second.bytes_on_disk,
            (engine.len() + hd.len()) as u64
        );
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn launcher_folder_ships_no_python_tools_models_or_ffmpeg() {
        let root = PathBuf::from(env!("CARGO_MANIFEST_DIR"));
        let forbidden_ext = ["py", "pth", "pt", "onnx", "gguf", "exe"];
        let mut stack = vec![root.clone()];
        while let Some(dir) = stack.pop() {
            for entry in std::fs::read_dir(&dir).unwrap().flatten() {
                let path = entry.path();
                if path.file_name().and_then(|n| n.to_str()) == Some("target") {
                    continue;
                }
                if path.is_dir() {
                    stack.push(path);
                    continue;
                }
                let name = path
                    .file_name()
                    .and_then(|n| n.to_str())
                    .unwrap_or("")
                    .to_lowercase();
                let ext = path
                    .extension()
                    .and_then(|e| e.to_str())
                    .unwrap_or("")
                    .to_lowercase();
                assert!(
                    !forbidden_ext.contains(&ext.as_str()),
                    "forbidden file in launcher package: {}",
                    path.display()
                );
                assert!(
                    !name.contains("ffmpeg") && !name.contains("esrgan") && !name.contains("ncnn"),
                    "tool binary in launcher package: {}",
                    path.display()
                );
            }
        }
    }
}
