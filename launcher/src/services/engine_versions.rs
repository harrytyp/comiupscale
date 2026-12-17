//! Engine-Build-Katalog (`engine_versions.json`) und dateiweises Engine-Update.
//!
//! ## Katalogformat (`engine_versions.json`)
//!
//! ```json
//! {
//!   "schema": 1,
//!   "releases": [
//!     {
//!       "version": "v0.0.75",
//!       "tag": "v0.0.75",
//!       "date": "2026-11-25",
//!       "notes_url": "https://github.com/harrytyp/comiupscale/releases/tag/v0.0.75",
//!       "assets": {
//!         "linux": {
//!           "url": "https://example.invalid/comi-hd-linux",
//!           "size": 28332664,
//!           "sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
//!           "files": [
//!             {
//!               "path": "comi-hd",
//!               "url": "https://example.invalid/file/comi-hd",
//!               "size": 28332664,
//!               "sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
//!             }
//!           ]
//!         }
//!       }
//!     }
//!   ]
//! }
//! ```
//!
//! `schema` ist 1. Jede Version traegt `version` (`v0.0.x`), `tag` (`v<version>`),
//! ISO-Datum, Notes-URL und je Plattform ein Asset mit `url`/`size`/`sha256`.
//! Das Dateihash-Manifest liegt als `files`-Liste am Plattform-Asset: jeder
//! Eintrag nennt relativen `path`, Download-`url`, `size` und `sha256`.
//! Unbekannte Felder werden toleriert. Eine Version ohne Asset (oder ohne
//! Dateien) fuer die gewaehlte Plattform bleibt sichtbar, ist aber nicht
//! auswaehlbar. Das gleiche Manifestformat tragen eigenstaendige Manifeste
//! (`schema`, `version`, `platform`, `files`) aus Fixtures.
//!
//! Ein Update vergleicht die erwarteten Hashes mit der Installation und dem
//! Inhalt-Cache. Nur fehlende oder geaenderte Dateien werden geladen; gleiche
//! Dateien kommen aus der Installation oder dem Cache. Vor dem Schreiben wird
//! eine Datei-Sicherung angelegt, bei Fehler oder Abbruch wird der vorherige
//! Stand wiederhergestellt. Dateien ausserhalb des Manifests (`scummvm.ini`,
//! Saves, `hd/**`) werden nie angefasst.

use std::cmp::Ordering;
use std::collections::{BTreeMap, BTreeSet};
use std::fs;
use std::io::Write as _;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering as AtomicOrdering};

use super::catalog::compare_versions;
use super::download::{self, DownloadOptions};
use super::json::{self, Json};
use super::lock::Lock;
use super::manifest::{self, Asset};
use super::state::{self, StateDoc};

pub use super::catalog::CacheMode;

pub const SCHEMA: u32 = 1;
pub const CATALOG_FILE: &str = "engine_versions.json";

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EngineCatalog {
    pub schema: u32,
    pub releases: Vec<EngineRelease>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EngineRelease {
    pub version: String,
    pub tag: String,
    pub date: String,
    pub notes_url: String,
    pub assets: BTreeMap<String, EngineAsset>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EngineAsset {
    pub asset: Asset,
    pub files: Vec<EngineFile>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EngineFile {
    pub path: String,
    pub asset: Asset,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EngineFileManifest {
    pub schema: u32,
    pub version: String,
    pub platform: String,
    pub files: Vec<EngineFile>,
}

impl EngineRelease {
    pub fn asset(&self, platform: &str) -> Option<&EngineAsset> {
        self.assets.get(platform)
    }

    pub fn selectable(&self, platform: &str) -> bool {
        self.asset(platform)
            .map(|asset| !asset.files.is_empty())
            .unwrap_or(false)
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ReleaseRow<'a> {
    pub release: &'a EngineRelease,
    pub installed: bool,
    pub selected: bool,
    pub selectable: bool,
}

impl<'a> ReleaseRow<'a> {
    pub fn status_labels(&self) -> Vec<&'static str> {
        let mut labels = Vec::new();
        if self.installed {
            labels.push("installiert");
        }
        if self.selected {
            labels.push("gewählt");
        }
        if !self.selectable {
            labels.push("nicht auswählbar");
        }
        labels
    }
}

impl EngineCatalog {
    pub fn release(&self, version: &str) -> Option<&EngineRelease> {
        self.releases
            .iter()
            .find(|release| compare_versions(&release.version, version) == Ordering::Equal)
    }

    pub fn sorted_descending(&self) -> Vec<&EngineRelease> {
        let mut releases: Vec<&EngineRelease> = self.releases.iter().collect();
        releases.sort_by(|a, b| compare_versions(&b.version, &a.version));
        releases
    }
}

pub fn release_rows<'a>(
    catalog: &'a EngineCatalog,
    platform: &str,
    installed: Option<&str>,
    selected: Option<&str>,
) -> Vec<ReleaseRow<'a>> {
    catalog
        .sorted_descending()
        .into_iter()
        .map(|release| ReleaseRow {
            installed: installed
                .map(|v| compare_versions(&release.version, v) == Ordering::Equal)
                .unwrap_or(false),
            selected: selected
                .map(|v| compare_versions(&release.version, v) == Ordering::Equal)
                .unwrap_or(false),
            selectable: release.selectable(platform),
            release,
        })
        .collect()
}

fn str_field<'a>(value: &'a Json, key: &str, ctx: &str) -> Result<&'a str, String> {
    value
        .str_field(key)
        .ok_or_else(|| format!("{ctx}: missing field `{key}`"))
}

