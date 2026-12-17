//! HD-Versionskatalog, Rezepte und Versionswechsel.
//!
//! ## Katalogformat (`hd_versions.json`)
//!
//! ```json
//! {
//!   "schema": 1,
//!   "versions": [
//!     {
//!       "version": "1.0.11",
//!       "tag": "hd_assets_v1.0.11",
//!       "date": "2026-12-10",
//!       "notes_url": "https://github.com/harrytyp/comiupscale/releases/tag/hd_assets_v1.0.11",
//!       "components": ["backgrounds", "objects", "costumes", "fonts"],
//!       "size": 4822034,
//!       "complete": true,
//!       "recipe": [
//!         {
//!           "id": "hd_assets_v1.0.11",
//!           "kind": "patch",
//!           "patch_from": "1.0.10",
//!           "package_version": "1.0.11",
//!           "filename": "hd_patch_v1.0.11.zip",
//!           "url": "https://example.invalid/hd_patch_v1.0.11.zip",
//!           "size": 4822034,
//!           "sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
//!         }
//!       ],
//!       "assets": [
//!         {
//!           "filename": "hd_patch_v1.0.11.zip",
//!           "url": "https://example.invalid/hd_patch_v1.0.11.zip",
//!           "size": 4822034,
//!           "sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
//!           "components": ["backgrounds", "objects"],
//!           "usage": "recipe",
//!           "optional": false
//!         }
//!       ]
//!     }
//!   ]
//! }
//! ```
//!
//! `schema` ist 1. Jede Version hat `tag` (`hd_assets_v<version>`), ISO-Datum,
//! Notes-URL, Bausteine, Anzeigegroesse, `complete`, ein geordnetes Rezept und
//! optionale `assets` (Einzelassets des Releases). Ein Rezept ist die
//! vollstaendige Paketkette der Version (Basis zuerst, dann Patches).
//! `package_version` ist optional und wird sonst aus `id` abgeleitet.
//! `complete: false` markiert Versionen mit unvollstaendigen Assets: sie werden
//! angezeigt, sind aber nicht auswaehlbar. Fehlt `assets` in einem aelteren
//! Katalog, wird eine leere Liste gelesen. Jeder Asset-Eintrag traegt
//! `filename`, `url`, `size`, `sha256`, `components` (Bausteine), `usage`
//! (`recipe` oder `optional`) und `optional` (nicht fuer das Rezept noetig).
//! Unbekannte Felder werden toleriert.

use std::cmp::Ordering;
use std::fs;
use std::io::Write as _;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering as AtomicOrdering};

use super::archive::{self, Limits};
use super::download::{self, sha256_file, DownloadOptions};
use super::json::{self, Json};
use super::lock::Lock;
use super::manifest::{is_sha256, Asset, PackageKind};
use super::packcheck::{self, ManifestOptions};
use super::patch::{self, PatchEntry};
use super::state::{self, StateDoc};

