//! CD-Musik-Import: OST-Ordner und Cue-Map lesen, Abdeckung der Cues
//! berechnen, ffmpeg bei Bedarf ueber `Feature::MusicFfmpeg` sicherstellen und
//! `tools/music_map/convert_ost.py` als Kindprozess starten.

use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

use super::components::{self, Component, ComponentSpec, Feature};
use super::json;
use super::state::{self, MusicState};

pub const MUSIC_MAP_REL_PATH: &str = "tools/music_map/hq_music_map.json";
pub const CONVERT_SCRIPT_REL_PATH: &str = "tools/music_map/convert_ost.py";

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct MusicCoverage {
    pub total: usize,
    pub covered: usize,
    pub missing: usize,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct MusicRequest {
    pub map_path: PathBuf,
    pub script_path: PathBuf,
    pub ost_dir: PathBuf,
    pub game_dir: PathBuf,
    pub state_path: PathBuf,
    pub cache_dir: PathBuf,
    pub ffmpeg_specs: Vec<ComponentSpec>,
    pub python: PathBuf,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct MusicImportReport {
    pub coverage: MusicCoverage,
    pub state: MusicState,
    pub output: String,
}

impl MusicImportReport {
    pub fn summary(&self) -> String {
        format!(
            "Musik-Import fertig: {} von {} Cues abgedeckt ({} fehlen).",
            self.state.covered, self.state.total, self.state.missing
        )
    }
}

pub fn parse_map(text: &str) -> Result<BTreeMap<String, String>, String> {
    let root = json::parse(text).map_err(|e| format!("music map: {e}"))?;
    let entries = root.fields().map_err(|e| format!("music map: {e}"))?;
    let mut cues = BTreeMap::new();
    for (cue, value) in entries {
        value
            .fields()
            .map_err(|e| format!("music map: cue {cue}: {e}"))?;
        let ost = value
            .str_field("ost")
            .map(str::trim)
            .filter(|ost| !ost.is_empty())
            .ok_or_else(|| format!("music map: cue {cue}: missing or empty `ost`"))?;
        cues.insert(cue.clone(), ost.to_owned());
    }
    Ok(cues)
}

pub fn read_map(path: &Path) -> Result<BTreeMap<String, String>, String> {
    let text = std::fs::read_to_string(path)
        .map_err(|e| format!("music map: cannot read {}: {e}", path.display()))?;
    parse_map(&text)
}

pub fn ost_source_for(ost_dir: &Path, ost_wav: &str) -> Option<PathBuf> {
    let base = ost_wav.strip_prefix("ost_").unwrap_or(ost_wav);
    let base = base.strip_suffix(".wav").unwrap_or(base);
    let underscore = base.to_owned();
    let spaced = underscore.replace('_', " ");
    for candidate in [underscore, spaced] {
        for ext in [".flac", ".FLAC", ".mp3", ".MP3"] {
            let path = ost_dir.join(format!("{candidate}{ext}"));
            if path.is_file() {
                return Some(path);
            }
        }
    }
    None
}

pub fn analyze_coverage(cues: &BTreeMap<String, String>, ost_dir: &Path) -> MusicCoverage {
    let covered = cues
        .values()
        .filter(|ost| ost_source_for(ost_dir, ost).is_some())
        .count();
    let total = cues.len();
    MusicCoverage {
        total,
        covered,
        missing: total - covered,
    }
}

pub fn ensure_ffmpeg(
    cache_dir: &Path,
    specs: &[ComponentSpec],
    fetch: &mut dyn FnMut(&ComponentSpec, &Path) -> Result<(), String>,
) -> Result<Vec<PathBuf>, String> {
    components::ensure_feature(cache_dir, Feature::MusicFfmpeg, specs, fetch)?;
    let mut dirs = Vec::new();
    for spec in specs.iter().filter(|spec| spec.component == Component::Ffmpeg) {
        let path = components::component_path(cache_dir, spec);
        let Some(parent) = path.parent() else {
            continue;
        };
        if !dirs.iter().any(|dir: &PathBuf| dir.as_path() == parent) {
            dirs.push(parent.to_path_buf());
        }
    }
    if dirs.is_empty() {
        return Err("music import: no ffmpeg cache path".to_owned());
    }
    Ok(dirs)
}

fn run_convert_ost(request: &MusicRequest, ffmpeg_dirs: &[PathBuf]) -> Result<String, String> {
    let mut paths = ffmpeg_dirs.to_vec();
    if let Some(existing) = std::env::var_os("PATH") {
        paths.extend(std::env::split_paths(&existing));
    }
    let path_env = std::env::join_paths(&paths)
        .map_err(|e| format!("music import: invalid PATH for ffmpeg: {e}"))?;
    let output = Command::new(&request.python)
        .arg(&request.script_path)
        .arg(&request.ost_dir)
        .arg(&request.game_dir)
        .env("PATH", path_env)
        .stdin(Stdio::null())
        .output()
        .map_err(|e| {
            format!(
                "music import: cannot start {}: {e}",
                request.python.display()
            )
        })?;
    let stdout = String::from_utf8_lossy(&output.stdout).trim().to_owned();
    let stderr = String::from_utf8_lossy(&output.stderr).trim().to_owned();
    if output.status.success() {
        Ok(if stdout.is_empty() { stderr } else { stdout })
    } else {
        let code = output
            .status
            .code()
            .map(|code| code.to_string())
            .unwrap_or_else(|| "signal".to_owned());
        let detail = if stderr.is_empty() { &stdout } else { &stderr };
        Err(format!(
            "music import: convert_ost.py failed (exit {code}): {detail}"
        ))
    }
}

pub fn import_ost(
    request: &MusicRequest,
    fetch: &mut dyn FnMut(&ComponentSpec, &Path) -> Result<(), String>,
) -> Result<MusicImportReport, String> {
    if !request.ost_dir.is_dir() {
        return Err(format!(
            "music import: OST folder not found: {}",
            request.ost_dir.display()
        ));
    }
    if !request.game_dir.is_dir() {
        return Err(format!(
            "music import: game folder not found: {}",
            request.game_dir.display()
        ));
    }
    if !request.script_path.is_file() {
        return Err(format!(
            "music import: convert_ost.py not found: {}",
            request.script_path.display()
        ));
    }
    let cues = read_map(&request.map_path)?;
    let coverage = analyze_coverage(&cues, &request.ost_dir);
    let ffmpeg_dirs = ensure_ffmpeg(&request.cache_dir, &request.ffmpeg_specs, fetch)?;
    let output = run_convert_ost(request, &ffmpeg_dirs)?;
    let music = MusicState {
        status: "konvertiert".to_owned(),
        covered: coverage.covered,
        missing: coverage.missing,
        total: coverage.total,
        ost_dir: Some(request.ost_dir.to_string_lossy().into_owned()),
    };
    state::write_music_state(&request.state_path, &music)?;
    Ok(MusicImportReport {
        coverage,
        state: music,
        output,
    })
}

pub fn current_platform() -> &'static str {
    if cfg!(target_os = "windows") {
        "windows"
    } else if cfg!(target_os = "macos") {
        "macos"
    } else {
        "linux"
    }
}

pub fn load_ffmpeg_specs(manifest_path: &Path) -> Result<Vec<ComponentSpec>, String> {
    let manifest = components::load_pipeline_components_file(manifest_path)?;
    components::feature_specs(&manifest, Feature::MusicFfmpeg, current_platform(), &[])
}

pub fn repo_root() -> PathBuf {
    let marker = Path::new("tools").join("music_map").join("hq_music_map.json");
    let manifest = Path::new("setup_wizard").join("pipeline_components.json");
    if let Ok(exe) = std::env::current_exe() {
        for dir in exe.ancestors().skip(1) {
            if dir.join(&marker).is_file() && dir.join(&manifest).is_file() {
                return dir.to_path_buf();
            }
        }
    }
    if let Ok(cwd) = std::env::current_dir() {
        for dir in cwd.ancestors() {
            if dir.join(&marker).is_file() && dir.join(&manifest).is_file() {
                return dir.to_path_buf();
            }
        }
    }
    PathBuf::from(".")
}

pub fn default_python() -> PathBuf {
    if cfg!(target_os = "windows") {
        PathBuf::from("python")
    } else {
        PathBuf::from("python3")
    }
}