fn int_field(value: &Json, key: &str, ctx: &str) -> Result<u64, String> {
    let n = value
        .num_field(key)
        .ok_or_else(|| format!("{ctx}: missing field `{key}`"))?;
    if !n.is_finite() || n < 0.0 || n.fract() != 0.0 || n > u64::MAX as f64 {
        return Err(format!("{ctx}: field `{key}` must be a non-negative integer"));
    }
    Ok(n as u64)
}

fn valid_date(value: &str) -> bool {
    let bytes = value.as_bytes();
    if bytes.len() != 10 || bytes[4] != b'-' || bytes[7] != b'-' {
        return false;
    }
    let digits = |range: std::ops::Range<usize>| -> Option<u32> {
        let s = value.get(range)?;
        if s.bytes().all(|b| b.is_ascii_digit()) {
            s.parse().ok()
        } else {
            None
        }
    };
    let (Some(y), Some(m), Some(d)) = (digits(0..4), digits(5..7), digits(8..10)) else {
        return false;
    };
    (1900..=9999).contains(&y) && (1..=12).contains(&m) && (1..=31).contains(&d)
}

fn valid_engine_path(path: &str) -> bool {
    if path.is_empty()
        || path.starts_with('/')
        || path.starts_with('\\')
        || path.contains('\0')
        || path.contains('\\')
    {
        return false;
    }
    path.split('/').all(|part| {
        !part.is_empty() && part != "." && part != ".." && !part.contains(':')
    })
}

fn parse_file(value: &Json, ctx: &str) -> Result<EngineFile, String> {
    value.fields().map_err(|e| format!("{ctx}: {e}"))?;
    let path = str_field(value, "path", ctx)?.to_owned();
    if !valid_engine_path(&path) {
        return Err(format!("{ctx}: invalid relative path {path:?}"));
    }
    let asset = manifest::parse_asset(value, ctx)?;
    asset.validate().map_err(|e| format!("{ctx}: {e}"))?;
    Ok(EngineFile { path, asset })
}

fn parse_files(value: &Json, ctx: &str) -> Result<Vec<EngineFile>, String> {
    let entries = value
        .get("files")
        .map(|v| v.arr())
        .transpose()
        .map_err(|e| format!("{ctx}: files: {e}"))?
        .unwrap_or(&[]);
    let mut files = Vec::new();
    let mut seen = BTreeSet::new();
    for (index, entry) in entries.iter().enumerate() {
        let fctx = format!("{ctx} files[{index}]");
        let file = parse_file(entry, &fctx)?;
        if !seen.insert(file.path.clone()) {
            return Err(format!("{ctx}: duplicate file path {}", file.path));
        }
        files.push(file);
    }
    Ok(files)
}

fn parse_release(value: &Json, ctx: &str) -> Result<EngineRelease, String> {
    value.fields().map_err(|e| format!("{ctx}: {e}"))?;
    let version = str_field(value, "version", ctx)?.trim().to_owned();
    if version.is_empty() {
        return Err(format!("{ctx}: version is empty"));
    }
    let vctx = format!("{ctx} version {version}");
    let tag = str_field(value, "tag", &vctx)?.to_owned();
    let expected_tag = format!("v{}", version.trim_start_matches(['v', 'V']));
    if tag != expected_tag {
        return Err(format!(
            "{vctx}: tag {tag:?} does not match {expected_tag}"
        ));
    }
    let date = str_field(value, "date", &vctx)?.to_owned();
    if !valid_date(&date) {
        return Err(format!("{vctx}: invalid date {date:?} (expected YYYY-MM-DD)"));
    }
    let notes_url = str_field(value, "notes_url", &vctx)?.to_owned();
    if !(notes_url.starts_with("https://") || notes_url.starts_with("http://")) {
        return Err(format!("{vctx}: notes_url must be http(s)"));
    }
    let assets_value = value
        .get("assets")
        .ok_or_else(|| format!("{vctx}: missing field `assets`"))?;
    let asset_fields = assets_value
        .fields()
        .map_err(|e| format!("{vctx}: assets: {e}"))?;
    let mut assets = BTreeMap::new();
    for (platform, entry) in asset_fields {
        let pctx = format!("{vctx} platform {platform}");
        entry.fields().map_err(|e| format!("{pctx}: {e}"))?;
        if platform.trim().is_empty() {
            return Err(format!("{vctx}: empty platform name"));
        }
        let asset = manifest::parse_asset(entry, &pctx)?;
        asset.validate().map_err(|e| format!("{pctx}: {e}"))?;
        let files = parse_files(entry, &pctx)?;
        assets.insert(platform.clone(), EngineAsset { asset, files });
    }
    Ok(EngineRelease {
        version,
        tag,
        date,
        notes_url,
        assets,
    })
}

