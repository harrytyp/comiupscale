//! Express-Installation: Spielordner pruefen, Engine und HD-Pakete laden,
//! HD-Pack pruefen, State und scummvm.ini schreiben.

use std::collections::{BTreeMap, BTreeSet};
use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

use super::archive::{self, Limits};
use super::components::{self, Component, ComponentSpec, Feature};
use super::download::{self, sha256_file, DownloadOptions};
use super::engine;
use super::game::{self, normalize_display};
use super::lock::Lock;
use super::manifest::{self, Asset, EngineRelease, HdPackage, HdPackages, PackageKind, ReleaseManifest};
use super::packcheck::{self, ManifestOptions};
use super::patch::{self, PatchEntry};
use super::state::{self, StateDoc};

static STAGE_COUNTER: AtomicU64 = AtomicU64::new(0);

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Phase {
    ValidateGame,
    Engine,
    HdBase,
    HdPatches,
    PackCheck,
    State,
    Ini,
    Done,
}

impl Phase {
    pub fn id(self) -> &'static str {
        match self {
            Phase::ValidateGame => "validate-game",
            Phase::Engine => "engine",
            Phase::HdBase => "hd-base",
            Phase::HdPatches => "hd-patches",
            Phase::PackCheck => "pack-check",
            Phase::State => "state",
            Phase::Ini => "ini",
            Phase::Done => "done",
        }
    }
}