pub const SCHEMA: u32 = 1;
pub const CATALOG_FILE: &str = "hd_versions.json";

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Catalog {
    pub schema: u32,
    pub versions: Vec<CatalogVersion>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CatalogVersion {
    pub version: String,
    pub tag: String,
    pub date: String,
    pub notes_url: String,
    pub components: Vec<String>,
    pub size: u64,
    pub complete: bool,
    pub recipe: Vec<RecipePackage>,
    pub assets: Vec<CatalogAsset>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CatalogAsset {
    pub filename: String,
    pub url: String,
    pub size: u64,
    pub sha256: String,
    pub components: Vec<String>,
    pub usage: String,
    pub optional: bool,
}

impl CatalogVersion {
    /// A version is selectable only when its recipe is complete and has a base.
    pub fn selectable(&self) -> bool {
        self.complete
            && !self.recipe.is_empty()
            && self.recipe.iter().any(|p| p.kind == PackageKind::Base)
    }

    pub fn recipe_size(&self) -> u64 {
        self.recipe.iter().map(|p| p.asset.size).sum()
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RecipePackage {
    pub id: String,
    pub kind: PackageKind,
    pub patch_from: Option<String>,
    pub version: String,
    pub filename: String,
    pub asset: Asset,
}

impl RecipePackage {
    pub fn entry(&self) -> PatchEntry {
        PatchEntry {
            version: self.id.clone(),
            filename: self.filename.clone(),
            url: self.asset.url.clone(),
            size: self.asset.size,
            sha256: self.asset.sha256.clone(),
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum DeltaKind {
    Fresh,
    Update,
    Downgrade,
    UpToDate,
}

impl DeltaKind {
    pub fn id(self) -> &'static str {
        match self {
            DeltaKind::Fresh => "fresh",
            DeltaKind::Update => "update",
            DeltaKind::Downgrade => "downgrade",
            DeltaKind::UpToDate => "up-to-date",
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PlannedPackage {
    pub package: RecipePackage,
    pub cached: bool,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct DeltaPlan {
    pub target_version: String,
    pub kind: DeltaKind,
    pub packages: Vec<PlannedPackage>,
    pub total_bytes: u64,
    pub download_bytes: u64,
    pub reset_marker: bool,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct VersionRow<'a> {
    pub version: &'a CatalogVersion,
    pub installed: bool,
    pub selected: bool,
    pub selectable: bool,
}

impl<'a> VersionRow<'a> {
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

pub fn version_rows<'a>(
    catalog: &'a Catalog,
    installed: Option<&str>,
    selected: Option<&str>,
) -> Vec<VersionRow<'a>> {
    catalog
        .sorted_descending()
        .into_iter()
        .map(|version| VersionRow {
            installed: installed == Some(version.version.as_str()),
            selected: selected == Some(version.version.as_str()),
            selectable: version.selectable(),
            version,
        })
        .collect()
}

impl Catalog {
    pub fn version(&self, version: &str) -> Option<&CatalogVersion> {
        self.versions.iter().find(|v| v.version == version)
    }

    pub fn sorted_descending(&self) -> Vec<&CatalogVersion> {
        let mut versions: Vec<&CatalogVersion> = self.versions.iter().collect();
        versions.sort_by(|a, b| compare_versions(&b.version, &a.version));
        versions
    }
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

fn str_field<'a>(value: &'a Json, key: &str, ctx: &str) -> Result<&'a str, String> {
    value
        .str_field(key)
        .ok_or_else(|| format!("{ctx}: missing field `{key}`"))
}

fn str_list(value: &Json, key: &str, ctx: &str) -> Result<Vec<String>, String> {
    let items = value
        .get(key)
        .ok_or_else(|| format!("{ctx}: missing field `{key}`"))?
        .arr()
        .map_err(|e| format!("{ctx}: {key}: {e}"))?;
    let mut out = Vec::new();
    for item in items {
        let Json::Str(s) = item else {
            return Err(format!("{ctx}: {key} must contain strings"));
        };
        if s.trim().is_empty() {
            return Err(format!("{ctx}: {key} contains an empty value"));
        }
        out.push(s.clone());
    }
    Ok(out)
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

fn derive_version(id: &str) -> String {
    for token in id.split(|c: char| !(c.is_ascii_digit() || c == '.' || c == 'v' || c == 'V')) {
        let candidate = token.trim_start_matches(['v', 'V']);
        if candidate.contains('.')
            && candidate
                .split('.')
                .all(|part| !part.is_empty() && part.chars().all(|c| c.is_ascii_digit()))
        {
            return candidate.to_owned();
        }
    }
    id.to_owned()
}

fn version_parts(value: &str) -> Option<Vec<u64>> {
    let v = value.trim().trim_start_matches(['v', 'V']);
    if v.is_empty() || !v.contains('.') {
        return None;
    }
    let mut parts = Vec::new();
    for part in v.split('.') {
        if part.is_empty() || !part.bytes().all(|b| b.is_ascii_digit()) {
            return None;
        }
        parts.push(part.parse::<u64>().ok()?);
    }
    Some(parts)
}

pub fn compare_versions(a: &str, b: &str) -> Ordering {
    match (version_parts(a), version_parts(b)) {
        (Some(mut pa), Some(mut pb)) => {
            let len = pa.len().max(pb.len());
            pa.resize(len, 0);
            pb.resize(len, 0);
            pa.cmp(&pb)
        }
        _ => a.cmp(b),
    }
}

fn valid_filename(name: &str) -> bool {
    !name.is_empty()
        && name != "."
        && name != ".."
        && !name.contains('/')
        && !name.contains('\\')
        && !name.contains('\0')
}

fn parse_recipe_package(value: &Json, ctx: &str) -> Result<RecipePackage, String> {
    value.fields().map_err(|e| format!("{ctx}: {e}"))?;
    let id = str_field(value, "id", ctx)?.to_owned();
    if id.trim().is_empty() {
        return Err(format!("{ctx}: package id is empty"));
    }
    let kind_text = str_field(value, "kind", ctx)?;
    let kind = match kind_text {
        "base" => PackageKind::Base,
        "patch" => PackageKind::Patch,
        other => return Err(format!("{ctx}: unknown kind {other:?}")),
    };
    let patch_from = match value.get("patch_from") {
        None | Some(Json::Null) => None,
        Some(Json::Str(s)) if !s.trim().is_empty() => Some(s.clone()),
        Some(_) => return Err(format!("{ctx}: patch_from must be a non-empty string or null")),
    };
    if kind == PackageKind::Patch && patch_from.is_none() {
        return Err(format!("{ctx}: patch needs patch_from"));
    }
    let filename = str_field(value, "filename", ctx)?.to_owned();
    if !valid_filename(&filename) {
        return Err(format!("{ctx}: invalid filename {filename:?}"));
    }
    let url = str_field(value, "url", ctx)?.to_owned();
    let size = int_field(value, "size", ctx)?;
    let sha256 = str_field(value, "sha256", ctx)?.to_ascii_lowercase();
    let asset = Asset { url, size, sha256 };
    asset.validate().map_err(|e| format!("{ctx}: {e}"))?;
    let version = match value.get("package_version") {
        Some(Json::Str(s)) if !s.trim().is_empty() => s.trim_start_matches(['v', 'V']).to_owned(),
        Some(Json::Null) | None => derive_version(&id),
        Some(_) => return Err(format!("{ctx}: package_version must be a string or null")),
    };
    Ok(RecipePackage {
        id,
        kind,
        patch_from,
        version,
        filename,
        asset,
    })
}

fn parse_catalog_asset(value: &Json, ctx: &str) -> Result<CatalogAsset, String> {
    value.fields().map_err(|e| format!("{ctx}: {e}"))?;
    let filename = str_field(value, "filename", ctx)?.to_owned();
    if !valid_filename(&filename) {
        return Err(format!("{ctx}: invalid filename {filename:?}"));
    }
    let url = str_field(value, "url", ctx)?.to_owned();
    if !(url.starts_with("https://") || url.starts_with("http://")) {
        return Err(format!("{ctx}: url must be http(s)"));
    }
    let size = int_field(value, "size", ctx)?;
    if size == 0 {
        return Err(format!("{ctx}: size must be greater than 0"));
    }
    let sha256 = str_field(value, "sha256", ctx)?.to_ascii_lowercase();
    if !is_sha256(&sha256) {
        return Err(format!("{ctx}: invalid sha256 {sha256:?}"));
    }
    let components = str_list(value, "components", ctx)?;
    let usage = str_field(value, "usage", ctx)?.to_owned();
    if usage != "recipe" && usage != "optional" {
        return Err(format!("{ctx}: unknown usage {usage:?}"));
    }
    let optional = match value.get("optional") {
        Some(Json::Bool(flag)) => *flag,
        Some(_) => return Err(format!("{ctx}: field `optional` must be a boolean")),
        None => return Err(format!("{ctx}: missing boolean field `optional`")),
    };
    Ok(CatalogAsset {
        filename,
        url,
        size,
        sha256,
        components,
        usage,
        optional,
    })
}

fn parse_version(value: &Json, ctx: &str) -> Result<CatalogVersion, String> {
    value.fields().map_err(|e| format!("{ctx}: {e}"))?;
    let version = str_field(value, "version", ctx)?
        .trim()
        .trim_start_matches(['v', 'V'])
        .to_owned();
    if version.is_empty() || version_parts(&version).is_none() {
        return Err(format!("{ctx}: invalid version {version:?}"));
    }
    let vctx = format!("{ctx} version {version}");
    let tag = str_field(value, "tag", &vctx)?.to_owned();
    if tag != format!("hd_assets_v{version}") {
        return Err(format!(
            "{vctx}: tag {tag:?} does not match hd_assets_v{version}"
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
    let components = str_list(value, "components", &vctx)?;
    if components.is_empty() {
        return Err(format!("{vctx}: components must not be empty"));
    }
    let size = int_field(value, "size", &vctx)?;
    if size == 0 {
        return Err(format!("{vctx}: size must be greater than 0"));
    }
    let complete = match value.get("complete") {
        Some(Json::Bool(b)) => *b,
        _ => return Err(format!("{vctx}: missing boolean field `complete`")),
    };
    let recipe_json = value
        .get("recipe")
        .ok_or_else(|| format!("{vctx}: missing field `recipe`"))?
        .arr()
        .map_err(|e| format!("{vctx}: recipe: {e}"))?;
    let mut recipe = Vec::new();
    for (index, item) in recipe_json.iter().enumerate() {
        recipe.push(parse_recipe_package(
            item,
            &format!("{vctx} recipe[{index}]"),
        )?);
    }
    if complete {
        if recipe.is_empty() {
            return Err(format!("{vctx}: complete version has an empty recipe"));
        }
        if recipe.iter().filter(|p| p.kind == PackageKind::Base).count() != 1 {
            return Err(format!("{vctx}: complete recipe needs exactly one base package"));
        }
        if recipe[0].kind != PackageKind::Base {
            return Err(format!("{vctx}: recipe must start with the base package"));
        }
        for pair in recipe.windows(2) {
            if pair[1].kind == PackageKind::Patch {
                let target = version_parts(&pair[1].version);
                let from = pair[1]
                    .patch_from
                    .as_deref()
                    .and_then(version_parts);
                if let (Some(t), Some(f)) = (target, from) {
                    if t <= f {
                        return Err(format!(
                            "{vctx}: patch {} goes from {} to {}",
                            pair[1].id, pair[1].patch_from.as_deref().unwrap_or("?"), pair[1].version
                        ));
                    }
                }
            }
        }
    }
    let assets = match value.get("assets") {
        None | Some(Json::Null) => Vec::new(),
        Some(Json::Arr(items)) => {
            let mut assets = Vec::new();
            for (index, item) in items.iter().enumerate() {
                assets.push(parse_catalog_asset(
                    item,
                    &format!("{vctx} assets[{index}]"),
                )?);
            }
            assets
        }
        Some(_) => return Err(format!("{vctx}: assets must be a JSON array")),
    };
    Ok(CatalogVersion {
        version,
        tag,
        date,
        notes_url,
        components,
        size,
        complete,
        recipe,
        assets,
    })
}

pub fn parse_catalog(text: &str) -> Result<Catalog, String> {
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
        .get("versions")
        .ok_or_else(|| format!("{CATALOG_FILE}: missing field `versions`"))?
        .arr()
        .map_err(|e| format!("{CATALOG_FILE}: versions: {e}"))?;
    if entries.is_empty() {
        return Err(format!("{CATALOG_FILE}: no versions"));
    }
    let mut versions = Vec::new();
    let mut seen = std::collections::BTreeSet::new();
    for (index, entry) in entries.iter().enumerate() {
        let parsed = parse_version(entry, &format!("{CATALOG_FILE} versions[{index}]"))?;
        if !seen.insert(parsed.version.clone()) {
            return Err(format!(
                "{CATALOG_FILE}: duplicate version {}",
                parsed.version
            ));
        }
        versions.push(parsed);
    }
    Ok(Catalog { schema, versions })
}

pub fn load_catalog_file(path: &Path) -> Result<Catalog, String> {
    let text = fs::read_to_string(path)
        .map_err(|e| format!("catalog: cannot read {}: {e}", path.display()))?;
    parse_catalog(&text)
}

pub fn cache_file(cache_dir: &Path) -> PathBuf {
    cache_dir.join(CATALOG_FILE)
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CacheMode {
    Offline,
    PreferCache,
    Refresh,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LoadedCatalog {
    pub catalog: Catalog,
    pub from_cache: bool,
}

fn write_cache(cache_dir: &Path, text: &str) -> Result<(), String> {
    fs::create_dir_all(cache_dir)
        .map_err(|e| format!("catalog: cannot create {}: {e}", cache_dir.display()))?;
    let target = cache_file(cache_dir);
    let tmp = cache_dir.join(format!(
        "{CATALOG_FILE}.tmp-{}",
        std::process::id()
    ));
    {
        let mut file = fs::File::create(&tmp)
            .map_err(|e| format!("catalog: cannot create {}: {e}", tmp.display()))?;
        file.write_all(text.as_bytes())
            .map_err(|e| format!("catalog: cannot write {}: {e}", tmp.display()))?;
        file.sync_all()
            .map_err(|e| format!("catalog: cannot sync {}: {e}", tmp.display()))?;
    }
    fs::rename(&tmp, &target).map_err(|e| {
        let _ = fs::remove_file(&tmp);
        format!("catalog: cannot rename cache to {}: {e}", target.display())
    })
}

fn read_cache(cache_dir: &Path) -> Result<Catalog, String> {
    let path = cache_file(cache_dir);
    match fs::read_to_string(&path) {
        Ok(text) => parse_catalog(&text).map_err(|e| format!("catalog cache {}: {e}", path.display())),
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
            Err(format!("catalog: no offline cache at {}", path.display()))
        }
        Err(err) => Err(format!("catalog: cannot read cache {}: {err}", path.display())),
    }
}

/// Loads the catalog with a local cache. `Offline` never touches the network,
/// `PreferCache` returns a valid cache hit without calling `fetch`, and
/// `Refresh` fetches and atomically replaces the cache (falling back to a valid
/// cache only when the refresh request itself fails).
pub fn load_catalog_cached(
    source_url: &str,
    cache_dir: &Path,
    fetch: &mut dyn FnMut(&str) -> Result<String, String>,
    mode: CacheMode,
) -> Result<LoadedCatalog, String> {
    match mode {
        CacheMode::Offline => Ok(LoadedCatalog {
            catalog: read_cache(cache_dir)?,
            from_cache: true,
        }),
        CacheMode::PreferCache => {
            if cache_file(cache_dir).is_file() {
                match read_cache(cache_dir) {
                    Ok(catalog) => {
                        return Ok(LoadedCatalog {
                            catalog,
                            from_cache: true,
                        })
                    }
                    Err(cache_err) => match fetch(source_url) {
                        Ok(text) => {
                            let catalog = parse_catalog(&text)?;
                            write_cache(cache_dir, &text)?;
                            return Ok(LoadedCatalog {
                                catalog,
                                from_cache: false,
                            });
                        }
                        Err(fetch_err) => {
                            return Err(format!("{cache_err}; {fetch_err}"));
                        }
                    },
                }
            }
            let text = fetch(source_url)?;
            let catalog = parse_catalog(&text)?;
            write_cache(cache_dir, &text)?;
            Ok(LoadedCatalog {
                catalog,
                from_cache: false,
            })
        }
        CacheMode::Refresh => match fetch(source_url) {
            Ok(text) => {
                let catalog = parse_catalog(&text)?;
                write_cache(cache_dir, &text)?;
                Ok(LoadedCatalog {
                    catalog,
                    from_cache: false,
                })
            }
            Err(fetch_err) => match read_cache(cache_dir) {
                Ok(catalog) => Ok(LoadedCatalog {
                    catalog,
                    from_cache: true,
                }),
                Err(cache_err) => Err(format!("{fetch_err}; {cache_err}")),
            },
        },
    }
}

fn safe_name(name: &str) -> String {
    name.chars()
        .map(|c| {
            if c.is_ascii_alphanumeric() || matches!(c, '-' | '_' | '.') {
                c
            } else {
                '_'
            }
        })
        .collect()
}

pub fn package_cache_path(cache_dir: &Path, package: &RecipePackage) -> PathBuf {
    cache_dir
        .join("packages")
        .join(safe_name(&package.id))
        .join(&package.filename)
}

fn cached_file_matches(path: &Path, asset: &Asset) -> bool {
    let Ok(meta) = fs::metadata(path) else {
        return false;
    };
    if meta.len() != asset.size {
        return false;
    }
    sha256_file(path)
        .map(|actual| actual == asset.sha256)
        .unwrap_or(false)
}

fn ensure_cached_package(
    package: &RecipePackage,
    cache_dir: &Path,
    fetch: &mut Fetch<'_>,
) -> Result<(PathBuf, bool), String> {
    let dest = package_cache_path(cache_dir, package);
    if cached_file_matches(&dest, &package.asset) {
        return Ok((dest, false));
    }
    let tmp = dest.with_file_name(format!("{}.download", package.filename));
    let _ = fs::remove_file(&tmp);
    if let Some(parent) = dest.parent() {
        fs::create_dir_all(parent).map_err(|e| {
            format!(
                "package {}: cannot create {}: {e}",
                package.id,
                parent.display()
            )
        })?;
    }
    fetch(
        &package.asset.url,
        &tmp,
        package.asset.size,
        &package.asset.sha256,
    )
    .map_err(|err| format!("package {}: {err}", package.id))?;
    let meta = fs::metadata(&tmp)
        .map_err(|e| format!("package {}: download missing: {e}", package.id))?;
    if meta.len() != package.asset.size {
        let _ = fs::remove_file(&tmp);
        return Err(format!(
            "package {}: size {} instead of {}",
            package.id,
            meta.len(),
            package.asset.size
        ));
    }
    let actual = sha256_file(&tmp).map_err(|e| {
        let _ = fs::remove_file(&tmp);
        format!("package {}: {e}", package.id)
    })?;
    if actual != package.asset.sha256 {
        let _ = fs::remove_file(&tmp);
        return Err(format!(
            "package {}: sha256 mismatch: expected {}, got {}",
            package.id, package.asset.sha256, actual
        ));
    }
    let _ = fs::remove_file(&dest);
    fs::rename(&tmp, &dest).map_err(|e| {
        let _ = fs::remove_file(&tmp);
        format!("package {}: cannot move into cache: {e}", package.id)
    })?;
    Ok((dest, true))
}

pub fn read_patch_markers(target_dir: &Path) -> Result<Vec<String>, String> {
    match fs::read_to_string(target_dir.join(".patches")) {
        Ok(text) => Ok(text
            .lines()
            .map(str::trim)
            .filter(|line| !line.is_empty())
            .map(str::to_owned)
            .collect()),
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => Ok(Vec::new()),
        Err(err) => Err(format!(
            "catalog: cannot read {}: {err}",
            target_dir.join(".patches").display()
        )),
    }
}

pub fn read_installed_version(target_dir: &Path, state_path: &Path) -> Result<Option<String>, String> {
    if let Some(doc) = state::read_state(state_path)? {
        if !doc.hd_version.trim().is_empty() {
            return Ok(Some(doc.hd_version));
        }
    }
    match packcheck::read_hd_json(&target_dir.join("hd.json")) {
        Ok(manifest) if !manifest.version.trim().is_empty() => Ok(Some(manifest.version)),
        _ => Ok(None),
    }
}

/// Pure delta calculation: which recipe packages are still needed to reach
/// `target` from `installed` and the `.patches` markers.
pub fn delta_packages(
    target: &CatalogVersion,
    installed: Option<&str>,
    markers: &[String],
) -> Result<(DeltaKind, Vec<RecipePackage>), String> {
    if !target.selectable() {
        return Err(format!(
            "version {} is not selectable: incomplete assets",
            target.version
        ));
    }
    let Some(installed) = installed.map(str::trim).filter(|v| !v.is_empty()) else {
        return Ok((DeltaKind::Fresh, target.recipe.clone()));
    };
    match compare_versions(installed, &target.version) {
        Ordering::Equal => Ok((DeltaKind::UpToDate, Vec::new())),
        Ordering::Less => {
            let mut packages = Vec::new();
            for package in &target.recipe {
                if markers.iter().any(|m| m == &package.filename) {
                    continue;
                }
                let newer = match (version_parts(&package.version), version_parts(installed)) {
                    (Some(pkg), Some(inst)) => compare_version_parts(&pkg, &inst) == Ordering::Greater,
                    _ => package.kind == PackageKind::Patch,
                };
                if newer {
                    packages.push(package.clone());
                }
            }
            Ok((DeltaKind::Update, packages))
        }
        Ordering::Greater => Ok((DeltaKind::Downgrade, target.recipe.clone())),
    }
}

fn compare_version_parts(a: &[u64], b: &[u64]) -> Ordering {
    let len = a.len().max(b.len());
    for i in 0..len {
        let av = a.get(i).copied().unwrap_or(0);
        let bv = b.get(i).copied().unwrap_or(0);
        match av.cmp(&bv) {
            Ordering::Equal => continue,
            other => return other,
        }
    }
    Ordering::Equal
}

pub fn plan_delta(
    target: &CatalogVersion,
    installed: Option<&str>,
    markers: &[String],
    cache_dir: &Path,
) -> Result<DeltaPlan, String> {
    let (kind, packages) = delta_packages(target, installed, markers)?;
    let mut planned = Vec::new();
    let mut total_bytes = 0u64;
    let mut download_bytes = 0u64;
    for package in packages {
        total_bytes = total_bytes.saturating_add(package.asset.size);
        let path = package_cache_path(cache_dir, &package);
        let cached = cached_file_matches(&path, &package.asset);
        if !cached {
            download_bytes = download_bytes.saturating_add(package.asset.size);
        }
        planned.push(PlannedPackage { package, cached });
    }
    Ok(DeltaPlan {
        target_version: target.version.clone(),
        kind,
        packages: planned,
        total_bytes,
        download_bytes,
        reset_marker: kind == DeltaKind::Downgrade,
    })
}

#[derive(Clone, Debug)]
pub struct SwitchRequest {
    pub target_dir: PathBuf,
    pub cache_dir: PathBuf,
    pub state_path: PathBuf,
    pub target_version: String,
    /// Required before an existing installation is replaced/old files removed.
    pub confirmed: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SwitchReport {
    pub previous_version: Option<String>,
    pub version: String,
    pub kind: DeltaKind,
    pub downloaded_packages: Vec<String>,
    pub cached_packages: Vec<String>,
    pub applied_packages: Vec<String>,
    pub patches: Vec<String>,
    pub components: Vec<String>,
    pub download_bytes: u64,
    pub total_bytes: u64,
}

pub type Fetch<'a> = dyn FnMut(&str, &Path, u64, &str) -> Result<(), String> + 'a;

static SWITCH_COUNTER: AtomicU64 = AtomicU64::new(0);

fn temp_sibling(target: &Path, prefix: &str) -> Result<PathBuf, String> {
    let parent = target
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or_else(|| Path::new("."));
    fs::create_dir_all(parent)
        .map_err(|e| format!("catalog: cannot create {}: {e}", parent.display()))?;
    Ok(parent.join(format!(
        "{prefix}-{}-{}",
        std::process::id(),
        SWITCH_COUNTER.fetch_add(1, AtomicOrdering::Relaxed)
    )))
}

struct StageGuard {
    path: PathBuf,
    committed: bool,
}

impl Drop for StageGuard {
    fn drop(&mut self) {
        if !self.committed {
            let _ = fs::remove_dir_all(&self.path);
        }
    }
}

fn copy_tree(source: &Path, target: &Path) -> Result<(), String> {
    let mut entries = fs::read_dir(source)
        .map_err(|e| format!("catalog: cannot read {}: {e}", source.display()))?
        .collect::<Result<Vec<_>, _>>()
        .map_err(|e| format!("catalog: cannot read {}: {e}", source.display()))?;
    entries.sort_by_key(|e| e.file_name());
    for entry in entries {
        let path = entry.path();
        let meta = fs::symlink_metadata(&path)
            .map_err(|e| format!("catalog: cannot inspect {}: {e}", path.display()))?;
        let dest = target.join(entry.file_name());
        if meta.is_dir() {
            fs::create_dir_all(&dest)
                .map_err(|e| format!("catalog: cannot create {}: {e}", dest.display()))?;
            copy_tree(&path, &dest)?;
        } else if meta.is_file() {
            if let Some(parent) = dest.parent() {
                fs::create_dir_all(parent)
                    .map_err(|e| format!("catalog: cannot create {}: {e}", parent.display()))?;
            }
            let bytes = fs::read(&path)
                .map_err(|e| format!("catalog: cannot read {}: {e}", path.display()))?;
            fs::write(&dest, bytes)
                .map_err(|e| format!("catalog: cannot write {}: {e}", dest.display()))?;
        } else {
            return Err(format!(
                "catalog: unsupported file type in target: {}",
                path.display()
            ));
        }
    }
    Ok(())
}

fn copy_files_from(source: &Path, target: &Path, skip_top_sums: bool) -> Result<Vec<String>, String> {
    let mut copied = Vec::new();
    let mut entries = fs::read_dir(source)
        .map_err(|e| format!("catalog: cannot read {}: {e}", source.display()))?
        .collect::<Result<Vec<_>, _>>()
        .map_err(|e| format!("catalog: cannot read {}: {e}", source.display()))?;
    entries.sort_by_key(|e| e.file_name());
    for entry in entries {
        let path = entry.path();
        let name = entry.file_name();
        let meta = fs::symlink_metadata(&path)
            .map_err(|e| format!("catalog: cannot inspect {}: {e}", path.display()))?;
        if meta.is_dir() {
            let sub = target.join(&name);
            copied.extend(copy_files_from(&path, &sub, false)?);
        } else if meta.is_file() {
            if skip_top_sums && name == "SHA256SUMS" {
                continue;
            }
            if let Some(parent) = target.parent() {
                fs::create_dir_all(parent)
                    .map_err(|e| format!("catalog: cannot create {}: {e}", parent.display()))?;
            }
            fs::create_dir_all(target)
                .map_err(|e| format!("catalog: cannot create {}: {e}", target.display()))?;
            let dest = target.join(&name);
            let data = fs::read(&path)
                .map_err(|e| format!("catalog: cannot read {}: {e}", path.display()))?;
            fs::write(&dest, data)
                .map_err(|e| format!("catalog: cannot write {}: {e}", dest.display()))?;
            copied.push(dest.to_string_lossy().into_owned());
        } else {
            return Err(format!(
                "catalog: unsupported file type in package: {}",
                path.display()
            ));
        }
    }
    Ok(copied)
}

fn apply_base_bytes(bytes: &[u8], stage: &Path, package_id: &str) -> Result<Vec<String>, String> {
    let tmp = temp_sibling(stage, ".comi-base")?;
    let _ = fs::remove_dir_all(&tmp);
    let result = (|| -> Result<Vec<String>, String> {
        archive::extract_zip(bytes, &tmp, Limits::default())
            .map_err(|e| format!("base package {package_id}: {e}"))?;
        let hd_root = tmp.join("hd");
        let (root, skip_top) = if hd_root.is_dir() {
            (hd_root, false)
        } else {
            (tmp.clone(), true)
        };
        let files = copy_files_from(&root, stage, skip_top)
            .map_err(|e| format!("base package {package_id}: {e}"))?;
        let mut rels = Vec::new();
        for file in files {
            let rel = Path::new(&file)
                .strip_prefix(stage)
                .map(|p| p.to_string_lossy().replace('\\', "/"))
                .unwrap_or_else(|_| file.clone());
            rels.push(rel);
        }
        Ok(rels)
    })();
    let _ = fs::remove_dir_all(&tmp);
    result
}

fn package_file_paths(bytes: &[u8], package_id: &str, near: &Path) -> Result<Vec<String>, String> {
    let tmp = temp_sibling(near, ".comi-list")?;
    let _ = fs::remove_dir_all(&tmp);
    let result = (|| -> Result<Vec<String>, String> {
        archive::extract_zip(bytes, &tmp, Limits::default())
            .map_err(|e| format!("package {package_id}: {e}"))?;
        let mut files = Vec::new();
        collect_rel_files(&tmp, &tmp, &mut files)?;
        Ok(files
            .into_iter()
            .filter(|rel| rel != "SHA256SUMS")
            .map(|rel| {
                rel.strip_prefix("hd/").unwrap_or(rel.as_str()).to_owned()
            })
            .filter(|rel| !rel.is_empty())
            .collect())
    })();
    let _ = fs::remove_dir_all(&tmp);
    result
}

fn collect_rel_files(root: &Path, dir: &Path, out: &mut Vec<String>) -> Result<(), String> {
    let mut entries = fs::read_dir(dir)
        .map_err(|e| format!("catalog: cannot read {}: {e}", dir.display()))?
        .collect::<Result<Vec<_>, _>>()
        .map_err(|e| format!("catalog: cannot read {}: {e}", dir.display()))?;
    entries.sort_by_key(|e| e.file_name());
    for entry in entries {
        let path = entry.path();
        let meta = fs::symlink_metadata(&path)
            .map_err(|e| format!("catalog: cannot inspect {}: {e}", path.display()))?;
        if meta.is_dir() {
            collect_rel_files(root, &path, out)?;
        } else if meta.is_file() {
            let rel = path
                .strip_prefix(root)
                .map_err(|_| format!("catalog: bad relative path {}", path.display()))?;
            out.push(rel.to_string_lossy().replace('\\', "/"));
        }
    }
    Ok(())
}

fn tree_hashes(root: &Path) -> Result<std::collections::BTreeMap<String, String>, String> {
    let mut files = Vec::new();
    if root.is_dir() {
        collect_rel_files(root, root, &mut files)?;
    }
    let mut map = std::collections::BTreeMap::new();
    for rel in files {
        let path = root.join(&rel);
        let hash = sha256_file(&path)
            .map_err(|e| format!("catalog: cannot hash {}: {e}", path.display()))?;
        map.insert(rel, hash);
    }
    Ok(map)
}

fn verify_preserved(
    before: &std::collections::BTreeMap<String, String>,
    after: &std::collections::BTreeMap<String, String>,
    managed: &std::collections::BTreeSet<String>,
) -> Result<(), String> {
    for (rel, hash) in before {
        let protected = rel.starts_with("audio/")
            || rel == "audio"
            || rel.starts_with("videos/")
            || rel == "videos";
        let known_controlled = rel == ".patches" || rel == "hd.json" || managed.contains(rel);
        if protected || !known_controlled {
            match after.get(rel) {
                Some(now) if now == hash => {}
                Some(_) => {
                    return Err(format!(
                        "catalog: protected file {rel} changed during version switch"
                    ))
                }
                None => {
                    return Err(format!(
                        "catalog: protected file {rel} would be removed during version switch"
                    ))
                }
            }
        }
    }
    for (rel, hash) in after {
        if rel.starts_with("audio/") || rel.starts_with("videos/") {
            if before.get(rel) != Some(hash) {
                return Err(format!(
                    "catalog: user folder file {rel} was modified during version switch"
                ));
            }
        }
    }
    Ok(())
}

pub fn switch_version(
    req: &SwitchRequest,
    catalog: &Catalog,
    progress: &mut dyn FnMut(&str, u64, u64),
) -> Result<SwitchReport, String> {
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
    switch_version_with(req, catalog, &mut fetch, progress)
}

pub fn switch_version_with(
    req: &SwitchRequest,
    catalog: &Catalog,
    fetch: &mut Fetch<'_>,
    progress: &mut dyn FnMut(&str, u64, u64),
) -> Result<SwitchReport, String> {
    let target = catalog
        .version(&req.target_version)
        .ok_or_else(|| format!("catalog: unknown version {}", req.target_version))?
        .clone();
    if !target.selectable() {
        return Err(format!(
            "version {} is not selectable: incomplete assets",
            target.version
        ));
    }
    if req.target_dir.exists() && !req.target_dir.is_dir() {
        return Err(format!(
            "catalog: target {} is not a directory",
            req.target_dir.display()
        ));
    }
    let target_existed = req.target_dir.is_dir();
    if target_existed && !req.confirmed {
        return Err(format!(
            "catalog: confirmation required before replacing {}",
            req.target_dir.display()
        ));
    }

    let lock_path = req.state_path.with_extension("lock");
    let _lock = Lock::acquire(&lock_path)?;
    let previous_doc = state::read_state(&req.state_path)?;
    let previous_version = read_installed_version(&req.target_dir, &req.state_path)?;
    let markers = read_patch_markers(&req.target_dir)?;
    let plan = plan_delta(
        &target,
        previous_version.as_deref(),
        &markers,
        &req.cache_dir,
    )?;

    if plan.kind == DeltaKind::UpToDate && target_existed {
        let components = target_components(&target);
        return Ok(SwitchReport {
            previous_version,
            version: target.version.clone(),
            kind: plan.kind,
            downloaded_packages: Vec::new(),
            cached_packages: Vec::new(),
            applied_packages: Vec::new(),
            patches: markers,
            components,
            download_bytes: 0,
            total_bytes: 0,
        });
    }

    progress("download", 0, plan.download_bytes);
    let mut package_paths: std::collections::BTreeMap<String, PathBuf> =
        std::collections::BTreeMap::new();
    let mut downloaded_packages = Vec::new();
    let mut cached_packages = Vec::new();
    for (index, planned) in plan.packages.iter().enumerate() {
        let package = &planned.package;
        let (path, downloaded) = if planned.cached {
            (
                package_cache_path(&req.cache_dir, package),
                false,
            )
        } else {
            progress(
                "download",
                index as u64,
                plan.packages.len().max(1) as u64,
            );
            ensure_cached_package(package, &req.cache_dir, fetch)?
        };
        if downloaded {
            downloaded_packages.push(package.id.clone());
        } else {
            cached_packages.push(package.id.clone());
        }
        package_paths.insert(package.filename.clone(), path);
    }
    progress("download", plan.download_bytes, plan.download_bytes);

    let stage_path = temp_sibling(&req.target_dir, ".comi-switch-stage")?;
    let _ = fs::remove_dir_all(&stage_path);
    fs::create_dir_all(&stage_path)
        .map_err(|e| format!("catalog: cannot create {}: {e}", stage_path.display()))?;
    let mut stage = StageGuard {
        path: stage_path.clone(),
        committed: false,
    };

    if target_existed {
        copy_tree(&req.target_dir, &stage.path)?;
    }
    let before_hashes = if target_existed {
        tree_hashes(&req.target_dir)?
    } else {
        std::collections::BTreeMap::new()
    };
    if plan.reset_marker {
        let marker = stage.path.join(".patches");
        if marker.exists() {
            fs::remove_file(&marker).map_err(|e| {
                format!("catalog: cannot reset {}: {e}", marker.display())
            })?;
        }
    }

    let mut managed = std::collections::BTreeSet::new();
    managed.insert(".patches".to_owned());
    managed.insert("hd.json".to_owned());
    let mut applied_packages = Vec::new();
    for planned in &plan.packages {
        let package = &planned.package;
        let path = package_paths
            .get(&package.filename)
            .ok_or_else(|| format!("catalog: package {} was not prepared", package.id))?;
        let bytes = fs::read(path)
            .map_err(|e| format!("catalog: cannot read cached {}: {e}", path.display()))?;
        for rel in package_file_paths(&bytes, &package.id, &stage.path)? {
            managed.insert(rel);
        }
        match package.kind {
            PackageKind::Base => {
                progress("apply", 0, package.asset.size);
                let rels = apply_base_bytes(&bytes, &stage.path, &package.id)?;
                managed.extend(rels);
                progress("apply", package.asset.size, package.asset.size);
                applied_packages.push(package.id.clone());
            }
            PackageKind::Patch => {
                // Patches are applied as a chain after bases below.
            }
        }
    }

    let patch_entries: Vec<PatchEntry> = plan
        .packages
        .iter()
        .filter(|p| p.package.kind == PackageKind::Patch)
        .map(|p| p.package.entry())
        .collect();
    if !patch_entries.is_empty() {
        progress("apply", 0, 0);
        let apply_report = {
            let mut load = |entry: &PatchEntry| -> Result<Vec<u8>, String> {
                let path = package_paths
                    .get(&entry.filename)
                    .ok_or_else(|| format!("catalog: patch {} was not prepared", entry.filename))?;
                fs::read(path)
                    .map_err(|e| format!("catalog: cannot read cached patch: {e}"))
            };
            patch::apply_chain(&stage.path, &patch_entries, &mut load)?
        };
        for p in plan
            .packages
            .iter()
            .filter(|p| p.package.kind == PackageKind::Patch)
        {
            applied_packages.push(p.package.id.clone());
        }
        let _ = apply_report;
    }

    let existing_manifest = packcheck::read_hd_json(&stage.path.join("hd.json")).ok();
    let options = ManifestOptions {
        name: Some(
            existing_manifest
                .as_ref()
                .map(|m| m.name.clone())
                .unwrap_or_else(|| "comi-hd".to_owned()),
        ),
        title: Some(
            existing_manifest
                .as_ref()
                .map(|m| m.title.clone())
                .unwrap_or_else(|| "COMI HD".to_owned()),
        ),
        version: Some(target.version.clone()),
        engine_min: previous_doc
            .as_ref()
            .map(|d| d.engine_version.clone())
            .filter(|v| !v.trim().is_empty())
            .or_else(|| existing_manifest.as_ref().map(|m| m.engine_min.clone())),
        scale: existing_manifest.as_ref().map(|m| m.scale),
        created: existing_manifest.as_ref().map(|m| m.created.clone()),
    };
    progress("verify", 0, 0);
    let manifest = packcheck::write_hd_json(&stage.path, &options)?;
    if manifest.version != target.version {
        return Err(format!(
            "hd.json version {} instead of {}",
            manifest.version, target.version
        ));
    }
    packcheck::check_pack(&stage.path)?;

    if target_existed {
        let after_hashes = tree_hashes(&stage.path)?;
        verify_preserved(&before_hashes, &after_hashes, &managed)?;
    }

    progress("swap", 0, 0);
    let backup_path = if target_existed {
        let backup = temp_sibling(&req.target_dir, ".comi-switch-backup")?;
        let _ = fs::remove_dir_all(&backup);
        fs::rename(&req.target_dir, &backup).map_err(|e| {
            format!(
                "catalog: cannot move previous install {} to backup: {e}",
                req.target_dir.display()
            )
        })?;
        Some(backup)
    } else {
        None
    };
    if let Err(err) = fs::rename(&stage.path, &req.target_dir) {
        if let Some(backup) = &backup_path {
            let _ = fs::rename(backup, &req.target_dir);
        }
        return Err(format!(
            "catalog: cannot move staged install into {}: {err}",
            req.target_dir.display()
        ));
    }
    stage.committed = true;

    let patches = read_patch_markers(&req.target_dir)?;
    let components = target_components(&target);
    let hd_path = super::game::normalize_display(&req.target_dir);
    let doc = StateDoc {
        schema: state::SCHEMA,
        launcher_version: previous_doc
            .as_ref()
            .map(|d| d.launcher_version.clone())
            .filter(|v| !v.trim().is_empty())
            .unwrap_or_else(|| env!("CARGO_PKG_VERSION").to_owned()),
        engine_version: previous_doc
            .as_ref()
            .map(|d| d.engine_version.clone())
            .unwrap_or_default(),
        engine_file_hashes: previous_doc
            .as_ref()
            .map(|d| d.engine_file_hashes.clone())
            .unwrap_or_default(),
        hd_version: target.version.clone(),
        hd_path: Some(hd_path),
        components: components.clone(),
        patches: patches.clone(),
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
        let _ = fs::remove_dir_all(&req.target_dir);
        if let Some(backup) = &backup_path {
            let _ = fs::rename(backup, &req.target_dir);
        }
        return Err(err);
    }
    if let Some(backup) = &backup_path {
        if req.confirmed {
            let _ = fs::remove_dir_all(backup);
        }
    }
    progress("done", plan.total_bytes, plan.total_bytes);
    Ok(SwitchReport {
        previous_version,
        version: target.version.clone(),
        kind: plan.kind,
        downloaded_packages,
        cached_packages,
        applied_packages,
        patches,
        components,
        download_bytes: plan.download_bytes,
        total_bytes: plan.total_bytes,
    })
}

fn target_components(target: &CatalogVersion) -> Vec<String> {
    let mut components = vec!["engine".to_owned(), "hd-express".to_owned()];
    for component in &target.components {
        if !components.contains(component) {
            components.push(component.clone());
        }
    }
    components
}

/// Offline demo catalog for the versions screen; no network, no disk access.
pub fn demo_catalog() -> Catalog {
    let entries = [
        ("1.0.3", "2026-07-18", "backgrounds,objects", 120_000u64, true),
        ("1.0.4", "2026-08-02", "backgrounds,objects", 130_000, true),
        ("1.0.5", "2026-08-20", "backgrounds,objects,costumes", 160_000, true),
        ("1.0.6", "2026-09-05", "backgrounds,objects,costumes", 170_000, false),
        ("1.0.7", "2026-09-19", "backgrounds,objects,costumes,fonts", 190_000, true),
        ("1.0.8", "2026-10-07", "backgrounds,objects,costumes,fonts", 9_244, true),
        ("1.0.9", "2026-10-28", "backgrounds,objects,costumes,fonts", 31_416_497, true),
        ("1.0.10", "2026-11-18", "backgrounds,objects,costumes,fonts", 10_696, true),
        ("1.0.11", "2026-12-10", "backgrounds,objects,costumes,fonts", 4_822_034, true),
    ];
    let versions = entries
        .into_iter()
        .map(|(version, date, components, size, complete)| {
            let components: Vec<String> = components
                .split(',')
                .map(str::to_owned)
                .collect();
            let tag = format!("hd_assets_v{version}");
            CatalogVersion {
                version: version.to_owned(),
                tag: tag.clone(),
                date: date.to_owned(),
                notes_url: format!(
                    "https://github.com/harrytyp/comiupscale/releases/tag/{tag}"
                ),
                components,
                size,
                complete,
                recipe: if complete {
                    vec![
                        RecipePackage {
                            id: format!("base-{version}"),
                            kind: PackageKind::Base,
                            patch_from: None,
                            version: version.to_owned(),
                            filename: format!("hd_assets_v{version}.zip"),
                            asset: Asset {
                                url: format!(
                                    "https://github.com/harrytyp/comiupscale/releases/download/{tag}/hd_assets_v{version}.zip"
                                ),
                                size: size.max(1),
                                sha256: "0".repeat(64),
                            },
                        },
                        RecipePackage {
                            id: format!("patch-{version}"),
                            kind: PackageKind::Patch,
                            patch_from: Some("1.0.10".to_owned()),
                            version: version.to_owned(),
                            filename: format!("hd_patch_v{version}.zip"),
                            asset: Asset {
                                url: format!(
                                    "https://github.com/harrytyp/comiupscale/releases/download/{tag}/hd_patch_v{version}.zip"
                                ),
                                size: size.max(1),
                                sha256: "0".repeat(64),
                            },
                        },
                    ]
                } else {
                    Vec::new()
                },
                assets: Vec::new(),
            }
        })
        .collect();
    Catalog { schema: SCHEMA, versions }
}

#[cfg(test)]
mod tests {
    use super::*;
    use super::super::manifest::Asset;

    fn asset(name: &str, body: &[u8]) -> Asset {
        Asset {
            url: format!("https://example.invalid/{name}"),
            size: body.len() as u64,
            sha256: patch::sha256_hex(body),
        }
    }

    fn pkg(id: &str, kind: PackageKind, from: Option<&str>, filename: &str, body: &[u8]) -> RecipePackage {
        RecipePackage {
            id: id.to_owned(),
            kind,
            patch_from: from.map(str::to_owned),
            version: derive_version(id),
            filename: filename.to_owned(),
            asset: asset(filename, body),
        }
    }

    fn version_catalog() -> Catalog {
        let base = pkg("base-1.0.9", PackageKind::Base, None, "base.zip", b"base");
        let p10 = pkg("patch-1.0.10", PackageKind::Patch, Some("1.0.9"), "p10.zip", b"p10");
        let p11 = pkg("patch-1.0.11", PackageKind::Patch, Some("1.0.10"), "p11.zip", b"p11");
        let mk = |v: &str, date: &str, complete: bool, recipe: Vec<RecipePackage>| CatalogVersion {
            version: v.to_owned(),
            tag: format!("hd_assets_v{v}"),
            date: date.to_owned(),
            notes_url: format!("https://example.invalid/notes/{v}"),
            components: vec!["backgrounds".to_owned(), "objects".to_owned()],
            size: recipe.iter().map(|p| p.asset.size).sum::<u64>().max(1),
            complete,
            recipe,
            assets: Vec::new(),
        };
        Catalog {
            schema: SCHEMA,
            versions: vec![
                mk("1.0.9", "2026-10-01", true, vec![base.clone()]),
                mk("1.0.10", "2026-11-01", true, vec![base.clone(), p10.clone()]),
                mk("1.0.11", "2026-12-01", true, vec![base, p10, p11]),
                mk("1.0.12", "2026-12-15", false, Vec::new()),
            ],
        }
    }

    fn catalog_json(cat: &Catalog) -> String {
        let recipe_json = |version: &CatalogVersion| {
            let items: Vec<String> = version
                .recipe
                .iter()
                .map(|p| {
                    format!(
                        r#"{{"id":"{}","kind":"{}","patch_from":{},"package_version":"{}","filename":"{}","url":"{}","size":{},"sha256":"{}"}}"#,
                        p.id,
                        if p.kind == PackageKind::Base { "base" } else { "patch" },
                        p.patch_from
                            .as_ref()
                            .map(|s| format!("\"{s}\""))
                            .unwrap_or_else(|| "null".to_owned()),
                        p.version,
                        p.filename,
                        p.asset.url,
                        p.asset.size,
                        p.asset.sha256
                    )
                })
                .collect();
            format!("[{}]", items.join(","))
        };
        let versions: Vec<String> = cat
            .versions
            .iter()
            .map(|v| {
                let components: Vec<String> = v
                    .components
                    .iter()
                    .map(|c| format!("\"{c}\""))
                    .collect();
                format!(
                    r#"{{"version":"{}","tag":"{}","date":"{}","notes_url":"{}","components":[{}],"size":{},"complete":{},"recipe":{}}}"#,
                    v.version,
                    v.tag,
                    v.date,
                    v.notes_url,
                    components.join(","),
                    v.size,
                    v.complete,
                    recipe_json(v)
                )
            })
            .collect();
        format!(r#"{{"schema":1,"versions":[{}]}}"#, versions.join(","))
    }

    fn temp_dir(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!(
            "comi-hd-catalog-{tag}-{}",
            std::process::id()
        ));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).unwrap();
        dir
    }

    #[test]
    fn parses_multiple_versions_and_marks_rows() {
        let cat = version_catalog();
        let text = catalog_json(&cat);
        let parsed = parse_catalog(&text).expect("parse catalog");
        assert_eq!(parsed.versions.len(), 4);
        let rows = version_rows(&parsed, Some("1.0.10"), Some("1.0.11"));
        assert_eq!(rows.len(), 4);
        assert_eq!(rows[0].version.version, "1.0.12");
        assert!(rows.iter().any(|r| r.installed && r.version.version == "1.0.10"));
        assert!(rows.iter().any(|r| r.selected && r.version.version == "1.0.11"));
        let incomplete = rows.iter().find(|r| r.version.version == "1.0.12").unwrap();
        assert!(!incomplete.selectable);
        assert!(incomplete.status_labels().contains(&"nicht auswählbar"));
        let complete = parsed.version("1.0.11").unwrap();
        assert_eq!(complete.recipe.len(), 3);
        assert!(complete.selectable());
    }

    #[test]
    fn missing_or_broken_catalog_file_returns_error() {
        let dir = temp_dir("broken");
        let missing = dir.join("missing.json");
        assert!(load_catalog_file(&missing).unwrap_err().contains("cannot read"));
        let broken = dir.join("broken.json");
        fs::write(&broken, "{not json").unwrap();
        assert!(load_catalog_file(&broken).unwrap_err().contains("hd_versions.json"));
        let wrong_schema = dir.join("schema.json");
        fs::write(&wrong_schema, r#"{"schema":2,"versions":[]}"#).unwrap();
        assert!(load_catalog_file(&wrong_schema).unwrap_err().contains("schema"));
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn cache_is_written_read_offline_and_skips_fetch_on_hit() {
        let dir = temp_dir("cache");
        let cache = dir.join("cache");
        let text = catalog_json(&version_catalog());
        let mut calls = 0usize;
        let loaded = load_catalog_cached(
            "https://example.invalid/hd_versions.json",
            &cache,
            &mut |_| {
                calls += 1;
                Ok(text.clone())
            },
            CacheMode::PreferCache,
        )
        .expect("first load fetches");
        assert!(!loaded.from_cache);
        assert_eq!(calls, 1);
        assert!(cache_file(&cache).is_file());

        let cached = load_catalog_cached(
            "https://example.invalid/hd_versions.json",
            &cache,
            &mut |_| {
                calls += 1;
                Err("network disabled".to_owned())
            },
            CacheMode::PreferCache,
        )
        .expect("cache hit");
        assert!(cached.from_cache);
        assert_eq!(calls, 1, "cache hit must not fetch");
        assert_eq!(cached.catalog, loaded.catalog);

        let offline = load_catalog_cached(
            "https://example.invalid/hd_versions.json",
            &cache,
            &mut |_| panic!("offline must not fetch"),
            CacheMode::Offline,
        )
        .expect("offline load");
        assert!(offline.from_cache);
        assert_eq!(offline.catalog.versions.len(), 4);

        let empty_cache = dir.join("empty-cache");
        assert!(load_catalog_cached(
            "https://example.invalid/hd_versions.json",
            &empty_cache,
            &mut |_| panic!("offline must not fetch"),
            CacheMode::Offline,
        )
        .unwrap_err()
        .contains("offline cache"));
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn delta_update_downloads_only_new_patch_and_downgrade_uses_cache() {
        let cat = version_catalog();
        let cache = temp_dir("delta");
        let markers = vec!["p10.zip".to_owned()];
        let target = cat.version("1.0.11").unwrap();
        let (kind, pkgs) = delta_packages(target, Some("1.0.10"), &markers).unwrap();
        assert_eq!(kind, DeltaKind::Update);
        assert_eq!(pkgs.len(), 1);
        assert_eq!(pkgs[0].filename, "p11.zip");

        // Cache base, t10 and t11 to prove update only reports the missing patch.
        let old = cat.version("1.0.10").unwrap();
        let plan = plan_delta(old, Some("1.0.10"), &markers, &cache).unwrap();
        assert!(plan.packages.is_empty());
        let fresh = plan_delta(target, None, &[], &cache).unwrap();
        assert_eq!(fresh.kind, DeltaKind::Fresh);
        assert_eq!(fresh.packages.len(), 3);
        assert_eq!(fresh.download_bytes, fresh.total_bytes);

        let downgrade = plan_delta(old, Some("1.0.11"), &["p10.zip".to_owned(), "p11.zip".to_owned()], &cache).unwrap();
        assert_eq!(downgrade.kind, DeltaKind::Downgrade);
        assert_eq!(downgrade.packages.len(), 2);
        assert!(downgrade.reset_marker);
        let _ = fs::remove_dir_all(&cache);
    }

    #[test]
    fn incomplete_version_is_visible_but_not_selectable() {
        let cat = version_catalog();
        let incomplete = cat.version("1.0.12").unwrap();
        assert!(!incomplete.selectable());
        let err = delta_packages(incomplete, None, &[]).unwrap_err();
        assert!(err.contains("not selectable"), "{err}");
        let err = plan_delta(incomplete, None, &[], Path::new("/tmp/none")).unwrap_err();
        assert!(err.contains("incomplete assets"), "{err}");
    }

    #[test]
    fn version_comparison_orders_numerically() {
        assert_eq!(compare_versions("1.0.10", "1.0.9"), Ordering::Greater);
        assert_eq!(compare_versions("1.0.11", "1.0.11"), Ordering::Equal);
        assert_eq!(compare_versions("v1.0.3", "1.0.10"), Ordering::Less);
        assert_eq!(compare_versions("1.0", "1.0.0"), Ordering::Equal);
    }

    #[test]
    fn demo_catalog_has_all_release_versions_and_marks_incomplete() {
        let catalog = demo_catalog();
        assert!(catalog.versions.len() >= 9);
        let rows = version_rows(&catalog, Some("1.0.11"), Some("1.0.11"));
        for v in 3..=11 {
            let expect = format!("1.0.{v}");
            assert!(rows.iter().any(|r| r.version.version == expect), "missing {expect}");
        }
        assert!(rows.iter().all(|r| !r.version.date.is_empty()));
        assert!(rows.iter().all(|r| !r.version.notes_url.is_empty()));
        assert!(rows.iter().all(|r| !r.version.components.is_empty()));
        assert!(rows.iter().all(|r| r.version.size > 0));
        assert!(rows.iter().any(|r| !r.selectable));
    }
}