pub fn parse_catalog(text: &str) -> Result<EngineCatalog, String> {
    let root = json::parse(text).map_err(|e| format!("{CATALOG_FILE}: {e}"))?;
    root.fields().map_err(|e| format!("{CATALOG_FILE}: {e}"))?;
    let schema = root
        .num_field("schema")
        .ok_or_else(|| format!("{CATALOG_FILE}: missing field `schema`"))?;
    if !schema.is_finite() || schema < 0.0 || schema.fract() != 0.0 {
        return Err(format!("{CATALOG_FILE}: schema must be an integer"));
    }
    let schema = schema as u32;
    if schema != SCHEMA {
        return Err(format!(
            "{CATALOG_FILE}: unsupported schema {schema}, expected {SCHEMA}"
        ));
    }
    let entries = root
        .get("releases")
        .ok_or_else(|| format!("{CATALOG_FILE}: missing field `releases`"))?
        .arr()
        .map_err(|e| format!("{CATALOG_FILE}: releases: {e}"))?;
    if entries.is_empty() {
        return Err(format!("{CATALOG_FILE}: no releases"));
    }
    let mut releases = Vec::new();
    let mut seen = BTreeSet::new();
    for (index, entry) in entries.iter().enumerate() {
        let release = parse_release(entry, &format!("{CATALOG_FILE} releases[{index}]"))?;
        let key = release
            .version
            .trim_start_matches(['v', 'V'])
            .to_ascii_lowercase();
        if !seen.insert(key) {
            return Err(format!(
                "{CATALOG_FILE}: duplicate version {}",
                release.version
            ));
        }
        releases.push(release);
    }
    Ok(EngineCatalog { schema, releases })
}

pub fn parse_file_manifest(text: &str) -> Result<EngineFileManifest, String> {
    let root = json::parse(text).map_err(|e| format!("engine_manifest.json: {e}"))?;
    root.fields()
        .map_err(|e| format!("engine_manifest.json: {e}"))?;
    let schema = int_field(&root, "schema", "engine_manifest.json")? as u32;
    if schema != SCHEMA {
        return Err(format!(
            "engine_manifest.json: unsupported schema {schema}, expected {SCHEMA}"
        ));
    }
    let version = str_field(&root, "version", "engine_manifest.json")?.to_owned();
    let platform = str_field(&root, "platform", "engine_manifest.json")?.to_owned();
    let files = parse_files(&root, "engine_manifest.json")?;
    if files.is_empty() {
        return Err("engine_manifest.json: no files".to_owned());
    }
    Ok(EngineFileManifest {
        schema,
        version,
        platform,
        files,
    })
}

pub fn load_catalog_file(path: &Path) -> Result<EngineCatalog, String> {
    let text = fs::read_to_string(path)
        .map_err(|e| format!("engine catalog: cannot read {}: {e}", path.display()))?;
    parse_catalog(&text)
}

pub fn cache_file(cache_dir: &Path) -> PathBuf {
    cache_dir.join(CATALOG_FILE)
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LoadedEngineCatalog {
    pub catalog: EngineCatalog,
    pub from_cache: bool,
}

fn write_cache(cache_dir: &Path, text: &str) -> Result<(), String> {
    fs::create_dir_all(cache_dir)
        .map_err(|e| format!("engine catalog: cannot create {}: {e}", cache_dir.display()))?;
    let target = cache_file(cache_dir);
    let tmp = cache_dir.join(format!("{CATALOG_FILE}.tmp-{}", std::process::id()));
    {
        let mut file = fs::File::create(&tmp)
            .map_err(|e| format!("engine catalog: cannot create {}: {e}", tmp.display()))?;
        file.write_all(text.as_bytes())
            .map_err(|e| format!("engine catalog: cannot write {}: {e}", tmp.display()))?;
        file.sync_all()
            .map_err(|e| format!("engine catalog: cannot sync {}: {e}", tmp.display()))?;
    }
    fs::rename(&tmp, &target).map_err(|e| {
        let _ = fs::remove_file(&tmp);
        format!(
            "engine catalog: cannot rename cache to {}: {e}",
            target.display()
        )
    })
}

fn read_cache(cache_dir: &Path) -> Result<EngineCatalog, String> {
    let path = cache_file(cache_dir);
    match fs::read_to_string(&path) {
        Ok(text) => parse_catalog(&text)
            .map_err(|e| format!("engine catalog cache {}: {e}", path.display())),
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
            Err(format!(
                "engine catalog: no offline cache at {}",
                path.display()
            ))
        }
        Err(err) => Err(format!(
            "engine catalog: cannot read cache {}: {err}",
            path.display()
        )),
    }
}