#[derive(Clone, Debug)]
pub struct InstallRequest {
    pub game_dir: PathBuf,
    pub target_dir: PathBuf,
    pub engine_dir: PathBuf,
    pub cache_dir: PathBuf,
    pub state_path: PathBuf,
    pub scummvm_ini: PathBuf,
    pub platform: String,
    pub release_json: String,
    pub hd_packages_json: String,
    pub download: DownloadOptions,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct InstallReport {
    pub engine_version: String,
    pub hd_version: String,
    pub hd_path: String,
    pub engine_downloaded: bool,
    pub downloaded_packages: Vec<String>,
    pub applied_patches: Vec<String>,
    pub skipped_patches: Vec<String>,
    pub components: Vec<String>,
    pub patches: Vec<String>,
}

pub type Fetch<'a> = dyn FnMut(&str, &Path, u64, &str) -> Result<(), String> + 'a;

struct StageDir {
    path: PathBuf,
    committed: bool,
}

impl Drop for StageDir {
    fn drop(&mut self) {
        if !self.committed {
            let _ = fs::remove_dir_all(&self.path);
        }
    }
}

fn parent_dir(path: &Path) -> PathBuf {
    match path.parent() {
        Some(parent) if !parent.as_os_str().is_empty() => parent.to_path_buf(),
        _ => PathBuf::from("."),
    }
}

fn dir_has_entries(path: &Path) -> bool {
    path.is_dir()
        && fs::read_dir(path)
            .map(|mut entries| entries.next().is_some())
            .unwrap_or(false)
}

fn write_probe(dir: &Path) -> Result<(), String> {
    if dir.exists() && !dir.is_dir() {
        return Err(format!("{} ist keine Ordner", dir.display()));
    }
    fs::create_dir_all(dir).map_err(|e| format!("cannot create {}: {e}", dir.display()))?;
    let probe = dir.join(format!(".comi-hd-write-test-{}", std::process::id()));
    let write_result = (|| -> std::io::Result<()> {
        let mut file = fs::File::create(&probe)?;
        file.write_all(b"comi-hd write test\n")?;
        file.sync_all()?;
        Ok(())
    })();
    let remove_result = fs::remove_file(&probe);
    if let Err(error) = write_result {
        let _ = fs::remove_file(&probe);
        return Err(format!(
            "Schreibtest in {} fehlgeschlagen ({error})",
            dir.display()
        ));
    }
    if let Err(error) = remove_result {
        let _ = fs::remove_file(&probe);
        return Err(format!(
            "Probedatei {} kann nicht entfernt werden: {error}",
            probe.display()
        ));
    }
    Ok(())
}

pub fn resolve_hd_target(scummvm_ini: &Path, requested: &Path) -> PathBuf {
    match engine::read_scummvm_ini(scummvm_ini) {
        Ok(Some(config)) => {
            let Some(raw) = config.hd_path else {
                return requested.to_path_buf();
            };
            let trimmed = raw.trim();
            if trimmed.is_empty() {
                return requested.to_path_buf();
            }
            let candidate = Path::new(trimmed);
            if candidate.is_dir() && candidate.join("hd.json").is_file() {
                candidate.to_path_buf()
            } else {
                requested.to_path_buf()
            }
        }
        Ok(None) | Err(_) => requested.to_path_buf(),
    }
}

fn preflight_write_check_target(req: &InstallRequest, target_dir: &Path) -> Result<(), String> {
    if target_dir.exists() && !target_dir.is_dir() {
        return Err(format!(
            "Ziel {} ist kein Verzeichnis",
            target_dir.display()
        ));
    }
    let target_parent = parent_dir(target_dir);
    write_probe(&target_parent).map_err(|e| format!("Zielordner: {e}"))?;
    write_probe(&req.cache_dir).map_err(|e| format!("Cache-Ordner: {e}"))?;
    let state_parent = parent_dir(&req.state_path);
    write_probe(&state_parent).map_err(|e| format!("State-Ordner: {e}"))?;
    Ok(())
}

pub fn preflight_write_check(req: &InstallRequest) -> Result<(), String> {
    preflight_write_check_target(req, &req.target_dir)
}

fn file_name_from_url(url: &str) -> String {
    let without_query = url.split(['?', '#']).next().unwrap_or(url);
    without_query
        .rsplit('/')
        .next()
        .filter(|name| !name.is_empty())
        .unwrap_or("download")
        .to_owned()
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

fn package_cache_path(cache_dir: &Path, package: &HdPackage) -> PathBuf {
    cache_dir
        .join("packages")
        .join(safe_name(&package.id))
        .join(file_name_from_url(&package.asset.url))
}

fn cached_file_matches(path: &Path, asset: &Asset) -> bool {
    let Ok(meta) = fs::metadata(path) else {
        return false;
    };
    if meta.len() != asset.size {
        return false;
    }
    sha256_file(path).map(|actual| actual == asset.sha256).unwrap_or(false)
}

fn ensure_cached_package(
    package: &HdPackage,
    cache_dir: &Path,
    fetch: &mut Fetch<'_>,
) -> Result<(PathBuf, bool), String> {
    let dest = package_cache_path(cache_dir, package);
    if cached_file_matches(&dest, &package.asset) {
        return Ok((dest, false));
    }
    let filename = dest
        .file_name()
        .and_then(|n| n.to_str())
        .unwrap_or("download");
    let tmp = dest.with_file_name(format!("{filename}.download"));
    let _ = fs::remove_file(&tmp);
    if let Some(parent) = dest.parent() {
        fs::create_dir_all(parent)
            .map_err(|e| format!("package {}: cannot create {}: {e}", package.id, parent.display()))?;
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

fn select_engine<'a>(
    release: &'a ReleaseManifest,
    platform: &str,
) -> Result<(&'a EngineRelease, &'a Asset), String> {
    for engine in release.engines.iter().rev() {
        if let Some(asset) = engine.assets.get(platform) {
            return Ok((engine, asset));
        }
    }
    Err(format!(
        "release.json: no engine asset for platform {platform}"
    ))
}

fn is_non_express_package(package: &HdPackage) -> bool {
    let id = package.id.to_ascii_lowercase();
    if ["pipeline", "ffmpeg", "alpha-bleed", "alpha_bleed"]
        .iter()
        .any(|word| id.contains(word))
    {
        return true;
    }
    package.components.iter().any(|component| {
        matches!(
            component.to_ascii_lowercase().as_str(),
            "pipeline"
                | "full-pipeline"
                | "ffmpeg"
                | "music-ffmpeg"
                | "alpha-bleed"
                | "alpha_bleed"
                | "videos"
        )
    })
}

fn select_express_packages(packages: &HdPackages) -> Vec<&HdPackage> {
    let mut bases = Vec::new();
    let mut patches = Vec::new();
    for package in &packages.packages {
        if is_non_express_package(package) {
            continue;
        }
        match package.kind {
            PackageKind::Base => bases.push(package),
            PackageKind::Patch => patches.push(package),
        }
    }
    bases.extend(patches);
    bases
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

fn derive_hd_version(packages: &[&HdPackage]) -> String {
    let last_patch = packages
        .iter()
        .rev()
        .find(|package| package.kind == PackageKind::Patch);
    let last_base = packages
        .iter()
        .rev()
        .find(|package| package.kind == PackageKind::Base);
    let chosen = last_patch.or(last_base);
    chosen
        .map(|package| derive_version(&package.id))
        .unwrap_or_default()
}

fn express_components(packages: &[HdPackage]) -> Vec<String> {
    let mut components = vec!["engine".to_owned(), "hd-express".to_owned()];
    for package in packages {
        for component in &package.components {
            if !components.contains(component) {
                components.push(component.clone());
            }
        }
    }
    components
}

fn base_package_present(target: &Path, package: &HdPackage) -> bool {
    if !target.is_dir() {
        return false;
    }
    if package.components.is_empty() {
        return target.join("hd.json").is_file();
    }
    package
        .components
        .iter()
        .all(|component| dir_has_entries(&target.join(component)))
}

fn read_marker_entries(target: &Path) -> Result<Vec<String>, String> {
    match fs::read_to_string(target.join(".patches")) {
        Ok(text) => Ok(text
            .lines()
            .map(str::trim)
            .filter(|line| !line.is_empty())
            .map(str::to_owned)
            .collect()),
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => Ok(Vec::new()),
        Err(err) => Err(format!(
            "cannot read {}: {err}",
            target.join(".patches").display()
        )),
    }
}

fn copy_dir_into(source: &Path, target: &Path, skip_top_sums: bool) -> Result<(), String> {
    let mut entries = fs::read_dir(source)
        .map_err(|e| format!("cannot read {}: {e}", source.display()))?
        .collect::<Result<Vec<_>, _>>()
        .map_err(|e| format!("cannot read {}: {e}", source.display()))?;
    entries.sort_by_key(|entry| entry.file_name());
    for entry in entries {
        let path = entry.path();
        let name = entry.file_name();
        let meta = fs::symlink_metadata(&path)
            .map_err(|e| format!("cannot inspect {}: {e}", path.display()))?;
        if meta.is_dir() {
            copy_dir_into(&path, &target.join(&name), false)?;
        } else if meta.is_file() {
            if skip_top_sums && name == "SHA256SUMS" {
                continue;
            }
            let dest = target.join(&name);
            if let Some(parent) = dest.parent() {
                fs::create_dir_all(parent)
                    .map_err(|e| format!("cannot create {}: {e}", parent.display()))?;
            }
            let data = fs::read(&path)
                .map_err(|e| format!("cannot read {}: {e}", path.display()))?;
            fs::write(&dest, data)
                .map_err(|e| format!("cannot write {}: {e}", dest.display()))?;
        } else {
            return Err(format!("unsupported file type in base package: {}", path.display()));
        }
    }
    Ok(())
}

fn apply_base_archive(bytes: &[u8], target: &Path) -> Result<(), String> {
    let parent = parent_dir(target);
    fs::create_dir_all(&parent)
        .map_err(|e| format!("cannot create {}: {e}", parent.display()))?;
    let tmp = parent.join(format!(
        ".comi-base-{}-{}",
        std::process::id(),
        STAGE_COUNTER.fetch_add(1, Ordering::Relaxed)
    ));
    let _ = fs::remove_dir_all(&tmp);
    let result = (|| -> Result<(), String> {
        archive::extract_zip(bytes, &tmp, Limits::default())?;
        let hd_root = tmp.join("hd");
        let (root, skip_top_sums) = if hd_root.is_dir() {
            (hd_root, false)
        } else {
            (tmp.clone(), true)
        };
        fs::create_dir_all(target)
            .map_err(|e| format!("cannot create {}: {e}", target.display()))?;
        copy_dir_into(&root, target, skip_top_sums)
    })();
    let _ = fs::remove_dir_all(&tmp);
    result
}

fn extract_engine_archive(archive_path: &Path, engine_dir: &Path) -> Result<(), String> {
    let parent = parent_dir(engine_dir);
    fs::create_dir_all(&parent)
        .map_err(|e| format!("cannot create {}: {e}", parent.display()))?;
    let tmp = parent.join(format!(
        ".comi-engine-{}-{}",
        std::process::id(),
        STAGE_COUNTER.fetch_add(1, Ordering::Relaxed)
    ));
    let _ = fs::remove_dir_all(&tmp);
    let result = (|| -> Result<(), String> {
        let bytes = fs::read(archive_path)
            .map_err(|e| format!("cannot read engine archive {}: {e}", archive_path.display()))?;
        let name = archive_path
            .file_name()
            .and_then(|n| n.to_str())
            .unwrap_or("")
            .to_ascii_lowercase();
        if name.ends_with(".zip") {
            archive::extract_zip(&bytes, &tmp, Limits::default())?;
        } else {
            archive::extract_tar_gz(&bytes, &tmp, Limits::default())?;
        }
        if engine_dir.exists() {
            fs::remove_dir_all(engine_dir)
                .map_err(|e| format!("cannot replace {}: {e}", engine_dir.display()))?;
        }
        fs::rename(&tmp, engine_dir).map_err(|e| {
            format!(
                "cannot move engine into {}: {e}",
                engine_dir.display()
            )
        })
    })();
    if result.is_err() {
        let _ = fs::remove_dir_all(&tmp);
    }
    result
}

pub fn render_scummvm_ini(existing: &str, hd_path: &str) -> String {
    engine::render_scummvm_ini(existing, hd_path)
}

/// Result of a bring-your-own HD folder check (Task 7.3).
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ByodReport {
    pub pack_dir: PathBuf,
    pub hd_json: PathBuf,
    pub rooms: u64,
    pub objects: u64,
    pub costumes: u64,
    pub scale: u32,
}

impl ByodReport {
    pub fn summary(&self) -> String {
        format!(
            "BYOD-Ordner geprüft: {} Räume, {} Objekte, Maßstab {}x; hd.json geschrieben ({}).",
            self.rooms,
            self.objects,
            self.scale,
            self.hd_json.display()
        )
    }
}

/// Checks an own HD folder and writes `hd.json` into it.
///
/// Only PNG inspection and manifest writing/validation run here; no extraction
/// or upscaling step is involved.
pub fn install_byod_pack(pack_dir: &Path) -> Result<ByodReport, String> {
    if !pack_dir.is_dir() {
        return Err(format!(
            "BYOD: {} ist kein vorhandener Ordner",
            pack_dir.display()
        ));
    }
    packcheck::check_byod_pack(pack_dir)?;
    let manifest = packcheck::write_hd_json(pack_dir, &ManifestOptions::default())?;
    let report = packcheck::check_pack(pack_dir)?;
    Ok(ByodReport {
        pack_dir: pack_dir.to_path_buf(),
        hd_json: pack_dir.join("hd.json"),
        rooms: report.rooms,
        objects: report.objects,
        costumes: report.costumes,
        scale: manifest.scale,
    })
}

pub fn install_express(
    req: &InstallRequest,
    progress: &mut dyn FnMut(Phase, u64, u64),
) -> Result<InstallReport, String> {
    let mut fetch = |url: &str, dest: &Path, size: u64, sha256: &str| -> Result<(), String> {
        download::download_to(url, dest, size, sha256, &req.download, &mut |_, _| true)
    };
    install_express_with(req, &mut fetch, progress)
}

pub fn install_express_with(
    req: &InstallRequest,
    fetch: &mut Fetch<'_>,
    progress: &mut dyn FnMut(Phase, u64, u64),
) -> Result<InstallReport, String> {
    progress(Phase::ValidateGame, 0, 0);
    let _game = game::validate_game_dir(&req.game_dir)?;
    let target_dir = resolve_hd_target(&req.scummvm_ini, &req.target_dir);
    preflight_write_check_target(req, &target_dir)?;

    let lock_path = req.state_path.with_extension("lock");
    let _lock = Lock::acquire(&lock_path)?;

    let release = manifest::parse_release(&req.release_json)?;
    let hd_packages = manifest::parse_hd_packages(&req.hd_packages_json)?;

    let (engine_release, engine_asset) = select_engine(&release, &req.platform)?;
    let engine_spec = ComponentSpec {
        component: Component::Engine,
        version: engine_release.version.clone(),
        file_name: file_name_from_url(&engine_asset.url),
        url: engine_asset.url.clone(),
        size: engine_asset.size,
        sha256: engine_asset.sha256.clone(),
        entry_id: String::new(),
        target_dir: String::new(),
    };
    progress(Phase::Engine, 0, engine_spec.size);
    let engine_outcome = {
        let mut adapter = |spec: &ComponentSpec, dest: &Path| -> Result<(), String> {
            fetch(&spec.url, dest, spec.size, &spec.sha256)
        };
        components::ensure_feature(
            &req.cache_dir,
            Feature::BaseEngine,
            std::slice::from_ref(&engine_spec),
            &mut adapter,
        )?
    };
    let engine_cached = components::component_path(&req.cache_dir, &engine_spec);
    let engine_downloaded = engine_outcome.downloaded.contains(&Component::Engine);
    if engine_downloaded || !dir_has_entries(&req.engine_dir) {
        extract_engine_archive(&engine_cached, &req.engine_dir)?;
    }
    progress(Phase::Engine, engine_spec.size, engine_spec.size);

    let selected_refs = select_express_packages(&hd_packages);
    if selected_refs.is_empty() {
        return Err("hd_packages.json: no express packages".to_owned());
    }
    let selected: Vec<HdPackage> = selected_refs.into_iter().cloned().collect();
    let hd_version = derive_hd_version(&selected.iter().collect::<Vec<_>>());
    if hd_version.trim().is_empty() {
        return Err("hd_packages.json: cannot determine HD version".to_owned());
    }

    if target_dir.exists() && !target_dir.is_dir() {
        return Err(format!(
            "target {} is not a directory",
            target_dir.display()
        ));
    }
    let target_existed = target_dir.is_dir();
    let mut stage = None;
    let work_target = if target_existed {
        target_dir.clone()
    } else {
        let parent = parent_dir(&target_dir);
        fs::create_dir_all(&parent)
            .map_err(|e| format!("cannot create {}: {e}", parent.display()))?;
        let path = parent.join(format!(
            ".comi-hd-stage-{}-{}",
            std::process::id(),
            STAGE_COUNTER.fetch_add(1, Ordering::Relaxed)
        ));
        let _ = fs::remove_dir_all(&path);
        fs::create_dir_all(&path)
            .map_err(|e| format!("cannot create {}: {e}", path.display()))?;
        stage = Some(StageDir {
            path: path.clone(),
            committed: false,
        });
        path
    };

    let mut downloaded_packages = Vec::new();
    let mut prepared_base: Vec<(&HdPackage, PathBuf)> = Vec::new();
    for package in selected
        .iter()
        .filter(|package| package.kind == PackageKind::Base)
    {
        if base_package_present(&work_target, package) {
            continue;
        }
        progress(Phase::HdBase, 0, package.asset.size);
        let (path, downloaded) = ensure_cached_package(package, &req.cache_dir, fetch)?;
        if downloaded {
            downloaded_packages.push(package.id.clone());
        }
        progress(Phase::HdBase, package.asset.size, package.asset.size);
        prepared_base.push((package, path));
    }

    let marker_set: BTreeSet<String> = read_marker_entries(&work_target)?.into_iter().collect();
    let mut entries = Vec::new();
    let mut prepared_patches: BTreeMap<String, PathBuf> = BTreeMap::new();
    for package in selected
        .iter()
        .filter(|package| package.kind == PackageKind::Patch)
    {
        let filename = file_name_from_url(&package.asset.url);
        entries.push(PatchEntry {
            version: package.id.clone(),
            filename: filename.clone(),
            url: package.asset.url.clone(),
            size: package.asset.size,
            sha256: package.asset.sha256.clone(),
        });
        if marker_set.contains(&filename) {
            continue;
        }
        progress(Phase::HdPatches, 0, package.asset.size);
        let (path, downloaded) = ensure_cached_package(package, &req.cache_dir, fetch)?;
        if downloaded {
            downloaded_packages.push(package.id.clone());
        }
        progress(Phase::HdPatches, package.asset.size, package.asset.size);
        prepared_patches.insert(filename, path);
    }

    for (package, path) in &prepared_base {
        progress(Phase::HdBase, 0, package.asset.size);
        let bytes = fs::read(path).map_err(|e| {
            format!(
                "package {}: cannot read cached {}: {e}",
                package.id,
                path.display()
            )
        })?;
        apply_base_archive(&bytes, &work_target)
            .map_err(|e| format!("base package {}: {e}", package.id))?;
        progress(Phase::HdBase, package.asset.size, package.asset.size);
    }

    progress(
        Phase::HdPatches,
        0,
        entries.iter().map(|entry| entry.size).sum(),
    );
    let apply_report = {
        let mut load = |entry: &PatchEntry| -> Result<Vec<u8>, String> {
            let path = prepared_patches
                .get(&entry.filename)
                .ok_or_else(|| format!("patch {} was not prepared", entry.filename))?;
            fs::read(path)
                .map_err(|e| format!("cannot read cached patch {}: {e}", path.display()))
        };
        patch::apply_chain(&work_target, &entries, &mut load)?
    };
    let patches = read_marker_entries(&work_target)?;

    progress(Phase::PackCheck, 0, 0);
    let existing_manifest = packcheck::read_hd_json(&work_target.join("hd.json")).ok();
    let options = ManifestOptions {
        name: Some(
            existing_manifest
                .as_ref()
                .map(|manifest| manifest.name.clone())
                .unwrap_or_else(|| "comi-hd".to_owned()),
        ),
        title: Some(
            existing_manifest
                .as_ref()
                .map(|manifest| manifest.title.clone())
                .unwrap_or_else(|| "COMI HD".to_owned()),
        ),
        version: Some(hd_version.clone()),
        engine_min: Some(engine_release.version.clone()),
        scale: existing_manifest.as_ref().map(|manifest| manifest.scale),
        created: existing_manifest
            .as_ref()
            .map(|manifest| manifest.created.clone()),
    };
    let manifest = packcheck::write_hd_json(&work_target, &options)?;
    if manifest.version != hd_version {
        return Err(format!(
            "hd.json version {} instead of {}",
            manifest.version, hd_version
        ));
    }
    packcheck::check_pack(&work_target)?;

    if let Some(staged) = stage.as_mut() {
        fs::rename(&staged.path, &target_dir).map_err(|e| {
            format!(
                "cannot move staged HD pack into {}: {e}",
                target_dir.display()
            )
        })?;
        staged.committed = true;
    }

    progress(Phase::State, 0, 0);
    let components = express_components(&selected);
    let hd_path = normalize_display(&target_dir);
    let doc = StateDoc {
        schema: state::SCHEMA,
        launcher_version: env!("CARGO_PKG_VERSION").to_owned(),
        engine_version: engine_release.version.clone(),
        engine_file_hashes: BTreeMap::new(),
        hd_version: hd_version.clone(),
        hd_path: Some(hd_path.clone()),
        components: components.clone(),
        patches: patches.clone(),
        official_build: release.official_build() && engine_release.official_build,
        engine_channel: None,
        language: None,
        install_dir: None,
        game_dir: None,
        hd_base_version: None,
        package_cache: None,
        last_check: None,
    };
    state::write_state_atomic(&req.state_path, &doc)?;
    progress(Phase::State, 0, 0);

    progress(Phase::Ini, 0, 0);
    engine::write_scummvm_ini(&req.scummvm_ini, &hd_path)?;
    progress(Phase::Ini, 0, 0);
    progress(Phase::Done, 0, 0);

    Ok(InstallReport {
        engine_version: engine_release.version.clone(),
        hd_version,
        hd_path,
        engine_downloaded,
        downloaded_packages,
        applied_patches: apply_report.applied,
        skipped_patches: apply_report.skipped,
        components,
        patches,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::BTreeMap;
    use std::io::{BufRead, BufReader, Write};
    use std::net::{TcpListener, TcpStream};
    use std::sync::mpsc;
    use std::thread;
    use std::time::Duration;

    fn temp_dir(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!(
            "comi-hd-install-{tag}-{}",
            std::process::id()
        ));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).unwrap();
        dir
    }

    fn crc32(data: &[u8]) -> u32 {
        let mut crc = 0xffff_ffffu32;
        for &byte in data {
            crc ^= byte as u32;
            for _ in 0..8 {
                crc = if crc & 1 != 0 {
                    (crc >> 1) ^ 0xedb8_8320
                } else {
                    crc >> 1
                };
            }
        }
        !crc
    }

    fn build_zip(entries: &[(&str, &[u8])]) -> Vec<u8> {
        let mut out = Vec::new();
        let mut central = Vec::new();
        for (name, data) in entries {
            let offset = out.len() as u32;
            let name_bytes = name.as_bytes();
            out.extend_from_slice(&0x0403_4b50u32.to_le_bytes());
            out.extend_from_slice(&20u16.to_le_bytes());
            out.extend_from_slice(&0u16.to_le_bytes());
            out.extend_from_slice(&0u16.to_le_bytes());
            out.extend_from_slice(&0u16.to_le_bytes());
            out.extend_from_slice(&0u16.to_le_bytes());
            out.extend_from_slice(&crc32(data).to_le_bytes());
            out.extend_from_slice(&(data.len() as u32).to_le_bytes());
            out.extend_from_slice(&(data.len() as u32).to_le_bytes());
            out.extend_from_slice(&(name_bytes.len() as u16).to_le_bytes());
            out.extend_from_slice(&0u16.to_le_bytes());
            out.extend_from_slice(name_bytes);
            out.extend_from_slice(data);

            central.extend_from_slice(&0x0201_4b50u32.to_le_bytes());
            central.extend_from_slice(&((3u16 << 8) | 20).to_le_bytes());
            central.extend_from_slice(&20u16.to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&0u32.to_le_bytes());
            central.extend_from_slice(&crc32(data).to_le_bytes());
            central.extend_from_slice(&(data.len() as u32).to_le_bytes());
            central.extend_from_slice(&(data.len() as u32).to_le_bytes());
            central.extend_from_slice(&(name_bytes.len() as u16).to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&0u16.to_le_bytes());
            central.extend_from_slice(&(0o100644u32 << 16).to_le_bytes());
            central.extend_from_slice(&offset.to_le_bytes());
            central.extend_from_slice(name_bytes);
        }
        let cd_offset = out.len() as u32;
        let count = entries.len() as u16;
        out.extend_from_slice(&central);
        out.extend_from_slice(&0x0605_4b50u32.to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out.extend_from_slice(&count.to_le_bytes());
        out.extend_from_slice(&count.to_le_bytes());
        out.extend_from_slice(&(central.len() as u32).to_le_bytes());
        out.extend_from_slice(&cd_offset.to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out
    }

    fn patch_zip(files: &[(&str, &[u8])]) -> Vec<u8> {
        let mut entries: Vec<(&str, &[u8])> = files.to_vec();
        let sums = files
            .iter()
            .map(|(name, data)| format!("{}  {}\n", patch::sha256_hex(data), name))
            .collect::<String>();
        entries.push(("SHA256SUMS", sums.as_bytes()));
        build_zip(&entries)
    }

    fn tar_header(name: &str, size: usize) -> [u8; 512] {
        let mut header = [0u8; 512];
        header[..name.len()].copy_from_slice(name.as_bytes());
        header[100..108].copy_from_slice(b"0000644\0");
        header[108..116].copy_from_slice(b"0000000\0");
        header[116..124].copy_from_slice(b"0000000\0");
        let size_text = format!("{:011o}\0", size);
        header[124..136].copy_from_slice(size_text.as_bytes());
        header[136..148].copy_from_slice(b"00000000000\0");
        header[156] = b'0';
        header[257..263].copy_from_slice(b"ustar\0");
        header[263..265].copy_from_slice(b"00");
        let checksum: u32 = header.iter().map(|&byte| byte as u32).sum();
        let checksum_text = format!("{:06o}\0 ", checksum);
        header[148..156].copy_from_slice(checksum_text.as_bytes());
        header
    }

    fn build_tar_gz(files: &[(&str, &[u8])]) -> Vec<u8> {
        let mut tar = Vec::new();
        for (name, data) in files {
            tar.extend_from_slice(&tar_header(name, data.len()));
            tar.extend_from_slice(data);
            let pad = (512 - data.len() % 512) % 512;
            tar.extend(std::iter::repeat_n(0u8, pad));
        }
        tar.extend(std::iter::repeat_n(0u8, 1024));
        let mut encoder =
            flate2::write::GzEncoder::new(Vec::new(), flate2::Compression::default());
        encoder.write_all(&tar).unwrap();
        encoder.finish().unwrap()
    }

    fn png_bytes(width: u32, height: u32) -> Vec<u8> {
        let mut out = Vec::new();
        out.extend_from_slice(&[0x89, b'P', b'N', b'G', 0x0d, 0x0a, 0x1a, 0x0a]);
        out.extend_from_slice(&13u32.to_be_bytes());
        out.extend_from_slice(b"IHDR");
        out.extend_from_slice(&width.to_be_bytes());
        out.extend_from_slice(&height.to_be_bytes());
        out.extend_from_slice(&[8, 6, 0, 0, 0]);
        out.extend_from_slice(&[0, 0, 0, 0]);
        out
    }

    fn read_request(stream: &mut TcpStream) -> String {
        let mut reader = BufReader::new(stream.try_clone().expect("clone"));
        let mut text = String::new();
        let mut line = String::new();
        while reader.read_line(&mut line).unwrap_or(0) > 0 {
            text.push_str(&line);
            if line == "\r\n" {
                break;
            }
            line.clear();
        }
        text
    }

    fn start_server(
        routes: BTreeMap<String, Vec<u8>>,
    ) -> (String, mpsc::Receiver<String>, thread::JoinHandle<()>) {
        let listener = TcpListener::bind("127.0.0.1:0").expect("bind");
        let base = format!("http://{}", listener.local_addr().unwrap());
        let (tx, rx) = mpsc::channel();
        let handle = thread::spawn(move || {
            for _ in 0..64 {
                let Ok((mut stream, _)) = listener.accept() else {
                    break;
                };
                let request = read_request(&mut stream);
                let path = request
                    .lines()
                    .next()
                    .and_then(|line| line.split_whitespace().nth(1))
                    .unwrap_or("/")
                    .to_owned();
                let _ = tx.send(path.clone());
                let (status, reason, body) = match routes.get(&path) {
                    Some(body) => (200u16, "OK", body.clone()),
                    None => (404u16, "Not Found", b"not found".to_vec()),
                };
                let head = format!(
                    "HTTP/1.1 {status} {reason}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
                    body.len()
                );
                let _ = stream.write_all(head.as_bytes());
                let _ = stream.write_all(&body);
                let _ = stream.flush();
            }
        });
        (base, rx, handle)
    }

    fn drain(receiver: &mpsc::Receiver<String>) -> Vec<String> {
        let mut out = Vec::new();
        while let Ok(path) = receiver.try_recv() {
            out.push(path);
        }
        out
    }

    struct Fixture {
        root: PathBuf,
        game_dir: PathBuf,
        target_dir: PathBuf,
        engine_dir: PathBuf,
        cache_dir: PathBuf,
        state_path: PathBuf,
        ini_path: PathBuf,
        release_json: String,
        hd_packages_json: String,
        base_sha: String,
        patch_sha: String,
        engine_sha: String,
        requests: mpsc::Receiver<String>,
        _handle: thread::JoinHandle<()>,
    }

    impl Fixture {
        fn request(&self) -> InstallRequest {
            InstallRequest {
                game_dir: self.game_dir.clone(),
                target_dir: self.target_dir.clone(),
                engine_dir: self.engine_dir.clone(),
                cache_dir: self.cache_dir.clone(),
                state_path: self.state_path.clone(),
                scummvm_ini: self.ini_path.clone(),
                platform: "linux".to_owned(),
                release_json: self.release_json.clone(),
                hd_packages_json: self.hd_packages_json.clone(),
                download: DownloadOptions {
                    retries: 0,
                    timeout: Duration::from_secs(5),
                    user_agent: "test-agent".to_owned(),
                    retry_delay: Duration::from_millis(5),
                },
            }
        }
    }

    fn fixture(tag: &str) -> Fixture {
        let root = temp_dir(tag);
        let game_dir = root.join("game");
        let target_dir = root.join("install/hd");
        let engine_dir = root.join("install/engine");
        let cache_dir = root.join("cache");
        let state_path = root.join("install/comi-hd-state.json");
        let ini_path = root.join("scummvm.ini");
        fs::create_dir_all(&game_dir).unwrap();
        for name in game::REQUIRED_FILES {
            fs::write(game_dir.join(name), b"game").unwrap();
        }

        let background = png_bytes(1280, 960);
        let background2 = png_bytes(1280, 960);
        let object = png_bytes(256, 192);
        let object2 = png_bytes(256, 192);
        let base_zip = build_zip(&[
            ("hd/backgrounds/0001_start.png", background.as_slice()),
            ("hd/objects/obj_1.png", object.as_slice()),
        ]);
        let patch_bytes = patch_zip(&[
            ("hd/backgrounds/0002_room.png", background2.as_slice()),
            ("hd/objects/obj_2.png", object2.as_slice()),
            ("hd/note.txt", b"patched\n"),
        ]);
        let engine_bytes = build_tar_gz(&[("scummvm", b"#!/bin/sh\necho engine\n")]);
        let pipeline_bytes = b"pipeline".to_vec();
        let ffmpeg_bytes = b"ffmpeg".to_vec();

        let mut routes = BTreeMap::new();
        routes.insert("/engine-linux.tar.gz".to_owned(), engine_bytes.clone());
        routes.insert("/hd_base_v1.0.0.zip".to_owned(), base_zip.clone());
        routes.insert("/hd_patch_v1.0.1.zip".to_owned(), patch_bytes.clone());
        routes.insert("/pipeline-1.0.1.zip".to_owned(), pipeline_bytes.clone());
        routes.insert("/ffmpeg.bin".to_owned(), ffmpeg_bytes.clone());
        let (base, requests, handle) = start_server(routes);

        let launcher_asset = format!(
            r#"{{"url":"{base}/launcher.bin","size":4,"sha256":"{}"}}"#,
            patch::sha256_hex(b"laun")
        );
        let engine_asset = format!(
            r#"{{"url":"{base}/engine-linux.tar.gz","size":{},"sha256":"{}"}}"#,
            engine_bytes.len(),
            patch::sha256_hex(&engine_bytes)
        );
        let release_json = format!(
            r#"{{"schema":1,"launcher":{{"version":"0.1.0","assets":{{"linux":{launcher_asset}}}}},"engines":[{{"version":"v0.0.75","assets":{{"linux":{engine_asset}}}}}]}}"#
        );

        let base_sha = patch::sha256_hex(&base_zip);
        let patch_sha = patch::sha256_hex(&patch_bytes);
        let base_asset = format!(
            r#"{{"url":"{base}/hd_base_v1.0.0.zip","size":{},"sha256":"{base_sha}"}}"#,
            base_zip.len()
        );
        let patch_asset = format!(
            r#"{{"url":"{base}/hd_patch_v1.0.1.zip","size":{},"sha256":"{patch_sha}"}}"#,
            patch_bytes.len()
        );
        let pipeline_asset = format!(
            r#"{{"url":"{base}/pipeline-1.0.1.zip","size":{},"sha256":"{}"}}"#,
            pipeline_bytes.len(),
            patch::sha256_hex(&pipeline_bytes)
        );
        let ffmpeg_asset = format!(
            r#"{{"url":"{base}/ffmpeg.bin","size":{},"sha256":"{}"}}"#,
            ffmpeg_bytes.len(),
            patch::sha256_hex(&ffmpeg_bytes)
        );
        let hd_packages_json = format!(
            r#"{{"schema":1,"packages":[{{"id":"base-1.0.0","kind":"base","asset":{base_asset},"components":["backgrounds","objects"]}},{{"id":"pipeline-1.0.1","kind":"base","asset":{pipeline_asset},"components":["pipeline","ffmpeg"]}},{{"id":"ffmpeg-1.0.1","kind":"base","asset":{ffmpeg_asset},"components":["ffmpeg"]}},{{"id":"patch-1.0.1","kind":"patch","patch_from":"1.0.0","asset":{patch_asset},"components":["backgrounds"]}}]}}"#
        );

        Fixture {
            root,
            game_dir,
            target_dir,
            engine_dir,
            cache_dir,
            state_path,
            ini_path,
            release_json,
            hd_packages_json,
            base_sha,
            patch_sha,
            engine_sha: patch::sha256_hex(&engine_bytes),
            requests,
            _handle: handle,
        }
    }

    #[test]
    fn fresh_express_install_writes_pack_state_and_ini_and_only_fetches_express() {
        let fx = fixture("fresh");
        let req = fx.request();
        let mut phases = Vec::new();
        let report = install_express(&req, &mut |phase, _, _| phases.push(phase)).expect("install");
        let requests = drain(&fx.requests);
        assert_eq!(requests.len(), 3, "requests: {requests:?}");
        assert!(requests.iter().any(|path| path == "/engine-linux.tar.gz"));
        assert!(requests.iter().any(|path| path == "/hd_base_v1.0.0.zip"));
        assert!(requests.iter().any(|path| path == "/hd_patch_v1.0.1.zip"));
        assert!(requests
            .iter()
            .all(|path| !path.contains("pipeline") && !path.contains("ffmpeg")));
        assert_eq!(report.engine_version, "v0.0.75");
        assert_eq!(report.hd_version, "1.0.1");
        assert!(report.engine_downloaded);
        assert_eq!(report.downloaded_packages, vec!["base-1.0.0", "patch-1.0.1"]);
        assert_eq!(report.applied_patches, vec!["hd_patch_v1.0.1.zip"]);
        assert!(report.skipped_patches.is_empty());
        for phase in [
            Phase::ValidateGame,
            Phase::Engine,
            Phase::HdBase,
            Phase::HdPatches,
            Phase::PackCheck,
            Phase::State,
            Phase::Ini,
            Phase::Done,
        ] {
            assert!(phases.contains(&phase), "phase {} missing", phase.id());
        }
        assert!(fx.engine_dir.join("scummvm").is_file());
        assert!(fx.target_dir.join("backgrounds/0001_start.png").is_file());
        assert!(fx.target_dir.join("backgrounds/0002_room.png").is_file());
        assert!(fx.target_dir.join("objects/obj_1.png").is_file());
        assert!(fx.target_dir.join("objects/obj_2.png").is_file());
        assert_eq!(fs::read(fx.target_dir.join("note.txt")).unwrap(), b"patched\n");
        assert!(!fx.target_dir.join("SHA256SUMS").exists());

        let manifest = packcheck::read_hd_json(&fx.target_dir.join("hd.json")).unwrap();
        assert_eq!(manifest.version, "1.0.1");
        assert_eq!(manifest.engine_min, "v0.0.75");
        assert_eq!(manifest.scale, 4);
        assert_eq!(manifest.rooms, 2);
        assert_eq!(manifest.objects, 2);
        let checked = packcheck::check_pack(&fx.target_dir).unwrap();
        assert_eq!(checked.rooms, 2);
        assert_eq!(checked.objects, 2);

        let marker = fs::read_to_string(fx.target_dir.join(".patches")).unwrap();
        assert_eq!(
            marker.lines().collect::<Vec<_>>(),
            vec!["hd_patch_v1.0.1.zip"]
        );

        let doc = state::read_state(&fx.state_path).unwrap().expect("state");
        let hd_path = normalize_display(&fx.target_dir);
        assert_eq!(doc.hd_version, "1.0.1");
        assert_eq!(doc.engine_version, "v0.0.75");
        assert_eq!(doc.hd_path.as_deref(), Some(hd_path.as_str()));
        assert_eq!(
            doc.components,
            vec!["engine", "hd-express", "backgrounds", "objects"]
        );
        assert_eq!(doc.patches, vec!["hd_patch_v1.0.1.zip"]);

        let ini = fs::read_to_string(&fx.ini_path).unwrap();
        assert!(ini.contains("[comi]\n"));
        assert!(ini.contains("hd_enabled=true\n"));
        assert!(ini.contains(&format!("hd_path={hd_path}\n")));
        assert!(ini.contains("hq_music=true\n"));
        assert!(!fx.state_path.with_extension("lock").exists());
        let _ = fs::remove_dir_all(&fx.root);
    }

    #[test]
    fn second_run_downloads_nothing_applies_zero_patches_and_preserves_ini() {
        let fx = fixture("second");
        let req = fx.request();
        fs::write(
            &fx.ini_path,
            "[scummvm]\nlastused=comi\n\n[other]\nkey=value\n",
        )
        .unwrap();
        install_express(&req, &mut |_, _, _| {}).expect("first install");
        let _ = drain(&fx.requests);
        let state_before = fs::read(&fx.state_path).unwrap();
        let marker_before = fs::read(fx.target_dir.join(".patches")).unwrap();
        let hd_json_before = fs::read(fx.target_dir.join("hd.json")).unwrap();
        let ini_before = fs::read(&fx.ini_path).unwrap();
        fs::write(fx.engine_dir.join("scummvm"), b"kept engineer binary").unwrap();

        let report = install_express(&req, &mut |_, _, _| {}).expect("second install");
        let second_requests = drain(&fx.requests);
        assert!(
            second_requests.is_empty(),
            "second run fetched {second_requests:?}"
        );
        assert!(!report.engine_downloaded);
        assert!(report.downloaded_packages.is_empty());
        assert!(report.applied_patches.is_empty());
        assert_eq!(report.skipped_patches, vec!["hd_patch_v1.0.1.zip"]);
        assert_eq!(fs::read(&fx.state_path).unwrap(), state_before);
        assert_eq!(
            fs::read(fx.target_dir.join(".patches")).unwrap(),
            marker_before
        );
        assert_eq!(
            fs::read(fx.target_dir.join("hd.json")).unwrap(),
            hd_json_before
        );
        assert_eq!(fs::read(&fx.ini_path).unwrap(), ini_before);
        assert_eq!(
            fs::read(fx.engine_dir.join("scummvm")).unwrap(),
            b"kept engineer binary"
        );

        let ini = String::from_utf8(ini_before).unwrap();
        assert!(ini.contains("[scummvm]\nlastused=comi\n"));
        assert!(ini.contains("[other]\nkey=value\n"));
        assert!(ini.contains("[comi]\n"));
        assert!(ini.contains("hd_enabled=true\n"));
        assert!(ini.contains("hq_music=true\n"));
        assert_eq!(ini.matches("[comi]").count(), 1);
        let _ = fs::remove_dir_all(&fx.root);
    }

    #[test]
    fn wrong_patch_sha_aborts_cleanly_without_target_or_state() {
        let fx = fixture("bad-patch-fresh");
        let mut req = fx.request();
        let bad = "0".repeat(64);
        req.hd_packages_json = req.hd_packages_json.replace(&fx.patch_sha, &bad);
        let err = install_express(&req, &mut |_, _, _| {}).unwrap_err();
        assert!(err.contains("sha256"), "{err}");
        assert!(err.contains("patch-1.0.1"), "{err}");
        assert!(!fx.target_dir.exists(), "target must not exist");
        assert!(!fx.state_path.exists(), "state must not exist");
        assert!(!fx.ini_path.exists(), "ini must not exist");
        let stray_stage = fs::read_dir(&fx.root)
            .unwrap()
            .flatten()
            .any(|entry| {
                entry
                    .file_name()
                    .to_string_lossy()
                    .starts_with(".comi-hd-stage")
            });
        assert!(!stray_stage, "staging folder left behind");
        assert!(!fx.state_path.with_extension("lock").exists());
        let _ = fs::remove_dir_all(&fx.root);
    }

    #[test]
    fn wrong_patch_sha_on_existing_target_keeps_old_files_state_and_ini() {
        let fx = fixture("bad-patch-existing");
        fs::create_dir_all(&fx.target_dir).unwrap();
        fs::write(fx.target_dir.join("keep.txt"), b"keep me").unwrap();
        let old_state = StateDoc {
            schema: state::SCHEMA,
            launcher_version: "0.1.0".to_owned(),
            engine_version: "v0.0.1".to_owned(),
            engine_file_hashes: BTreeMap::new(),
            hd_version: "0.9.0".to_owned(),
            hd_path: Some(normalize_display(&fx.target_dir)),
            components: vec!["engine".to_owned()],
            patches: Vec::new(),
            official_build: true,
            engine_channel: None,
            language: None,
            install_dir: None,
            game_dir: None,
            hd_base_version: None,
            package_cache: None,
            last_check: None,
        };
        state::write_state_atomic(&fx.state_path, &old_state).unwrap();
        fs::write(&fx.ini_path, "[comi]\nhd_enabled=false\n").unwrap();
        let state_before = fs::read(&fx.state_path).unwrap();
        let ini_before = fs::read(&fx.ini_path).unwrap();

        let mut req = fx.request();
        req.hd_packages_json = req
            .hd_packages_json
            .replace(&fx.patch_sha, &"f".repeat(64));
        let err = install_express(&req, &mut |_, _, _| {}).unwrap_err();
        assert!(err.contains("sha256"), "{err}");
        assert_eq!(fs::read(fx.target_dir.join("keep.txt")).unwrap(), b"keep me");
        assert!(!fx.target_dir.join("backgrounds").exists());
        assert!(!fx.target_dir.join(".patches").exists());
        assert_eq!(fs::read(&fx.state_path).unwrap(), state_before);
        assert_eq!(fs::read(&fx.ini_path).unwrap(), ini_before);
        let _ = fs::remove_dir_all(&fx.root);
    }

    #[test]
    fn wrong_base_sha_aborts_before_downloading_patch_or_touching_target() {
        let fx = fixture("bad-base");
        let mut req = fx.request();
        req.hd_packages_json = req.hd_packages_json.replace(&fx.base_sha, &"1".repeat(64));
        let err = install_express(&req, &mut |_, _, _| {}).unwrap_err();
        assert!(err.contains("sha256"), "{err}");
        assert!(err.contains("base-1.0.0"), "{err}");
        assert!(!fx.target_dir.exists());
        assert!(!fx.state_path.exists());
        assert!(!fx.ini_path.exists());
        let requests = drain(&fx.requests);
        assert!(requests.iter().any(|path| path == "/hd_base_v1.0.0.zip"));
        assert!(!requests.iter().any(|path| path == "/hd_patch_v1.0.1.zip"));
        let _ = fs::remove_dir_all(&fx.root);
    }

    #[test]
    fn wrong_engine_sha_aborts_before_target_state_or_ini() {
        let fx = fixture("bad-engine");
        let mut req = fx.request();
        req.release_json = req.release_json.replace(&fx.engine_sha, &"2".repeat(64));
        let err = install_express(&req, &mut |_, _, _| {}).unwrap_err();
        assert!(err.contains("sha256"), "{err}");
        assert!(err.contains("engine"), "{err}");
        assert!(!fx.target_dir.exists());
        assert!(!fx.state_path.exists());
        assert!(!fx.ini_path.exists());
        let _ = fs::remove_dir_all(&fx.root);
    }

    #[test]
    fn missing_game_files_are_named_and_nothing_is_fetched() {
        let fx = fixture("missing-game");
        fs::remove_file(fx.game_dir.join("RESOURCE")).unwrap();
        let req = fx.request();
        let calls = std::cell::Cell::new(0u32);
        let mut fetch = |_: &str, _: &Path, _: u64, _: &str| -> Result<(), String> {
            calls.set(calls.get() + 1);
            Err("no network allowed".to_owned())
        };
        let err = install_express_with(&req, &mut fetch, &mut |_, _, _| {}).unwrap_err();
        assert!(err.contains("RESOURCE"), "{err}");
        for other in game::REQUIRED_FILES {
            if other != "RESOURCE" {
                assert!(!err.contains(other), "unexpected {other} in {err}");
            }
        }
        assert_eq!(calls.get(), 0);
        assert!(!fx.target_dir.exists());
        assert!(!fx.state_path.exists());
        let _ = fs::remove_dir_all(&fx.root);
    }

    #[test]
    fn render_scummvm_ini_updates_comi_keys_and_preserves_other_sections() {
        let existing = "[scummvm]\nlastused=comi\n\n[comi]\npath=/games/COMI\nhd_enabled=false\nhq_music=false\ncustom=1\n\n[other]\nkey=value\n";
        let out = render_scummvm_ini(existing, "/tmp/hd");
        assert!(out.contains("[scummvm]\nlastused=comi\n"));
        assert!(out.contains("path=/games/COMI\n"));
        assert!(out.contains("custom=1\n"));
        assert!(out.contains("[other]\nkey=value\n"));
        assert!(out.contains("hd_enabled=true\n"));
        assert!(out.contains("hd_path=/tmp/hd\n"));
        assert!(out.contains("hq_music=true\n"));
        assert!(!out.contains("hd_enabled=false"));
        assert!(!out.contains("hq_music=false"));
        assert_eq!(out.matches("hd_enabled=").count(), 1);
        assert_eq!(out.matches("hd_path=").count(), 1);
        assert_eq!(out.matches("hq_music=").count(), 1);
        assert_eq!(out.matches("[comi]").count(), 1);
        assert_eq!(render_scummvm_ini(&out, "/tmp/hd"), out);
    }

    #[test]
    fn render_scummvm_ini_creates_section_for_empty_and_no_trailing_newline() {
        let out = render_scummvm_ini("", "/x/hd");
        assert_eq!(
            out,
            "[comi]\nhd_enabled=true\nhd_path=/x/hd\nhq_music=true\n"
        );
        let out2 = render_scummvm_ini("[scummvm]\nfoo=bar", "/x/hd");
        assert!(out2.starts_with("[scummvm]\nfoo=bar\n"));
        assert!(out2.contains("[comi]\n"));
        assert_eq!(render_scummvm_ini(&out2, "/x/hd"), out2);
    }

    #[test]
    fn express_selection_skips_pipeline_and_ffmpeg_and_derives_version() {
        let fx = fixture("select");
        let parsed = manifest::parse_hd_packages(&fx.hd_packages_json).unwrap();
        let selected = select_express_packages(&parsed);
        let ids: Vec<&str> = selected.iter().map(|package| package.id.as_str()).collect();
        assert_eq!(ids, vec!["base-1.0.0", "patch-1.0.1"]);
        assert_eq!(derive_hd_version(&selected), "1.0.1");
        assert_eq!(derive_version("base-1.0.0"), "1.0.0");
        assert_eq!(derive_version("hd_assets_v1.0.11"), "1.0.11");
        assert_eq!(derive_version("custom"), "custom");
        let _ = fs::remove_dir_all(&fx.root);
    }

    #[test]
    fn corrupt_cached_patch_is_reloaded_and_verified() {
        let fx = fixture("corrupt-cache");
        let req = fx.request();
        let parsed = manifest::parse_hd_packages(&req.hd_packages_json).unwrap();
        let patch_pkg = parsed
            .packages
            .iter()
            .find(|package| package.id == "patch-1.0.1")
            .unwrap();
        let cache_path = package_cache_path(&req.cache_dir, patch_pkg);
        fs::create_dir_all(cache_path.parent().unwrap()).unwrap();
        fs::write(&cache_path, b"corrupt bytes").unwrap();

        let report = install_express(&req, &mut |_, _, _| {}).unwrap();
        assert_eq!(report.applied_patches, vec!["hd_patch_v1.0.1.zip"]);
        assert_eq!(fs::read(&cache_path).unwrap().len() as u64, patch_pkg.asset.size);
        assert_eq!(sha256_file(&cache_path).unwrap(), patch_pkg.asset.sha256);
        let requests = drain(&fx.requests);
        assert!(requests.iter().any(|path| path == "/hd_patch_v1.0.1.zip"));
        let _ = fs::remove_dir_all(&fx.root);
    }

    fn write_png(path: &Path, width: u32, height: u32) {
        if let Some(parent) = path.parent() {
            fs::create_dir_all(parent).unwrap();
        }
        fs::write(path, png_bytes(width, height)).unwrap();
    }

    fn tree_rel_paths(root: &Path) -> BTreeSet<String> {
        fn walk(base: &Path, dir: &Path, out: &mut BTreeSet<String>) {
            for entry in fs::read_dir(dir).unwrap() {
                let path = entry.unwrap().path();
                let rel = path
                    .strip_prefix(base)
                    .unwrap()
                    .to_string_lossy()
                    .into_owned();
                out.insert(rel);
                if path.is_dir() {
                    walk(base, &path, out);
                }
            }
        }
        let mut out = BTreeSet::new();
        walk(root, root, &mut out);
        out
    }

    #[test]
    fn byod_check_writes_hd_json_without_any_extraction_or_upscaling() {
        let dir = temp_dir("byod");
        let pack = dir.join("own_hd");
        write_png(&pack.join("backgrounds/0001_start.png"), 1280, 960);
        write_png(&pack.join("backgrounds/0002_room.png"), 1280, 960);
        write_png(&pack.join("objects/obj_1.png"), 256, 192);
        let before = tree_rel_paths(&pack);

        let report = install_byod_pack(&pack).unwrap();
        assert_eq!(report.rooms, 2);
        assert_eq!(report.objects, 1);
        assert_eq!(report.scale, 4);
        assert_eq!(report.hd_json, pack.join("hd.json"));
        assert!(pack.join("hd.json").is_file());
        let checked = packcheck::check_pack(&pack).unwrap();
        assert_eq!(checked.rooms, report.rooms);
        assert_eq!(checked.objects, report.objects);
        let manifest = packcheck::read_hd_json(&pack.join("hd.json")).unwrap();
        assert_eq!(manifest.rooms, 2);
        assert_eq!(manifest.objects, 1);

        // Only hd.json may be added: no extraction or upscaling outputs appear.
        let added: Vec<String> = tree_rel_paths(&pack)
            .difference(&before)
            .cloned()
            .collect();
        assert_eq!(added, vec!["hd.json".to_owned()]);
        for forbidden in ["costumes", "videos", "upscale", ".patches"] {
            assert!(
                !pack.join(forbidden).exists(),
                "unexpected artifact {forbidden} from extraction/upscaling"
            );
        }

        let bad = dir.join("missing_objects");
        write_png(&bad.join("backgrounds/0001_start.png"), 1280, 960);
        let bad_before = tree_rel_paths(&bad);
        let err = install_byod_pack(&bad).unwrap_err();
        assert!(err.contains("objects"), "{err}");
        assert!(!bad.join("hd.json").exists());
        assert_eq!(tree_rel_paths(&bad), bad_before);

        let broken = dir.join("broken_png");
        fs::create_dir_all(broken.join("backgrounds")).unwrap();
        fs::write(broken.join("backgrounds/0001_start.png"), b"not a png").unwrap();
        write_png(&broken.join("objects/obj_1.png"), 256, 192);
        let err = install_byod_pack(&broken).unwrap_err();
        assert!(err.contains("backgrounds"), "{err}");
        assert!(err.contains("invalid PNG"), "{err}");
        assert!(!broken.join("hd.json").exists());

        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn ini_hd_path_with_hd_json_is_used_as_install_target() {
        let fx = fixture("ini-target");
        let ini_target = fx.root.join("ini-hd");
        fs::create_dir_all(&ini_target).unwrap();
        fs::write(ini_target.join("hd.json"), b"{}").unwrap();
        fs::write(
            &fx.ini_path,
            format!("[comi]\nhd_path={}\n", ini_target.display()),
        )
        .unwrap();
        let req = fx.request();
        assert_ne!(req.target_dir, ini_target);

        let report = install_express(&req, &mut |_, _, _| {}).expect("install");
        let expected = normalize_display(&ini_target);
        assert_eq!(report.hd_path, expected);
        assert!(ini_target.join("backgrounds/0001_start.png").is_file());
        assert!(ini_target.join("hd.json").is_file());
        assert!(
            !req.target_dir.exists(),
            "requested target must stay untouched"
        );
        let doc = state::read_state(&fx.state_path).unwrap().expect("state");
        assert_eq!(doc.hd_path.as_deref(), Some(expected.as_str()));
        let ini = fs::read_to_string(&fx.ini_path).unwrap();
        assert!(ini.contains(&format!("hd_path={expected}\n")));
        let _ = fs::remove_dir_all(&fx.root);
    }

    #[test]
    fn ini_hd_path_missing_or_without_hd_json_falls_back_to_requested_target() {
        for (tag, create_dir) in [("ini-missing", false), ("ini-no-hd-json", true)] {
            let fx = fixture(tag);
            let ini_target = fx.root.join("ini-hd");
            if create_dir {
                fs::create_dir_all(&ini_target).unwrap();
            }
            fs::write(
                &fx.ini_path,
                format!("[comi]\nhd_path={}\n", ini_target.display()),
            )
            .unwrap();
            let req = fx.request();

            let report = install_express(&req, &mut |_, _, _| {}).expect("install");
            let expected = normalize_display(&req.target_dir);
            assert_eq!(report.hd_path, expected);
            assert!(fx.target_dir.join("backgrounds/0001_start.png").is_file());
            assert!(!ini_target.join("hd.json").exists());
            let doc = state::read_state(&fx.state_path).unwrap().expect("state");
            assert_eq!(doc.hd_path.as_deref(), Some(expected.as_str()));
            let ini = fs::read_to_string(&fx.ini_path).unwrap();
            assert!(ini.contains(&format!("hd_path={expected}\n")));
            let _ = fs::remove_dir_all(&fx.root);
        }
    }

    #[test]
    fn broken_ini_falls_back_to_requested_target() {
        let fx = fixture("ini-broken");
        fs::write(&fx.ini_path, "[comi\nhd_path=/tmp/whatever\n").unwrap();
        let req = fx.request();

        let report = install_express(&req, &mut |_, _, _| {}).expect("install");
        let expected = normalize_display(&req.target_dir);
        assert_eq!(report.hd_path, expected);
        assert!(fx.target_dir.join("hd.json").is_file());
        let doc = state::read_state(&fx.state_path).unwrap().expect("state");
        assert_eq!(doc.hd_path.as_deref(), Some(expected.as_str()));
        let ini = fs::read_to_string(&fx.ini_path).unwrap();
        assert!(ini.contains(&format!("hd_path={expected}\n")));
        let _ = fs::remove_dir_all(&fx.root);
    }
}