/// Loads the engine catalog with a local cache. `Offline` never touches the
/// network, `PreferCache` returns a valid cache hit without calling `fetch`,
/// `Refresh` fetches and atomically replaces the cache (falling back to a valid
/// cache only when the refresh request itself fails).
pub fn load_catalog_cached(
    source_url: &str,
    cache_dir: &Path,
    fetch: &mut dyn FnMut(&str) -> Result<String, String>,
    mode: CacheMode,
) -> Result<LoadedEngineCatalog, String> {
    match mode {
        CacheMode::Offline => Ok(LoadedEngineCatalog {
            catalog: read_cache(cache_dir)?,
            from_cache: true,
        }),
        CacheMode::PreferCache => {
            if cache_file(cache_dir).is_file() {
                match read_cache(cache_dir) {
                    Ok(catalog) => {
                        return Ok(LoadedEngineCatalog {
                            catalog,
                            from_cache: true,
                        })
                    }
                    Err(cache_err) => match fetch(source_url) {
                        Ok(text) => {
                            let catalog = parse_catalog(&text)?;
                            write_cache(cache_dir, &text)?;
                            return Ok(LoadedEngineCatalog {
                                catalog,
                                from_cache: false,
                            });
                        }
                        Err(fetch_err) => return Err(format!("{cache_err}; {fetch_err}")),
                    },
                }
            }
            let text = fetch(source_url)?;
            let catalog = parse_catalog(&text)?;
            write_cache(cache_dir, &text)?;
            Ok(LoadedEngineCatalog {
                catalog,
                from_cache: false,
            })
        }
        CacheMode::Refresh => match fetch(source_url) {
            Ok(text) => {
                let catalog = parse_catalog(&text)?;
                write_cache(cache_dir, &text)?;
                Ok(LoadedEngineCatalog {
                    catalog,
                    from_cache: false,
                })
            }
            Err(fetch_err) => match read_cache(cache_dir) {
                Ok(catalog) => Ok(LoadedEngineCatalog {
                    catalog,
                    from_cache: true,
                }),
                Err(cache_err) => Err(format!("{fetch_err}; {cache_err}")),
            },
        },
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum FileSource {
    Installed,
    Cache,
    Download,
}

impl FileSource {
    pub fn id(self) -> &'static str {
        match self {
            FileSource::Installed => "installed",
            FileSource::Cache => "cache",
            FileSource::Download => "download",
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PlannedFile {
    pub path: String,
    pub asset: Asset,
    pub source: FileSource,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct UpdatePlan {
    pub version: String,
    pub platform: String,
    pub files: Vec<PlannedFile>,
    pub total_bytes: u64,
    pub download_bytes: u64,
}

impl UpdatePlan {
    pub fn downloads(&self) -> usize {
        self.files
            .iter()
            .filter(|f| f.source == FileSource::Download)
            .count()
    }

    pub fn is_up_to_date(&self) -> bool {
        self.downloads() == 0
            && self
                .files
                .iter()
                .all(|f| f.source == FileSource::Installed)
    }
}

fn cache_file_name(path: &str) -> String {
    let base = path.rsplit('/').next().unwrap_or("file");
    let safe: String = base
        .chars()
        .map(|c| {
            if c.is_ascii_alphanumeric() || matches!(c, '-' | '_' | '.') {
                c
            } else {
                '_'
            }
        })
        .collect();
    if safe.is_empty() {
        "file".to_owned()
    } else {
        safe
    }
}

pub fn file_cache_path(cache_dir: &Path, path: &str, asset: &Asset) -> PathBuf {
    cache_dir
        .join("engine")
        .join("files")
        .join(&asset.sha256)
        .join(cache_file_name(path))
}

fn verify_asset_file(path: &Path, asset: &Asset) -> Result<bool, String> {
    let meta = match fs::metadata(path) {
        Ok(meta) => meta,
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => return Ok(false),
        Err(err) => return Err(format!("engine: cannot inspect {}: {err}", path.display())),
    };
    if !meta.is_file() || meta.len() != asset.size {
        return Ok(false);
    }
    let actual = download::sha256_file(path)?;
    Ok(actual == asset.sha256)
}

/// Pure update plan: compares the manifest hashes against the installation and
/// the content-addressed cache. No network and no writes.
pub fn plan_update(
    release: &EngineRelease,
    platform: &str,
    engine_dir: &Path,
    cache_dir: &Path,
) -> Result<UpdatePlan, String> {
    let asset = release.asset(platform).ok_or_else(|| {
        format!(
            "engine version {} is not selectable for platform {platform}: no platform asset",
            release.version
        )
    })?;
    if asset.files.is_empty() {
        return Err(format!(
            "engine version {} is not selectable for platform {platform}: no file manifest",
            release.version
        ));
    }
    let mut files = Vec::new();
    let mut total_bytes = 0u64;
    let mut download_bytes = 0u64;
    for file in &asset.files {
        total_bytes = total_bytes.saturating_add(file.asset.size);
        let installed = engine_dir.join(&file.path);
        let cached = file_cache_path(cache_dir, &file.path, &file.asset);
        let source = if verify_asset_file(&installed, &file.asset)? {
            FileSource::Installed
        } else if verify_asset_file(&cached, &file.asset)? {
            FileSource::Cache
        } else {
            download_bytes = download_bytes.saturating_add(file.asset.size);
            FileSource::Download
        };
        files.push(PlannedFile {
            path: file.path.clone(),
            asset: file.asset.clone(),
            source,
        });
    }
    Ok(UpdatePlan {
        version: release.version.clone(),
        platform: platform.to_owned(),
        files,
        total_bytes,
        download_bytes,
    })
}

#[derive(Clone, Debug)]
pub struct EngineSwitchRequest {
    pub engine_dir: PathBuf,
    pub cache_dir: PathBuf,
    pub state_path: PathBuf,
    pub target_version: String,
    pub platform: String,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct EngineSwitchReport {
    pub previous_version: Option<String>,
    pub version: String,
    pub platform: String,
    pub downloaded_files: Vec<String>,
    pub installed_files: Vec<String>,
    pub cached_files: Vec<String>,
    pub download_bytes: u64,
    pub total_bytes: u64,
}

pub type Fetch<'a> = dyn FnMut(&str, &Path, u64, &str) -> Result<(), String> + 'a;

static BACKUP_COUNTER: AtomicU64 = AtomicU64::new(0);

fn temp_sibling(target: &Path, prefix: &str) -> Result<PathBuf, String> {
    let parent = target
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or_else(|| Path::new("."));
    fs::create_dir_all(parent)
        .map_err(|e| format!("engine: cannot create {}: {e}", parent.display()))?;
    Ok(parent.join(format!(
        "{prefix}-{}-{}",
        std::process::id(),
        BACKUP_COUNTER.fetch_add(1, AtomicOrdering::Relaxed)
    )))
}

struct Applied {
    rel: String,
    had_original: bool,
}

fn rollback_files(engine_dir: &Path, backup_dir: &Path, applied: &[Applied]) {
    for item in applied.iter().rev() {
        let target = engine_dir.join(&item.rel);
        if item.had_original {
            let backup = backup_dir.join(&item.rel);
            if let Some(parent) = target.parent() {
                let _ = fs::create_dir_all(parent);
            }
            let _ = fs::copy(&backup, &target);
        } else {
            let _ = fs::remove_file(&target);
        }
    }
}

fn cache_existing_file(cache_dir: &Path, rel: &str, target: &Path) -> Result<(), String> {
    if !target.is_file() {
        return Ok(());
    }
    let old_hash = download::sha256_file(target)?;
    let old_asset = Asset {
        url: String::new(),
        size: fs::metadata(target).map(|m| m.len()).unwrap_or(0),
        sha256: old_hash,
    };
    let cached = file_cache_path(cache_dir, rel, &old_asset);
    if cached.is_file() {
        return Ok(());
    }
    if let Some(parent) = cached.parent() {
        fs::create_dir_all(parent)
            .map_err(|e| format!("engine: cannot create {}: {e}", parent.display()))?;
    }
    let bytes = fs::read(target)
        .map_err(|e| format!("engine: cannot read {}: {e}", target.display()))?;
    fs::write(&cached, bytes)
        .map_err(|e| format!("engine: cannot cache old file {}: {e}", cached.display()))?;
    Ok(())
}

fn apply_file(
    engine_dir: &Path,
    backup_dir: &Path,
    rel: &str,
    source: &Path,
) -> Result<bool, String> {
    let target = engine_dir.join(rel);
    let had_original = target.exists();
    if had_original {
        let backup = backup_dir.join(rel);
        if let Some(parent) = backup.parent() {
            fs::create_dir_all(parent)
                .map_err(|e| format!("engine: cannot create {}: {e}", parent.display()))?;
        }
        fs::copy(&target, &backup).map_err(|e| {
            format!(
                "engine: cannot backup {} to {}: {e}",
                target.display(),
                backup.display()
            )
        })?;
    }
    if let Some(parent) = target.parent() {
        fs::create_dir_all(parent)
            .map_err(|e| format!("engine: cannot create {}: {e}", parent.display()))?;
    }
    let bytes = fs::read(source)
        .map_err(|e| format!("engine: cannot read staged {}: {e}", source.display()))?;
    let tmp = target.with_file_name(format!(
        "{}.tmp-{}",
        target
            .file_name()
            .and_then(|n| n.to_str())
            .unwrap_or("engine"),
        std::process::id()
    ));
    let _ = fs::remove_file(&tmp);
    if let Err(err) = fs::write(&tmp, &bytes) {
        let _ = fs::remove_file(&tmp);
        return Err(format!("engine: cannot write {}: {err}", tmp.display()));
    }
    if let Err(err) = fs::rename(&tmp, &target) {
        let _ = fs::remove_file(&tmp);
        return Err(format!(
            "engine: cannot move {} to {}: {err}",
            tmp.display(),
            target.display()
        ));
    }
    Ok(had_original)
}

pub fn switch_engine(
    req: &EngineSwitchRequest,
    catalog: &EngineCatalog,
    progress: &mut dyn FnMut(&str, u64, u64),
) -> Result<EngineSwitchReport, String> {
    let mut fetch = |url: &str, dest: &Path, size: u64, sha256: &str| -> Result<(), String> {
        download::download_to(
            url,
            dest,
            size,
            sha256,
            &DownloadOptions::default(),
            &mut |_, _| true,
        )
    };
    switch_engine_with(req, catalog, &mut fetch, progress)
}

pub fn switch_engine_with(
    req: &EngineSwitchRequest,
    catalog: &EngineCatalog,
    fetch: &mut Fetch<'_>,
    progress: &mut dyn FnMut(&str, u64, u64),
) -> Result<EngineSwitchReport, String> {
    let release = catalog
        .release(&req.target_version)
        .ok_or_else(|| format!("engine: unknown version {}", req.target_version))?
        .clone();
    if !release.selectable(&req.platform) {
        return Err(format!(
            "engine version {} is not selectable for platform {}: no platform asset or file manifest",
            release.version, req.platform
        ));
    }
    if req.engine_dir.exists() && !req.engine_dir.is_dir() {
        return Err(format!(
            "engine: target {} is not a directory",
            req.engine_dir.display()
        ));
    }

    let lock_path = req.state_path.with_extension("engine.lock");
    let _lock = Lock::acquire(&lock_path)?;
    let previous_doc = state::read_state(&req.state_path)?;
    let previous_version = previous_doc
        .as_ref()
        .map(|doc| doc.engine_version.clone())
        .filter(|v| !v.trim().is_empty());
    let plan = plan_update(&release, &req.platform, &req.engine_dir, &req.cache_dir)?;

    fs::create_dir_all(&req.engine_dir)
        .map_err(|e| format!("engine: cannot create {}: {e}", req.engine_dir.display()))?;

    progress("download", 0, plan.download_bytes);
    let mut downloaded_files = Vec::new();
    let mut installed_files = Vec::new();
    let mut cached_files = Vec::new();
    let mut sources: Vec<(String, Asset, FileSource, PathBuf)> = Vec::new();
    for (index, planned) in plan.files.iter().enumerate() {
        let cache_path = file_cache_path(&req.cache_dir, &planned.path, &planned.asset);
        match planned.source {
            FileSource::Installed => {
                installed_files.push(planned.path.clone());
                sources.push((
                    planned.path.clone(),
                    planned.asset.clone(),
                    planned.source,
                    req.engine_dir.join(&planned.path),
                ));
            }
            FileSource::Cache => {
                cached_files.push(planned.path.clone());
                sources.push((
                    planned.path.clone(),
                    planned.asset.clone(),
                    planned.source,
                    cache_path,
                ));
            }
            FileSource::Download => {
                if let Some(parent) = cache_path.parent() {
                    fs::create_dir_all(parent).map_err(|e| {
                        format!("engine: cannot create {}: {e}", parent.display())
                    })?;
                }
                progress(
                    "download",
                    index as u64,
                    plan.files.len().max(1) as u64,
                );
                fetch(
                    &planned.asset.url,
                    &cache_path,
                    planned.asset.size,
                    &planned.asset.sha256,
                )
                .map_err(|err| format!("engine file {}: {err}", planned.path))?;
                if !verify_asset_file(&cache_path, &planned.asset)? {
                    return Err(format!(
                        "engine file {}: sha256 or size mismatch after download",
                        planned.path
                    ));
                }
                downloaded_files.push(planned.path.clone());
                sources.push((
                    planned.path.clone(),
                    planned.asset.clone(),
                    planned.source,
                    cache_path,
                ));
            }
        }
    }
    progress("download", plan.download_bytes, plan.download_bytes);

    let backup_dir = temp_sibling(&req.engine_dir, ".comi-engine-backup")?;
    let _ = fs::remove_dir_all(&backup_dir);
    fs::create_dir_all(&backup_dir)
        .map_err(|e| format!("engine: cannot create {}: {e}", backup_dir.display()))?;

    progress("apply", 0, plan.total_bytes);
    let mut applied: Vec<Applied> = Vec::new();
    let apply_result = (|| -> Result<(), String> {
        for (path, asset, source, source_path) in &sources {
            if *source == FileSource::Installed {
                continue;
            }
            if !verify_asset_file(source_path, asset)? {
                return Err(format!(
                    "engine file {path}: source {} does not match manifest",
                    source_path.display()
                ));
            }
            let target = req.engine_dir.join(path);
            if let Err(err) = cache_existing_file(&req.cache_dir, path, &target) {
                return Err(err);
            }
            let had_original = apply_file(&req.engine_dir, &backup_dir, path, source_path)?;
            applied.push(Applied {
                rel: path.clone(),
                had_original,
            });
        }
        Ok(())
    })();
    if let Err(err) = apply_result {
        rollback_files(&req.engine_dir, &backup_dir, &applied);
        let _ = fs::remove_dir_all(&backup_dir);
        return Err(err);
    }
    progress("apply", plan.total_bytes, plan.total_bytes);

    let mut engine_file_hashes = BTreeMap::new();
    for planned in &plan.files {
        engine_file_hashes.insert(planned.path.clone(), planned.asset.sha256.clone());
    }
    let doc = StateDoc {
        schema: state::SCHEMA,
        launcher_version: previous_doc
            .as_ref()
            .map(|d| d.launcher_version.clone())
            .filter(|v| !v.trim().is_empty())
            .unwrap_or_else(|| env!("CARGO_PKG_VERSION").to_owned()),
        engine_version: release.version.clone(),
        engine_file_hashes,
        hd_version: previous_doc
            .as_ref()
            .map(|d| d.hd_version.clone())
            .filter(|v| !v.trim().is_empty())
            .unwrap_or_else(|| "none".to_owned()),
        hd_path: previous_doc.as_ref().and_then(|d| d.hd_path.clone()),
        components: previous_doc
            .as_ref()
            .map(|d| d.components.clone())
            .unwrap_or_default(),
        patches: previous_doc
            .as_ref()
            .map(|d| d.patches.clone())
            .unwrap_or_default(),
        official_build: previous_doc
            .as_ref()
            .map(|d| d.official_build)
            .unwrap_or(true),
        engine_channel: previous_doc
            .as_ref()
            .and_then(|d| d.engine_channel.clone()),
        language: previous_doc.as_ref().and_then(|d| d.language.clone()),
        install_dir: previous_doc.as_ref().and_then(|d| d.install_dir.clone()),
        game_dir: previous_doc.as_ref().and_then(|d| d.game_dir.clone()),
        hd_base_version: previous_doc
            .as_ref()
            .and_then(|d| d.hd_base_version.clone()),
        package_cache: previous_doc.as_ref().and_then(|d| d.package_cache.clone()),
        last_check: previous_doc.as_ref().and_then(|d| d.last_check.clone()),
    };
    if let Err(err) = state::write_state_atomic(&req.state_path, &doc) {
        rollback_files(&req.engine_dir, &backup_dir, &applied);
        let _ = fs::remove_dir_all(&backup_dir);
        return Err(err);
    }
    let _ = fs::remove_dir_all(&backup_dir);
    progress("done", plan.total_bytes, plan.total_bytes);
    Ok(EngineSwitchReport {
        previous_version,
        version: release.version.clone(),
        platform: req.platform.clone(),
        downloaded_files,
        installed_files,
        cached_files,
        download_bytes: plan.download_bytes,
        total_bytes: plan.total_bytes,
    })
}

/// Offline demo catalog for the engine screen; no network, no disk access.
pub fn demo_catalog() -> EngineCatalog {
    let entries: [(&str, &str, &[&str]); 5] = [
        ("v0.0.75", "2026-11-25", &["linux", "macos-arm64", "windows"]),
        ("v0.0.74", "2026-11-24", &["linux", "macos-arm64", "windows"]),
        ("v0.0.73", "2026-11-20", &["linux", "windows"]),
        ("v0.0.70", "2026-11-02", &["windows"]),
        ("v0.0.50", "2026-07-14", &["linux"]),
    ];
    let releases = entries
        .into_iter()
        .map(|(version, date, platforms)| {
            let mut assets = BTreeMap::new();
            for platform in platforms {
                let file_name = format!("comi-hd-{platform}");
                let files = vec![EngineFile {
                    path: file_name.clone(),
                    asset: Asset {
                        url: format!(
                            "https://github.com/harrytyp/comiupscale/releases/download/{version}/{file_name}"
                        ),
                        size: 28_332_664,
                        sha256: "0".repeat(64),
                    },
                }];
                assets.insert(
                    (*platform).to_owned(),
                    EngineAsset {
                        asset: Asset {
                            url: format!(
                                "https://github.com/harrytyp/comiupscale/releases/download/{version}/{file_name}"
                            ),
                            size: 28_332_664,
                            sha256: "0".repeat(64),
                        },
                        files,
                    },
                );
            }
            EngineRelease {
                version: (*version).to_owned(),
                tag: (*version).to_owned(),
                date: (*date).to_owned(),
                notes_url: format!(
                    "https://github.com/harrytyp/comiupscale/releases/tag/{version}"
                ),
                assets,
            }
        })
        .collect();
    EngineCatalog {
        schema: SCHEMA,
        releases,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn asset(name: &str, body: &[u8]) -> Asset {
        Asset {
            url: format!("https://example.invalid/{name}"),
            size: body.len() as u64,
            sha256: super::super::patch::sha256_hex(body),
        }
    }

    fn manifest() -> EngineFileManifest {
        EngineFileManifest {
            schema: SCHEMA,
            version: "v0.0.1".to_owned(),
            platform: "linux".to_owned(),
            files: vec![
                EngineFile {
                    path: "comi-hd".to_owned(),
                    asset: asset("comi-hd", b"binary"),
                },
                EngineFile {
                    path: "SDL2.dll".to_owned(),
                    asset: asset("SDL2.dll", b"dll"),
                },
            ],
        }
    }

    fn manifest_json(m: &EngineFileManifest) -> String {
        let files: Vec<String> = m
            .files
            .iter()
            .map(|f| {
                format!(
                    r#"{{"path":"{}","url":"{}","size":{},"sha256":"{}"}}"#,
                    f.path, f.asset.url, f.asset.size, f.asset.sha256
                )
            })
            .collect();
        format!(
            r#"{{"schema":{},"version":"{}","platform":"{}","files":[{}]}}"#,
            m.schema,
            m.version,
            m.platform,
            files.join(",")
        )
    }

    fn temp_dir(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!(
            "comi-hd-engine-versions-{tag}-{}",
            std::process::id()
        ));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).unwrap();
        dir
    }

    #[test]
    fn parses_manifest_and_rejects_bad_paths() {
        let m = manifest();
        let parsed = parse_file_manifest(&manifest_json(&m)).expect("manifest");
        assert_eq!(parsed.files.len(), 2);
        assert_eq!(parsed.files[0].path, "comi-hd");
        for bad in ["../escape", "/abs", "a/../b", "a\\b", "C:drive"] {
            let escaped = bad.replace('\\', "\\\\");
            let text = format!(
                r#"{{"schema":1,"version":"v0.0.1","platform":"linux","files":[{{"path":"{escaped}","url":"https://example.invalid/x","size":1,"sha256":"{}"}}]}}"#,
                "0".repeat(64)
            );
            assert!(parse_file_manifest(&text).is_err(), "accepted {bad:?}");
        }
    }

    #[test]
    fn missing_or_broken_catalog_file_returns_error() {
        let dir = temp_dir("broken");
        let missing = dir.join("missing.json");
        assert!(load_catalog_file(&missing)
            .unwrap_err()
            .contains("cannot read"));
        let broken = dir.join("broken.json");
        fs::write(&broken, "{not json").unwrap();
        assert!(load_catalog_file(&broken)
            .unwrap_err()
            .contains(CATALOG_FILE));
        let wrong = dir.join("schema.json");
        fs::write(&wrong, r#"{"schema":2,"releases":[]}"#).unwrap();
        assert!(load_catalog_file(&wrong).unwrap_err().contains("schema"));
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn cache_offline_and_prefer_cache_do_not_fetch_on_hit() {
        let dir = temp_dir("cache");
        let cache = dir.join("cache");
        let text = r#"{"schema":1,"releases":[{"version":"v0.0.1","tag":"v0.0.1","date":"2026-11-25","notes_url":"https://example.invalid/v0.0.1","assets":{}}]}"#;
        let mut calls = 0usize;
        let loaded = load_catalog_cached(
            "https://example.invalid/engine_versions.json",
            &cache,
            &mut |_| {
                calls += 1;
                Ok(text.to_owned())
            },
            CacheMode::PreferCache,
        )
        .expect("fetch");
        assert_eq!(calls, 1);
        assert!(!loaded.from_cache);
        let hit = load_catalog_cached(
            "https://example.invalid/engine_versions.json",
            &cache,
            &mut |_| {
                calls += 1;
                Err("network unavailable".to_owned())
            },
            CacheMode::PreferCache,
        )
        .expect("cache hit");
        assert!(hit.from_cache);
        assert_eq!(calls, 1);
        let offline = load_catalog_cached(
            "https://example.invalid/engine_versions.json",
            &cache,
            &mut |_| panic!("offline must not fetch"),
            CacheMode::Offline,
        )
        .expect("offline");
        assert_eq!(offline.catalog.releases.len(), 1);
        let empty = dir.join("empty");
        assert!(load_catalog_cached(
            "https://example.invalid/engine_versions.json",
            &empty,
            &mut |_| panic!("offline must not fetch"),
            CacheMode::Offline,
        )
        .unwrap_err()
        .contains("offline cache"));
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn demo_catalog_marks_installed_selected_and_unavailable() {
        let catalog = demo_catalog();
        let rows = release_rows(&catalog, "linux", Some("v0.0.75"), Some("v0.0.74"));
        assert!(rows.len() >= 4);
        assert!(rows.iter().any(|r| r.installed && r.release.version == "v0.0.75"));
        assert!(rows.iter().any(|r| r.selected && r.release.version == "v0.0.74"));
        let unavailable = rows
            .iter()
            .find(|r| r.release.version == "v0.0.70")
            .expect("v0.0.70 visible");
        assert!(!unavailable.selectable);
        assert!(unavailable.status_labels().contains(&"nicht auswählbar"));
        assert!(rows.iter().all(|r| !r.release.date.is_empty()));
        assert!(rows.iter().all(|r| r.release.notes_url.starts_with("https://")));
    }
}
