//! App shell: pages, demo stages, navigation and the outer window layout.

use std::collections::{BTreeMap, BTreeSet};
use rune::{Cx, El, col, el, row, text};

use comi_hd_launcher::i18n::{self, Language};
use crate::screens;
use crate::services::platform_caps::Platform;
use crate::theme;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Page {
    #[default]
    Home,
    Setup,
    Packs,
    Upscaler,
    Extras,
    Settings,
    Update,
    Logs,
    Versions,
    Engine,
    Build,
}

impl Page {
    pub const ALL: [Page; 11] = [
        Page::Home,
        Page::Setup,
        Page::Packs,
        Page::Upscaler,
        Page::Extras,
        Page::Settings,
        Page::Update,
        Page::Logs,
        Page::Versions,
        Page::Engine,
        Page::Build,
    ];

    pub fn available_on(self, platform: Platform) -> bool {
        let caps = platform.capabilities();
        match self {
            Self::Upscaler => caps.full_upscaler,
            Self::Extras => caps.local_videos || caps.music_conversion,
            Self::Build => caps.self_build,
            _ => true,
        }
    }

    pub fn all_for(platform: Platform) -> Vec<Self> {
        Self::ALL
            .into_iter()
            .filter(|page| page.available_on(platform))
            .collect()
    }

    pub fn parse(value: &str) -> Result<Self, String> {
        match value {
            "home" => Ok(Self::Home),
            "setup" => Ok(Self::Setup),
            "packs" => Ok(Self::Packs),
            "upscaler" => Ok(Self::Upscaler),
            "extras" => Ok(Self::Extras),
            "settings" => Ok(Self::Settings),
            "update" => Ok(Self::Update),
            "logs" => Ok(Self::Logs),
            "versions" => Ok(Self::Versions),
            "engine" => Ok(Self::Engine),
            "build" => Ok(Self::Build),
            other => Err(format!(
                "unknown page {other:?}; supported pages: home, setup, packs, upscaler, extras, settings, update, logs, versions, engine, build"
            )),
        }
    }

    pub fn id(self) -> &'static str {
        match self {
            Self::Home => "home",
            Self::Setup => "setup",
            Self::Packs => "packs",
            Self::Upscaler => "upscaler",
            Self::Extras => "extras",
            Self::Settings => "settings",
            Self::Update => "update",
            Self::Logs => "logs",
            Self::Versions => "versions",
            Self::Engine => "engine",
            Self::Build => "build",
        }
    }

    pub fn title_key(self) -> &'static str {
        match self {
            Self::Home => "page.home",
            Self::Setup => "page.setup",
            Self::Packs => "page.packs",
            Self::Upscaler => "page.upscaler",
            Self::Extras => "page.extras",
            Self::Settings => "page.settings",
            Self::Update => "page.update",
            Self::Logs => "page.logs",
            Self::Versions => "page.versions",
            Self::Engine => "page.engine",
            Self::Build => "page.build",
        }
    }

    pub fn title(self, language: Language) -> &'static str {
        i18n::t(language, self.title_key())
    }

    pub fn nav_key(self) -> &'static str {
        match self {
            Self::Home => "nav-home",
            Self::Setup => "nav-setup",
            Self::Packs => "nav-packs",
            Self::Upscaler => "nav-upscaler",
            Self::Extras => "nav-extras",
            Self::Settings => "nav-settings",
            Self::Update => "nav-update",
            Self::Logs => "nav-logs",
            Self::Versions => "nav-versions",
            Self::Engine => "nav-engine",
            Self::Build => "nav-build",
        }
    }

    pub fn nav_translation_key(self) -> &'static str {
        match self {
            Self::Home => "nav.home",
            Self::Setup => "nav.setup",
            Self::Packs => "nav.packs",
            Self::Upscaler => "nav.upscaler",
            Self::Extras => "nav.extras",
            Self::Settings => "nav.settings",
            Self::Update => "nav.update",
            Self::Logs => "nav.logs",
            Self::Versions => "nav.versions",
            Self::Engine => "nav.engine",
            Self::Build => "nav.build",
        }
    }
}

/// Demo stage for the screens: empty, running, error, success, disabled.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Stage {
    #[default]
    Empty,
    Running,
    Error,
    Success,
    Disabled,
    Aborted,
}

impl Stage {
    pub const ALL: [Stage; 6] = [
        Stage::Empty,
        Stage::Running,
        Stage::Error,
        Stage::Success,
        Stage::Disabled,
        Stage::Aborted,
    ];

    pub fn parse(value: &str) -> Result<Self, String> {
        match value {
            "empty" => Ok(Self::Empty),
            "running" => Ok(Self::Running),
            "error" => Ok(Self::Error),
            "success" => Ok(Self::Success),
            "disabled" => Ok(Self::Disabled),
            "aborted" => Ok(Self::Aborted),
            other => Err(format!(
                "unknown state {other:?}; supported states: empty, running, error, success, disabled, aborted"
            )),
        }
    }

    pub fn id(self) -> &'static str {
        match self {
            Self::Empty => "empty",
            Self::Running => "running",
            Self::Error => "error",
            Self::Success => "success",
            Self::Disabled => "disabled",
            Self::Aborted => "aborted",
        }
    }

    pub fn badge(self) -> &'static str {
        match self {
            Self::Empty => "Leer",
            Self::Running => "Läuft",
            Self::Error => "Fehler",
            Self::Success => "Fertig",
            Self::Disabled => "Gesperrt",
            Self::Aborted => "Abgebrochen",
        }
    }
}

#[derive(Clone)]
pub struct EngineLaunch {
    inner: std::sync::Arc<std::sync::Mutex<EngineLaunchState>>,
}

struct EngineLaunchState {
    session: Option<crate::services::engine::EngineSession>,
    attempted: bool,
}

impl std::fmt::Debug for EngineLaunch {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("EngineLaunch")
    }
}

impl PartialEq for EngineLaunch {
    fn eq(&self, other: &Self) -> bool {
        std::sync::Arc::ptr_eq(&self.inner, &other.inner)
    }
}

impl Eq for EngineLaunch {}

impl EngineLaunch {
    fn new() -> Self {
        Self {
            inner: std::sync::Arc::new(std::sync::Mutex::new(EngineLaunchState {
                session: None,
                attempted: false,
            })),
        }
    }
}

/// Live state for the engine version screen. The catalog and the on-disk
/// locations come from the real installation; `switch_engine` is called by the
/// screen action below, `start` by the home screen's play button.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct EngineUi {
    pub catalog: crate::services::engine_versions::EngineCatalog,
    pub catalog_error: Option<String>,
    pub platform: String,
    pub engine_dir: std::path::PathBuf,
    pub cache_dir: std::path::PathBuf,
    pub state_path: std::path::PathBuf,
    pub game_dir: Option<std::path::PathBuf>,
    pub installed_version: Option<String>,
    pub selected_version: Option<String>,
    pub report: Option<crate::services::engine_versions::EngineSwitchReport>,
    pub error: Option<String>,
    pub launch: EngineLaunch,
}

fn engine_game_dir(
    state_path: &std::path::Path,
    engine_dir: &std::path::Path,
) -> Option<std::path::PathBuf> {
    if let Ok(Some(doc)) = crate::services::state::read_state(state_path) {
        if let Some(hd_path) = doc.hd_path.as_deref().map(str::trim).filter(|v| !v.is_empty()) {
            let path = std::path::PathBuf::from(hd_path);
            let is_hd = path
                .file_name()
                .and_then(|name| name.to_str())
                .map(|name| name.eq_ignore_ascii_case("hd"))
                .unwrap_or(false);
            if is_hd {
                if let Some(parent) = path.parent().filter(|p| !p.as_os_str().is_empty()) {
                    return Some(parent.to_path_buf());
                }
            }
            return Some(path);
        }
    }
    let ini_path = engine_dir.join("scummvm.ini");
    if let Ok(Some(ini)) = crate::services::engine::read_scummvm_ini(&ini_path) {
        if let Some((_, value)) = ini
            .other
            .iter()
            .find(|(key, _)| key.eq_ignore_ascii_case("path"))
        {
            let trimmed = value.trim();
            if !trimmed.is_empty() {
                return Some(std::path::PathBuf::from(trimmed));
            }
        }
    }
    None
}

fn engine_binary_path(engine_dir: &std::path::Path) -> std::path::PathBuf {
    #[cfg(windows)]
    {
        engine_dir.join("scummvm.exe")
    }
    #[cfg(not(windows))]
    {
        engine_dir.join("scummvm")
    }
}

fn host_engine_platform() -> String {
    if cfg!(target_os = "windows") {
        "windows".to_owned()
    } else if cfg!(target_os = "macos") {
        "macos-arm64".to_owned()
    } else {
        "linux".to_owned()
    }
}

impl EngineUi {
    fn production() -> Self {
        use crate::services::engine_versions::{self, EngineCatalog};
        let install_dir = std::env::current_exe()
            .ok()
            .and_then(|exe| exe.parent().map(|p| p.to_path_buf()))
            .unwrap_or_else(|| std::path::PathBuf::from("."));
        let engine_dir = install_dir.clone();
        let state_path = engine_dir.join("comi-hd-state.json");
        let game_dir = engine_game_dir(&state_path, &engine_dir);
        let cache_dir = crate::services::components::default_cache_dir()
            .unwrap_or_else(|| engine_dir.join("cache"));
        let mut candidates = vec![
            engine_versions::cache_file(&cache_dir),
            engine_dir.join(engine_versions::CATALOG_FILE),
        ];
        if let Ok(cwd) = std::env::current_dir() {
            candidates.push(cwd.join(engine_versions::CATALOG_FILE));
        }
        let (catalog, catalog_error) = match candidates
            .iter()
            .find(|path| path.is_file())
        {
            Some(path) => match engine_versions::load_catalog_file(path) {
                Ok(catalog) => (catalog, None),
                Err(err) => (
                    EngineCatalog {
                        schema: engine_versions::SCHEMA,
                        releases: Vec::new(),
                    },
                    Some(err),
                ),
            },
            None => (
                EngineCatalog {
                    schema: engine_versions::SCHEMA,
                    releases: Vec::new(),
                },
                Some(format!(
                    "engine catalog: no {} found",
                    engine_versions::CATALOG_FILE
                )),
            ),
        };
        let installed_version = crate::services::state::read_state(&state_path)
            .ok()
            .flatten()
            .map(|doc| doc.engine_version)
            .filter(|v| !v.trim().is_empty());
        let platform = host_engine_platform();
        let selected_version = installed_version
            .clone()
            .filter(|v| {
                catalog
                    .release(v)
                    .map(|r| r.selectable(&platform))
                    .unwrap_or(false)
            })
            .or_else(|| {
                catalog
                    .sorted_descending()
                    .into_iter()
                    .find(|r| r.selectable(&platform))
                    .map(|r| r.version.clone())
            });
        Self {
            catalog,
            catalog_error,
            platform,
            engine_dir,
            cache_dir,
            state_path,
            game_dir,
            installed_version,
            selected_version,
            report: None,
            error: None,
            launch: EngineLaunch::new(),
        }
    }

    fn demo() -> Self {
        use crate::services::engine_versions;
        Self {
            catalog: engine_versions::demo_catalog(),
            catalog_error: None,
            platform: "linux".to_owned(),
            engine_dir: std::path::PathBuf::from("engine"),
            cache_dir: std::path::PathBuf::from("cache"),
            state_path: std::path::PathBuf::from("engine/comi-hd-state.json"),
            game_dir: None,
            installed_version: Some("v0.0.75".to_owned()),
            selected_version: Some("v0.0.75".to_owned()),
            report: None,
            error: None,
            launch: EngineLaunch::new(),
        }
    }

    /// Starts the game engine through the engine service layer. A second
    /// attempt never spawns another process while the first session or a
    /// previous attempt is still tracked.
    pub fn start(&mut self) -> Result<crate::services::engine::EngineStatus, String> {
        use crate::services::engine::{EngineRequest, EngineStatus, read_engine_status, start_engine};
        self.error = None;
        let handle = self.launch.clone();
        let mut guard = match handle.inner.lock() {
            Ok(guard) => guard,
            Err(_) => {
                let err = "engine: Start-Lock beschädigt.".to_owned();
                self.error = Some(err.clone());
                return Err(err);
            }
        };
        if let Some(session) = guard.session.as_mut() {
            let err = match session.status() {
                Ok(status) if status.is_running() => {
                    format!("Engine läuft bereits (PID {}).", session.pid())
                }
                Ok(_) => "Engine wurde bereits gestartet.".to_owned(),
                Err(err) => err,
            };
            self.error = Some(err.clone());
            return Err(err);
        }
        if guard.attempted {
            let err = "Engine-Start wurde bereits versucht.".to_owned();
            self.error = Some(err.clone());
            return Err(err);
        }
        guard.attempted = true;

        let game_dir = match self.game_dir.clone() {
            Some(path) if !path.as_os_str().is_empty() => path,
            _ => {
                let err = "Spielordner fehlt.".to_owned();
                self.error = Some(err.clone());
                return Err(err);
            }
        };
        if !game_dir.is_dir() {
            let err = format!("Spielordner fehlt: {}", game_dir.display());
            self.error = Some(err.clone());
            return Err(err);
        }

        let status_path = self.state_path.with_file_name("engine.pid");
        match read_engine_status(&status_path) {
            Ok(EngineStatus::Stopped) => {}
            Ok(EngineStatus::Running { pid }) => {
                let err = format!("Engine läuft bereits (PID {pid}).");
                self.error = Some(err.clone());
                return Err(err);
            }
            Err(err) => {
                self.error = Some(err.clone());
                return Err(err);
            }
        }

        let config_path = self.engine_dir.join("scummvm.ini");
        let request = EngineRequest {
            engine: engine_binary_path(&self.engine_dir),
            game_dir,
            config_path: config_path.is_file().then_some(config_path),
            extra_args: Vec::new(),
            log_path: self.state_path.with_file_name("engine.log"),
            status_path,
            lock_path: crate::services::engine::state_lock_path(&self.state_path),
        };
        match start_engine(&request) {
            Ok(session) => {
                let status = EngineStatus::Running {
                    pid: session.pid(),
                };
                guard.session = Some(session);
                Ok(status)
            }
            Err(err) => {
                self.error = Some(err.clone());
                Err(err)
            }
        }
    }

    pub fn select(&mut self, version: &str) {
        let selectable = self
            .catalog
            .release(version)
            .map(|release| release.selectable(&self.platform))
            .unwrap_or(false);
        if selectable {
            self.selected_version = Some(version.to_owned());
            self.error = None;
        }
    }

    pub fn switch_selected(&mut self) -> Result<crate::services::engine_versions::EngineSwitchReport, String> {
        use crate::services::engine_versions::{self, EngineSwitchRequest};
        let target = self
            .selected_version
            .clone()
            .ok_or_else(|| "engine: no version selected".to_owned())?;
        let req = EngineSwitchRequest {
            engine_dir: self.engine_dir.clone(),
            cache_dir: self.cache_dir.clone(),
            state_path: self.state_path.clone(),
            target_version: target,
            platform: self.platform.clone(),
        };
        match engine_versions::switch_engine(&req, &self.catalog, &mut |_, _, _| {}) {
            Ok(report) => {
                self.installed_version = Some(report.version.clone());
                self.selected_version = Some(report.version.clone());
                self.report = Some(report.clone());
                self.error = None;
                Ok(report)
            }
            Err(err) => {
                self.error = Some(err.clone());
                Err(err)
            }
        }
    }
}

/// Live state for the HD versions screen. The catalog comes from
/// `hd_versions.json` (cache, installation directory, working directory) and
/// the installed version from StateDoc or `hd.json`; no demo fallback.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct HdVersionsUi {
    pub catalog: crate::services::catalog::Catalog,
    pub catalog_error: Option<String>,
    pub install_dir: std::path::PathBuf,
    pub cache_dir: std::path::PathBuf,
    pub state_path: std::path::PathBuf,
    pub installed_version: Option<String>,
    pub selected_version: Option<String>,
    pub report: Option<crate::services::catalog::SwitchReport>,
    pub error: Option<String>,
    pub confirmed: bool,
}

impl HdVersionsUi {
    pub fn load(
        install_dir: std::path::PathBuf,
        cache_dir: std::path::PathBuf,
        cwd: Option<&std::path::Path>,
    ) -> Self {
        use crate::services::catalog::{self, Catalog};
        let state_path = install_dir.join("comi-hd-state.json");
        let mut candidates = vec![
            catalog::cache_file(&cache_dir),
            install_dir.join(catalog::CATALOG_FILE),
        ];
        if let Some(cwd) = cwd {
            candidates.push(cwd.join(catalog::CATALOG_FILE));
        }
        let (catalog, catalog_error) = match candidates.iter().find(|path| path.is_file()) {
            Some(path) => match catalog::load_catalog_file(path) {
                Ok(catalog) => (catalog, None),
                Err(err) => (
                    Catalog {
                        schema: catalog::SCHEMA,
                        versions: Vec::new(),
                    },
                    Some(err),
                ),
            },
            None => (
                Catalog {
                    schema: catalog::SCHEMA,
                    versions: Vec::new(),
                },
                Some(format!(
                    "hd catalog: no {} found",
                    catalog::CATALOG_FILE
                )),
            ),
        };
        let installed_version =
            catalog::read_installed_version(&install_dir, &state_path)
                .ok()
                .flatten();
        Self {
            catalog,
            catalog_error,
            install_dir,
            cache_dir,
            state_path,
            selected_version: installed_version.clone(),
            installed_version,
            report: None,
            error: None,
            confirmed: false,
        }
    }

    /// Selects a catalog version when its assets are complete. Changing the
    /// target clears any pending confirmation, error or result.
    pub fn select(&mut self, version: &str) {
        let selectable = self
            .catalog
            .version(version)
            .map(|entry| entry.selectable())
            .unwrap_or(false);
        if !selectable {
            return;
        }
        if self.selected_version.as_deref() != Some(version) {
            self.selected_version = Some(version.to_owned());
            self.confirmed = false;
            self.report = None;
            self.error = None;
        }
    }

    fn production() -> Self {
        let install_dir = std::env::current_exe()
            .ok()
            .and_then(|exe| exe.parent().map(|p| p.to_path_buf()))
            .unwrap_or_else(|| std::path::PathBuf::from("."));
        let cache_dir = crate::services::components::default_cache_dir()
            .unwrap_or_else(|| install_dir.join("cache"));
        let cwd = std::env::current_dir().ok();
        Self::load(install_dir, cache_dir, cwd.as_deref())
    }

    fn demo() -> Self {
        Self {
            catalog: crate::services::catalog::demo_catalog(),
            catalog_error: None,
            install_dir: std::path::PathBuf::from("install"),
            cache_dir: std::path::PathBuf::from("cache"),
            state_path: std::path::PathBuf::from("install/comi-hd-state.json"),
            installed_version: Some("1.0.11".to_owned()),
            selected_version: Some("1.0.11".to_owned()),
            report: None,
            error: None,
            confirmed: false,
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct VideoProgress {
    pub file: String,
    pub index: usize,
    pub total: usize,
    pub bytes_done: u64,
    pub bytes_total: u64,
}

#[derive(Clone, Debug, PartialEq, Eq, Default)]
pub struct VideoReport {
    pub downloaded: Vec<String>,
    pub skipped: Vec<String>,
    pub bytes: u64,
}

impl VideoReport {
    pub fn summary(&self) -> String {
        format!(
            "Extras fertig: {} Videos geladen ({} Bytes), {} vorhanden.",
            self.downloaded.len(),
            self.bytes,
            self.skipped.len()
        )
    }
}

/// Live state for the Extras screen (4K videos). The list comes from the
/// archive.org metadata service; file status is persisted in the state file.
#[derive(Clone, Debug, PartialEq)]
pub struct ExtrasUi {
    pub entries: Vec<crate::services::videos::VideoEntry>,
    pub selected: BTreeSet<String>,
    pub statuses: BTreeMap<String, String>,
    pub game_dir: std::path::PathBuf,
    pub state_path: std::path::PathBuf,
    pub metadata_url: String,
    pub download_base: String,
    pub progress: Option<VideoProgress>,
    pub report: Option<VideoReport>,
    pub error: Option<String>,
    pub list_error: Option<String>,
    pub music: Option<crate::services::state::MusicState>,
    pub music_path: rune::TextEdit,
    pub music_report: Option<String>,
    pub music_error: Option<String>,
}

impl ExtrasUi {
    fn production() -> Self {
        let install_dir = std::env::current_exe()
            .ok()
            .and_then(|exe| exe.parent().map(|p| p.to_path_buf()))
            .unwrap_or_else(|| std::path::PathBuf::from("."));
        let state_path = install_dir.join("comi-hd-state.json");
        let doc = crate::services::state::read_state(&state_path)
            .ok()
            .flatten();
        let game_dir = doc
            .as_ref()
            .and_then(|state| state.hd_path.as_deref())
            .map(|hd_path| {
                let path = std::path::PathBuf::from(hd_path);
                if path
                    .file_name()
                    .and_then(|name| name.to_str())
                    .map(|name| name.eq_ignore_ascii_case("hd"))
                    .unwrap_or(false)
                {
                    path.parent()
                        .map(|parent| parent.to_path_buf())
                        .unwrap_or(path)
                } else {
                    path
                }
            })
            .unwrap_or_else(|| install_dir.clone());
        let statuses = crate::services::state::read_video_status(&state_path).unwrap_or_default();
        let music = crate::services::state::read_music_state(&state_path).unwrap_or(None);
        let music_ost = music
            .as_ref()
            .and_then(|state| state.ost_dir.clone())
            .unwrap_or_default();
        Self {
            entries: Vec::new(),
            selected: BTreeSet::new(),
            statuses,
            game_dir,
            state_path,
            metadata_url: crate::services::videos::METADATA_URL.to_owned(),
            download_base: crate::services::videos::DOWNLOAD_BASE_URL.to_owned(),
            progress: None,
            report: None,
            error: None,
            list_error: None,
            music,
            music_path: rune::TextEdit::new(&music_ost),
            music_report: None,
            music_error: None,
        }
    }

    fn demo() -> Self {
        use crate::services::videos::VideoEntry;
        let entries = vec![
            VideoEntry {
                name: "OPENING.mp4".to_owned(),
                url: "https://archive.org/download/COMI_4k/OPENING.mp4".to_owned(),
                size: 812_967_208,
                md5: None,
                length: Some("123.456".to_owned()),
                width: Some(2880),
                height: Some(2160),
            },
            VideoEntry {
                name: "FINALE.mp4".to_owned(),
                url: "https://archive.org/download/COMI_4k/FINALE.mp4".to_owned(),
                size: 140_899_705,
                md5: None,
                length: Some("45.678".to_owned()),
                width: Some(2880),
                height: Some(2160),
            },
            VideoEntry {
                name: "BBSAN.mp4".to_owned(),
                url: "https://archive.org/download/COMI_4k/BBSAN.mp4".to_owned(),
                size: 116_445_809,
                md5: None,
                length: Some("12.345".to_owned()),
                width: Some(2880),
                height: Some(2160),
            },
        ];
        let selected = entries.iter().map(|entry| entry.name.clone()).collect();
        let mut statuses = BTreeMap::new();
        statuses.insert("OPENING.mp4".to_owned(), "vorhanden".to_owned());
        Self {
            entries,
            selected,
            statuses,
            game_dir: std::path::PathBuf::from("."),
            state_path: std::path::PathBuf::from("comi-hd-state.json"),
            metadata_url: crate::services::videos::METADATA_URL.to_owned(),
            download_base: crate::services::videos::DOWNLOAD_BASE_URL.to_owned(),
            progress: Some(VideoProgress {
                file: "OPENING.mp4".to_owned(),
                index: 2,
                total: 3,
                bytes_done: 300_000_000,
                bytes_total: 812_967_208,
            }),
            report: None,
            error: None,
            list_error: None,
            music: Some(crate::services::state::MusicState {
                status: "konvertiert".to_owned(),
                covered: 68,
                missing: 57,
                total: 125,
                ost_dir: Some("/music/COMI-OST".to_owned()),
            }),
            music_path: rune::TextEdit::new("/music/COMI-OST"),
            music_report: Some(
                "Musik-Import fertig: 68 von 125 Cues abgedeckt (57 fehlen).".to_owned(),
            ),
            music_error: None,
        }
    }

    pub fn toggle_selected(&mut self, name: &str) {
        if self.selected.contains(name) {
            self.selected.remove(name);
        } else if self.entries.iter().any(|entry| entry.name == name) {
            self.selected.insert(name.to_owned());
        }
    }

    pub fn refresh_list(&mut self) -> Result<usize, String> {
        self.error = None;
        self.list_error = None;
        let opts = crate::services::download::DownloadOptions::default();
        match crate::services::videos::fetch_metadata(
            &self.metadata_url,
            &self.download_base,
            &opts,
        ) {
            Ok(entries) => {
                self.selected = entries.iter().map(|entry| entry.name.clone()).collect();
                let count = entries.len();
                self.entries = entries;
                self.report = None;
                Ok(count)
            }
            Err(err) => {
                self.list_error = Some(err.clone());
                self.error = Some(err.clone());
                Err(err)
            }
        }
    }

    pub fn download_selected(&mut self) -> Result<VideoReport, String> {
        self.error = None;
        if self.entries.is_empty() {
            let err = "extras: no video list loaded".to_owned();
            self.error = Some(err.clone());
            return Err(err);
        }
        let chosen: Vec<crate::services::videos::VideoEntry> = if self.selected.is_empty() {
            self.entries.clone()
        } else {
            self.entries
                .iter()
                .filter(|entry| self.selected.contains(&entry.name))
                .cloned()
                .collect()
        };
        if chosen.is_empty() {
            let err = "extras: no video selected".to_owned();
            self.error = Some(err.clone());
            return Err(err);
        }
        let opts = crate::services::download::DownloadOptions::default();
        let mut report = VideoReport::default();
        let total = chosen.len();
        for (index, entry) in chosen.iter().enumerate() {
            self.progress = Some(VideoProgress {
                file: entry.name.clone(),
                index: index + 1,
                total,
                bytes_done: 0,
                bytes_total: entry.size,
            });
            let mut progress_done = 0u64;
            let mut progress_total = entry.size;
            let mut on_progress = |done: u64, total_bytes: u64| {
                progress_done = done;
                progress_total = total_bytes;
                true
            };
            let result = crate::services::videos::ensure_video(
                entry,
                &self.game_dir,
                &opts,
                &mut on_progress,
            );
            drop(on_progress);
            self.progress = Some(VideoProgress {
                file: entry.name.clone(),
                index: index + 1,
                total,
                bytes_done: progress_done,
                bytes_total: progress_total,
            });
            match result {
                Ok(download) => {
                    let status = if download.skipped {
                        "vorhanden"
                    } else {
                        "geladen"
                    };
                    self.statuses.insert(entry.name.clone(), status.to_owned());
                    if download.skipped {
                        report.skipped.push(entry.name.clone());
                    } else {
                        report.downloaded.push(entry.name.clone());
                        report.bytes += download.downloaded_bytes;
                    }
                }
                Err(err) => {
                    self.error = Some(err.clone());
                    self.progress = None;
                    return Err(err);
                }
            }
        }
        self.progress = None;
        self.report = Some(report.clone());
        if let Err(err) =
            crate::services::state::write_video_status(&self.state_path, &self.statuses)
        {
            self.error = Some(err.clone());
            return Err(err);
        }
        Ok(report)
    }

    pub fn import_music(&mut self) -> Result<String, String> {
        self.music_error = None;
        self.music_report = None;
        let ost_input = self.music_path.text.trim().to_owned();
        if ost_input.is_empty() {
            let err = "Musik-Import: bitte OST-Ordner angeben.".to_owned();
            self.music_error = Some(err.clone());
            return Err(err);
        }
        let root = crate::services::music::repo_root();
        let cache_dir = crate::services::components::default_cache_dir()
            .unwrap_or_else(|| root.join("cache"));
        let result = (|| -> Result<crate::services::music::MusicImportReport, String> {
            let manifest_path = root
                .join("setup_wizard")
                .join("pipeline_components.json");
            let ffmpeg_specs = crate::services::music::load_ffmpeg_specs(&manifest_path)?;
            let request = crate::services::music::MusicRequest {
                map_path: root.join(crate::services::music::MUSIC_MAP_REL_PATH),
                script_path: root.join(crate::services::music::CONVERT_SCRIPT_REL_PATH),
                ost_dir: std::path::PathBuf::from(&ost_input),
                game_dir: self.game_dir.clone(),
                state_path: self.state_path.clone(),
                cache_dir,
                ffmpeg_specs,
                python: crate::services::music::default_python(),
            };
            let opts = crate::services::download::DownloadOptions::default();
            let mut fetch =
                |spec: &crate::services::components::ComponentSpec,
                 dest: &std::path::Path|
                 -> Result<(), String> {
                    crate::services::download::download_to(
                        &spec.url,
                        dest,
                        spec.size,
                        &spec.sha256,
                        &opts,
                        &mut |_, _| true,
                    )
                };
            crate::services::music::import_ost(&request, &mut fetch)
        })();
        match result {
            Ok(report) => {
                self.music = Some(report.state.clone());
                self.music_report = Some(report.summary());
                Ok(report.summary())
            }
            Err(err) => {
                self.music_error = Some(err.clone());
                Err(err)
            }
        }
    }
}

/// Screen action for `engine-switch-button`: real version switch via service.
pub fn engine_switch_action(s: &mut State) {
    match s.engine.switch_selected() {
        Ok(_) => s.stage = Stage::Success,
        Err(_) => s.stage = Stage::Error,
    }
}

/// Screen action for `version-switch-button`: switches the HD installation to
/// the selected catalog version. Replacing an existing installation requires
/// a second press; only the confirmed press calls `catalog::switch_version`.
pub fn hd_switch_action(s: &mut State) {
    use crate::services::catalog::{self, SwitchRequest};
    let target = match s.hd_versions.selected_version.clone() {
        Some(target) => target,
        None => {
            s.hd_versions.error = Some("Versionswechsel: keine Zielversion gewählt.".to_owned());
            s.hd_versions.report = None;
            s.hd_versions.confirmed = false;
            s.stage = Stage::Error;
            return;
        }
    };
    if s.hd_versions.installed_version.as_deref() == Some(target.as_str()) {
        s.hd_versions.error = Some(format!(
            "Versionswechsel: Version {target} ist bereits installiert."
        ));
        s.hd_versions.report = None;
        s.hd_versions.confirmed = false;
        s.stage = Stage::Error;
        return;
    }
    let selectable = s
        .hd_versions
        .catalog
        .version(&target)
        .map(|entry| entry.selectable())
        .unwrap_or(false);
    if !selectable {
        s.hd_versions.error = Some(format!(
            "Versionswechsel: Version {target} ist nicht auswählbar (unvollständige Assets)."
        ));
        s.hd_versions.report = None;
        s.hd_versions.confirmed = false;
        s.stage = Stage::Error;
        return;
    }
    if !s.hd_versions.confirmed {
        s.hd_versions.confirmed = true;
        s.hd_versions.error = None;
        s.hd_versions.report = None;
        s.stage = Stage::Empty;
        return;
    }
    let request = SwitchRequest {
        target_dir: s.hd_versions.install_dir.clone(),
        cache_dir: s.hd_versions.cache_dir.clone(),
        state_path: s.hd_versions.state_path.clone(),
        target_version: target,
        confirmed: true,
    };
    let result = catalog::switch_version(
        &request,
        &s.hd_versions.catalog,
        &mut |_, _, _| {},
    );
    match result {
        Ok(report) => {
            s.hd_versions.installed_version = Some(report.version.clone());
            s.hd_versions.selected_version = Some(report.version.clone());
            s.hd_versions.report = Some(report);
            s.hd_versions.error = None;
            s.hd_versions.confirmed = false;
            s.stage = Stage::Success;
        }
        Err(err) => {
            s.hd_versions.report = None;
            s.hd_versions.error = Some(err);
            s.hd_versions.confirmed = false;
            s.stage = Stage::Error;
        }
    }
}

/// Screen action for `play-button`: starts the game engine via the service
/// layer and reports failures in `EngineUi::error` / the home status line.
pub fn play_action(s: &mut State) {
    match s.engine.start() {
        Ok(_) => s.stage = Stage::Running,
        Err(_) => s.stage = Stage::Error,
    }
}

/// Title used for the prefilled GitHub issue URL.
pub const ISSUE_TITLE: &str = "COMI HD Fehlerbericht";

/// State of the report save / issue open buttons on the Logs page. Logs are
/// looked up next to `EngineUi::state_path` (`launcher.log`, `pipeline.log`,
/// `hd_state.log`, `engine.log`); the ZIP is written into that same folder.
#[derive(Clone, Debug, PartialEq)]
pub struct ReportUi {
    pub redaction: crate::services::report::Redaction,
    pub report: Option<crate::services::report::Report>,
    pub report_path: Option<std::path::PathBuf>,
    pub issue_url: Option<String>,
    pub message: Option<String>,
    pub error: Option<String>,
    pub logs: Vec<crate::services::logpreview::LogView>,
}

impl ReportUi {
    fn production() -> Self {
        let home = std::env::var_os("HOME")
            .filter(|value| !value.is_empty())
            .map(std::path::PathBuf::from)
            .unwrap_or_default();
        let home_text = home.to_string_lossy().into_owned();
        let username = home
            .file_name()
            .and_then(|name| name.to_str())
            .unwrap_or("")
            .to_owned();
        Self {
            redaction: crate::services::report::Redaction::new(username, home_text),
            report: None,
            report_path: None,
            issue_url: None,
            message: None,
            error: None,
            logs: Vec::new(),
        }
    }

    fn demo() -> Self {
        let mut ui = Self::production();
        ui.logs = demo_log_views();
        ui
    }
}

fn demo_log_views() -> Vec<crate::services::logpreview::LogView> {
    use crate::services::logpreview::{LogState, LogView};
    const SOURCES: [(&str, &str); 4] = [
        ("Launcher-Log", "logs/launcher.log"),
        ("Pipeline-Log", "logs/pipeline.log"),
        ("hd_state.log", "logs/hd_state.log"),
        ("Engine-Log", "logs/engine.log"),
    ];
    SOURCES
        .iter()
        .map(|(name, entry)| LogView {
            name: (*name).to_owned(),
            entry: (*entry).to_owned(),
            content: String::new(),
            truncated: false,
            original_len: 0,
            state: LogState::Missing,
        })
        .collect()
}

fn report_output_dir(state_path: &std::path::Path) -> std::path::PathBuf {
    state_path
        .parent()
        .filter(|parent| !parent.as_os_str().is_empty())
        .map(std::path::Path::to_path_buf)
        .unwrap_or_else(|| std::path::PathBuf::from("."))
}

fn report_input_for(state: &State) -> crate::services::report::ReportInput {
    let state_path = &state.engine.state_path;
    let engine = state_path.with_file_name(if cfg!(windows) {
        "scummvm.exe"
    } else {
        "scummvm"
    });
    let request = crate::services::engine::EngineRequest {
        engine,
        game_dir: state.engine.game_dir.clone().unwrap_or_default(),
        config_path: None,
        extra_args: Vec::new(),
        log_path: state_path.with_file_name("engine.log"),
        status_path: state_path.with_file_name("engine.pid"),
        lock_path: crate::services::engine::state_lock_path(state_path),
    };
    let sources = crate::services::report::log_sources(
        &request,
        state_path.with_file_name("launcher.log"),
        state_path.with_file_name("pipeline.log"),
        state_path.with_file_name("hd_state.log"),
    );
    let doc = crate::services::state::read_state(state_path).ok().flatten();
    fn non_empty(value: Option<&str>) -> Option<String> {
        value
            .map(str::trim)
            .filter(|text| !text.is_empty())
            .map(str::to_owned)
    }
    let launcher_version = non_empty(doc.as_ref().map(|d| d.launcher_version.as_str()))
        .unwrap_or_else(|| env!("CARGO_PKG_VERSION").to_owned());
    let engine_version = non_empty(doc.as_ref().map(|d| d.engine_version.as_str()))
        .or_else(|| state.engine.installed_version.clone())
        .unwrap_or_else(|| "unbekannt".to_owned());
    let hd_version = non_empty(doc.as_ref().map(|d| d.hd_version.as_str()))
        .unwrap_or_else(|| "unbekannt".to_owned());
    crate::services::report::ReportInput {
        sources,
        redaction: state.report.redaction.clone(),
        launcher_version,
        engine_version,
        hd_version,
    }
}

fn preview_logs_for(state: &State) -> Vec<crate::services::logpreview::LogView> {
    let input = report_input_for(state);
    crate::services::logpreview::preview_logs(
        &input.sources,
        &input.redaction,
        crate::services::report::MAX_LOG_BYTES,
    )
}

/// Recomputes the displayed log preview from the four sources next to the
/// state file and stores it in `ReportUi::logs`. Called once while building
/// the production state and by fixtures; rendering only reads `state.report.logs`.
pub fn refresh_log_preview(state: &mut State) {
    let logs = preview_logs_for(state);
    state.report.logs = logs;
}

fn build_report_for(state: &State) -> crate::services::report::Report {
    let input = report_input_for(state);
    crate::services::report::build_report(&input)
}

/// Screen action for `report-save-button`: builds the redacted report ZIP from
/// the log sources available next to the state file and stores it beside the
/// state file. Failures become a status line instead of a panic.
pub fn report_save_action(s: &mut State) {
    s.report.message = None;
    s.report.error = None;
    let report = build_report_for(s);
    let dir = report_output_dir(&s.engine.state_path);
    let path = dir.join(&report.zip_name);
    let result = std::fs::create_dir_all(&dir)
        .map_err(|err| format!("Report-Ordner {}: {err}", dir.display()))
        .and_then(|_| {
            std::fs::write(&path, &report.zip)
                .map_err(|err| format!("Report {}: {err}", path.display()))
        });
    match result {
        Ok(()) => {
            let missing = if report.missing.is_empty() {
                "keine".to_owned()
            } else {
                report.missing.join(", ")
            };
            s.report.message = Some(format!(
                "Report gespeichert: {} ({} Quellen, fehlend: {missing})",
                path.display(),
                report.present_sources
            ));
            s.report.report_path = Some(path);
            s.report.report = Some(report);
        }
        Err(err) => {
            s.report.error = Some(err.clone());
            s.report.message = Some(format!("Report fehlgeschlagen: {err}"));
        }
    }
}

/// Screen action for `issue-open-button`: builds the prefilled GitHub issue URL
/// and exposes it through `ReportUi::issue_url` and the status line.
pub fn issue_open_action(s: &mut State) {
    let report = s
        .report
        .report
        .clone()
        .unwrap_or_else(|| build_report_for(s));
    let url = crate::services::report::issue_url(&report, ISSUE_TITLE);
    s.report.issue_url = Some(url.clone());
    s.report.message = Some(format!("Issue-URL: {url}"));
    s.report.error = None;
    s.report.report = Some(report);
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

fn production_engine_spec(state: &State) -> Result<crate::services::components::ComponentSpec, String> {
    use crate::services::components::{Component, ComponentSpec};
    let catalog = &state.engine.catalog;
    let platform = state.engine.platform.as_str();
    let release = state
        .engine
        .installed_version
        .as_deref()
        .and_then(|version| catalog.release(version))
        .filter(|release| release.selectable(platform))
        .or_else(|| {
            state
                .engine
                .selected_version
                .as_deref()
                .and_then(|version| catalog.release(version))
                .filter(|release| release.selectable(platform))
        })
        .or_else(|| {
            catalog
                .sorted_descending()
                .into_iter()
                .find(|release| release.selectable(platform))
        })
        .ok_or_else(|| {
            format!("engine: keine auswaehlbare Version fuer Plattform {platform}")
        })?;
    let asset = release
        .asset(platform)
        .ok_or_else(|| format!("engine: kein Asset fuer Plattform {platform}"))?
        .asset
        .clone();
    Ok(ComponentSpec {
        component: Component::Engine,
        version: release.version.clone(),
        file_name: file_name_from_url(&asset.url),
        url: asset.url,
        size: asset.size,
        sha256: asset.sha256,
        entry_id: String::new(),
        target_dir: String::new(),
    })
}

/// Combines the existing pipeline manifest (`pipeline_components.json`) with an
/// engine spec into one spec list covering every component in `Feature::ALL`.
/// Mandatory incomplete entries surface the existing `feature_specs` error.
pub fn repair_specs_from_manifest(
    manifest_path: &std::path::Path,
    platform: &str,
    engine_spec: &crate::services::components::ComponentSpec,
) -> Result<Vec<crate::services::components::ComponentSpec>, String> {
    use crate::services::components::{self, ComponentSpec, Feature};
    let manifest = components::load_pipeline_components_file(manifest_path)?;
    let base_specs = [engine_spec.clone()];
    let mut specs: Vec<ComponentSpec> = Vec::new();
    for feature in Feature::ALL {
        let feature_specs = components::feature_specs(&manifest, feature, platform, &base_specs)?;
        for spec in feature_specs {
            if !specs
                .iter()
                .any(|existing| existing.component == spec.component && existing.key() == spec.key())
            {
                specs.push(spec);
            }
        }
    }
    Ok(specs)
}

fn production_repair_specs(state: &State) -> Result<Vec<crate::services::components::ComponentSpec>, String> {
    let engine_spec = production_engine_spec(state)?;
    let manifest_path = crate::services::music::repo_root()
        .join("setup_wizard")
        .join("pipeline_components.json");
    repair_specs_from_manifest(&manifest_path, &state.engine.platform, &engine_spec)
}

fn store_repair_result(s: &mut State, report: crate::services::components::RepairReport) {
    let repaired_text = if report.repaired.is_empty() {
        "keine".to_owned()
    } else {
        report
            .repaired
            .iter()
            .map(|component| component.id())
            .collect::<Vec<_>>()
            .join(", ")
    };
    let skipped_text = if report.skipped.is_empty() {
        "keine".to_owned()
    } else {
        report
            .skipped
            .iter()
            .map(|component| component.id())
            .collect::<Vec<_>>()
            .join(", ")
    };
    s.packs.repair_error = None;
    s.packs.repair_message = Some(format!(
        "Reparatur abgeschlossen: {} repariert ({repaired_text}), {} uebersprungen ({skipped_text}), {} Bytes im Cache.",
        report.repaired.len(),
        report.skipped.len(),
        report.bytes_on_disk
    ));
    s.packs.repair_report = Some(report);
}

fn store_repair_error(s: &mut State, err: String) {
    s.packs.repair_report = None;
    s.packs.repair_error = Some(err.clone());
    s.packs.repair_message = Some(format!("Reparatur fehlgeschlagen: {err}"));
}

/// Testable core of the Packs repair action: runs `components::repair_all` with
/// the supplied cache folder, specs and fetch adapter and stores the outcome in
/// `PacksUi`.
pub fn repair_action_with(
    s: &mut State,
    cache_dir: &std::path::Path,
    specs: &[crate::services::components::ComponentSpec],
    fetch: &mut dyn FnMut(
        &crate::services::components::ComponentSpec,
        &std::path::Path,
    ) -> Result<(), String>,
) {
    s.packs.repair_message = None;
    s.packs.repair_error = None;
    s.packs.repair_report = None;
    match crate::services::components::repair_all(cache_dir, specs, fetch) {
        Ok(report) => store_repair_result(s, report),
        Err(err) => store_repair_error(s, err),
    }
}

/// Stores a spec-loading error in `PacksUi` without calling fetch; the same
/// path the production handler takes for a missing or incomplete manifest.
pub fn repair_action_with_spec_result(
    s: &mut State,
    cache_dir: &std::path::Path,
    specs: Result<Vec<crate::services::components::ComponentSpec>, String>,
    fetch: &mut dyn FnMut(
        &crate::services::components::ComponentSpec,
        &std::path::Path,
    ) -> Result<(), String>,
) {
    match specs {
        Ok(specs) => repair_action_with(s, cache_dir, &specs, fetch),
        Err(err) => store_repair_error(s, err),
    }
}

/// Screen action for `repair-button`: builds the production spec list from the
/// pipeline manifest and engine catalog, then runs `repair_all` through the
/// normal download path. Failures stay in `PacksUi` as a status line.
pub fn repair_action(s: &mut State) {
    let cache_dir = s.engine.cache_dir.clone();
    match production_repair_specs(s) {
        Ok(specs) => {
            let opts = crate::services::download::DownloadOptions::default();
            let mut fetch = |spec: &crate::services::components::ComponentSpec,
                             dest: &std::path::Path|
             -> Result<(), String> {
                crate::services::download::download_to(
                    &spec.url,
                    dest,
                    spec.size,
                    &spec.sha256,
                    &opts,
                    &mut |_, _| true,
                )
            };
            repair_action_with(s, &cache_dir, &specs, &mut fetch);
        }
        Err(err) => store_repair_error(s, err),
    }
}

#[derive(Clone)]
pub struct RunHandle {
    inner: std::sync::Arc<std::sync::Mutex<Option<crate::services::pipeline::RunningPipeline>>>,
}

impl std::fmt::Debug for RunHandle {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("RunHandle")
    }
}

impl PartialEq for RunHandle {
    fn eq(&self, other: &Self) -> bool {
        std::sync::Arc::ptr_eq(&self.inner, &other.inner)
    }
}

impl RunHandle {
    fn new() -> Self {
        Self {
            inner: std::sync::Arc::new(std::sync::Mutex::new(None)),
        }
    }

    fn start(
        &self,
        request: &crate::services::pipeline::BridgeRequest,
        facts: &crate::services::pipeline::PreflightFacts,
    ) -> Result<(), String> {
        let mut guard = self
            .inner
            .lock()
            .map_err(|_| "upscaler: Lock beschädigt.".to_owned())?;
        if guard.is_some() {
            return Err("upscaler: es läuft bereits ein Full-Lauf.".to_owned());
        }
        let run = crate::services::pipeline::start_run(request, facts)?;
        *guard = Some(run);
        Ok(())
    }

    fn cancel(&self) -> Result<(), String> {
        let mut guard = self
            .inner
            .lock()
            .map_err(|_| "upscaler: Lock beschädigt.".to_owned())?;
        match guard.as_mut() {
            Some(run) => run.cancel(),
            None => Err("upscaler: kein laufender Full-Lauf.".to_owned()),
        }
    }

    fn poll(&self) -> Result<Option<crate::services::pipeline::RunState>, String> {
        let mut guard = self
            .inner
            .lock()
            .map_err(|_| "upscaler: Lock beschädigt.".to_owned())?;
        let Some(run) = guard.as_mut() else {
            return Ok(None);
        };
        let finished = run.poll()?;
        let snapshot = run.state().clone();
        if finished.is_some() {
            *guard = None;
        }
        Ok(Some(snapshot))
    }

    pub fn is_active(&self) -> bool {
        self.inner
            .lock()
            .map(|guard| guard.is_some())
            .unwrap_or(false)
    }
}

#[derive(Clone, Debug, PartialEq)]
pub struct UpscalerUi {
    pub config: crate::services::pipeline::UpscaleConfig,
    pub config_path: Option<std::path::PathBuf>,
    pub config_error: Option<String>,
    pub run: crate::services::pipeline::RunState,
    pub preflight: Option<crate::services::pipeline::PreflightReport>,
    pub request: crate::services::pipeline::BridgeRequest,
    pub state_path: std::path::PathBuf,
    pub handle: RunHandle,
}

fn demo_upscaler_logs() -> Vec<String> {
    vec![
        "[00:00:01] Vorflug: Vulkan-Gerät gefunden, 6,2 GB RAM frei".to_owned(),
        "[00:00:01] Plattenplatz: 48 GB frei, Lauf braucht 12 GB".to_owned(),
        "[00:00:02] Extraktion der Kostüme gestartet (NUTcracker)".to_owned(),
        "[00:01:12] 2.204 Kostüm-Zellen zerlegt".to_owned(),
        "[00:01:13] Hochskalieren gestartet (RealESRGAN NCNN Vulkan)".to_owned(),
        "[00:14:40] 640 von 1.187 Hintergründen hochskaliert".to_owned(),
        "[00:42:10] 1.187 von 1.187 Hintergründen hochskaliert".to_owned(),
        "[00:42:11] Alpha-Bleed Modell geladen".to_owned(),
        "[00:58:02] Alpha-Bleed fertig, 2.204 Texturen übernommen".to_owned(),
        "[00:58:03] Deploy: 14.921 Dateien nach hd/ geschrieben".to_owned(),
    ]
}

fn demo_run(stage: Stage, target: &str) -> crate::services::pipeline::RunState {
    use crate::services::pipeline::{Event, RunPhase, RunState};
    let mut run = RunState::ready(target.to_owned(), false);
    run.logs = demo_upscaler_logs();
    match stage {
        Stage::Running => {
            for index in 0..4 {
                run.apply(&Event::StepStart {
                    index,
                    name: crate::services::pipeline::DEFAULT_STEPS[index].to_owned(),
                    total: 13,
                });
                run.apply(&Event::Progress {
                    index,
                    fraction: 1.0,
                });
                run.apply(&Event::Result {
                    index,
                    status: "ok".to_owned(),
                });
            }
            run.apply(&Event::StepStart {
                index: 4,
                name: "Hochskalieren".to_owned(),
                total: 13,
            });
            run.apply(&Event::Progress {
                index: 4,
                fraction: 0.42,
            });
        }
        Stage::Success => {
            for index in 0..13 {
                run.apply(&Event::StepStart {
                    index,
                    name: crate::services::pipeline::DEFAULT_STEPS[index].to_owned(),
                    total: 13,
                });
                run.apply(&Event::Progress {
                    index,
                    fraction: 1.0,
                });
                run.apply(&Event::Result {
                    index,
                    status: "ok".to_owned(),
                });
            }
            run.apply(&Event::Done {
                status: "ok".to_owned(),
                exit: 0,
            });
        }
        Stage::Error => {
            run.apply(&Event::StepStart {
                index: 0,
                name: "Hochskalieren".to_owned(),
                total: 13,
            });
            run.apply(&Event::Progress {
                index: 0,
                fraction: 0.42,
            });
            run.apply(&Event::Error {
                message: "Nicht genug Plattenplatz: Der Lauf braucht 12 GB, frei sind 4,1 GB."
                    .to_owned(),
                step: Some("Hochskalieren".to_owned()),
            });
            run.apply(&Event::Done {
                status: "failed".to_owned(),
                exit: 1,
            });
        }
        Stage::Aborted => {
            run.apply(&Event::StepStart {
                index: 0,
                name: "Extraktion".to_owned(),
                total: 13,
            });
            run.apply(&Event::Progress {
                index: 0,
                fraction: 0.3,
            });
            run.apply(&Event::Done {
                status: "aborted".to_owned(),
                exit: 130,
            });
            run.resume = true;
        }
        Stage::Empty => {
            run.phase = RunPhase::Ready;
        }
        Stage::Disabled => {
            run.phase = RunPhase::Ready;
        }
    }
    run
}

fn demo_preflight(stage: Stage) -> crate::services::pipeline::PreflightReport {
    use crate::services::pipeline::{PreflightFacts, REQUIRED_DISK_BYTES, check_preflight};
    let mut facts = PreflightFacts::healthy();
    match stage {
        Stage::Disabled => {
            facts.vulkan_available = false;
        }
        Stage::Error => {
            facts.disk_free_bytes = 4 * 1024 * 1024 * 1024 + 100 * 1024 * 1024;
            facts.disk_required_bytes = REQUIRED_DISK_BYTES;
        }
        _ => {}
    }
    check_preflight(&facts)
}

impl UpscalerUi {
    fn production() -> Self {
        use crate::services::pipeline::{self, BridgeRequest, RunState};
        let install_dir = std::env::current_exe()
            .ok()
            .and_then(|exe| exe.parent().map(|p| p.to_path_buf()))
            .unwrap_or_else(|| std::path::PathBuf::from("."));
        let cwd = std::env::current_dir().unwrap_or_else(|_| std::path::PathBuf::from("."));
        let candidates = [
            cwd.join("setup_wizard").join("config.yaml"),
            cwd.join("config.yaml"),
            install_dir.join("config.yaml"),
        ];
        let mut config = pipeline::UpscaleConfig::default();
        let mut config_path = None;
        let mut config_error = None;
        for candidate in &candidates {
            if candidate.is_file() {
                config_path = Some(candidate.clone());
                match pipeline::load_config(candidate) {
                    Ok(loaded) => config = loaded,
                    Err(err) => config_error = Some(err),
                }
                break;
            }
        }
        let target_dir = if !config.install_ziel.trim().is_empty() {
            std::path::PathBuf::from(config.install_ziel.trim())
        } else {
            cwd.join("hd")
        };
        let state_path = install_dir.join("comi-hd-state.json");
        let script = cwd.join("setup_wizard").join("bridge.py");
        let program = if cfg!(target_os = "windows") {
            "python"
        } else {
            "python3"
        };
        let temp = std::env::temp_dir();
        let request = BridgeRequest {
            program: std::path::PathBuf::from(program),
            args: vec![script.to_string_lossy().into_owned()],
            config_path: config_path
                .clone()
                .unwrap_or_else(|| cwd.join("setup_wizard").join("config.yaml")),
            target_dir: target_dir.clone(),
            resume: false,
            lock_path: temp.join("comi-hd-upscaler.lock"),
            cancel_file: temp.join("comi-hd-upscaler.cancel"),
            log_path: Some(state_path.with_file_name("comi-hd-upscaler.log")),
            state_path: state_path.clone(),
        };
        let facts = pipeline::preflight_facts(&config, &target_dir, Vec::new());
        let preflight = pipeline::check_preflight(&facts);
        Self {
            config,
            config_path,
            config_error,
            run: RunState::ready(target_dir.to_string_lossy().into_owned(), false),
            preflight: Some(preflight),
            request,
            state_path,
            handle: RunHandle::new(),
        }
    }

    fn demo(stage: Stage) -> Self {
        use crate::services::pipeline::{BridgeRequest, RunState, UpscaleConfig};
        let config = UpscaleConfig::default();
        let target = "hd/";
        let request = BridgeRequest {
            program: std::path::PathBuf::from("python3"),
            args: vec!["setup_wizard/bridge.py".to_owned()],
            config_path: std::path::PathBuf::from("setup_wizard/config.yaml"),
            target_dir: std::path::PathBuf::from(target),
            resume: false,
            lock_path: std::path::PathBuf::from("comi-hd-upscaler.lock"),
            cancel_file: std::path::PathBuf::from("comi-hd-upscaler.cancel"),
            log_path: None,
            state_path: std::path::PathBuf::from("comi-hd-state.json"),
        };
        Self {
            config,
            config_path: Some(std::path::PathBuf::from("setup_wizard/config.yaml")),
            config_error: None,
            run: demo_run(stage, target),
            preflight: Some(demo_preflight(stage)),
            request,
            state_path: std::path::PathBuf::from("comi-hd-state.json"),
            handle: RunHandle::new(),
        }
    }
}

/// Screen action for `upscaler-start-button`: Vorflug, Lock und Bridge-Start.
pub fn upscaler_start_action(s: &mut State) {
    upscaler_start_impl(s, false);
}

/// Screen action for `upscaler-resume-button`: setzt am letzten Arbeitsstand an.
pub fn upscaler_resume_action(s: &mut State) {
    upscaler_start_impl(s, true);
}

pub fn upscaler_cancel_action(s: &mut State) {
    match s.upscaler.handle.cancel() {
        Ok(()) => {
            s.upscaler.run.phase = crate::services::pipeline::RunPhase::Aborted;
            s.upscaler.run.error = None;
            s.stage = Stage::Aborted;
        }
        Err(err) => {
            s.upscaler.run.phase = crate::services::pipeline::RunPhase::Failed;
            s.upscaler.run.error = Some(err);
            s.stage = Stage::Error;
        }
    }
}

fn upscaler_start_impl(s: &mut State, resume: bool) {
    use crate::services::pipeline;
    let ui = &mut s.upscaler;
    let mut missing = Vec::new();
    if let Some(script) = ui.request.args.first() {
        if !std::path::Path::new(script).is_file() {
            missing.push("Bridge (setup_wizard/bridge.py)".to_owned());
        }
    }
    let facts = pipeline::preflight_facts(&ui.config, &ui.request.target_dir, missing);
    let report = pipeline::check_preflight(&facts);
    let ok = report.ok;
    let message = report.message();
    ui.preflight = Some(report);
    if !ok {
        ui.run.phase = pipeline::RunPhase::Failed;
        ui.run.error = Some(message);
        s.stage = Stage::Error;
        return;
    }
    ui.request.resume = resume;
    let _ = std::fs::remove_file(&ui.request.cancel_file);
    match ui.handle.start(&ui.request, &facts) {
        Ok(()) => {
            ui.run = pipeline::RunState::ready(
                ui.request.target_dir.to_string_lossy().into_owned(),
                resume,
            );
            ui.run.phase = pipeline::RunPhase::Running;
            ui.config_error = None;
            s.stage = Stage::Running;
        }
        Err(err) => {
            ui.run.phase = pipeline::RunPhase::Failed;
            ui.run.error = Some(err);
            s.stage = Stage::Error;
        }
    }
}

/// Screen action for `extras-refresh-button`: loads the archive.org list.
pub fn extras_refresh_action(s: &mut State) {
    match s.extras.refresh_list() {
        Ok(0) => s.stage = Stage::Empty,
        Ok(_) => s.stage = Stage::Success,
        Err(_) => s.stage = Stage::Error,
    }
}

/// Screen action for `extras-download-button`: downloads selected videos.
pub fn extras_download_action(s: &mut State) {
    s.stage = Stage::Running;
    match s.extras.download_selected() {
        Ok(_) => s.stage = Stage::Success,
        Err(_) => s.stage = Stage::Error,
    }
}

/// Screen action for `music-import-button`: runs the OST import.
pub fn extras_music_action(s: &mut State) {
    s.stage = Stage::Running;
    match s.extras.import_music() {
        Ok(_) => s.stage = Stage::Success,
        Err(_) => s.stage = Stage::Error,
    }
}

/// Live state for the bring-your-own HD folder on the Setup screen.
#[derive(Clone, Debug, PartialEq)]
pub struct ByodUi {
    pub folder: rune::TextEdit,
    pub report: Option<crate::services::install::ByodReport>,
    pub error: Option<String>,
}

impl ByodUi {
    fn production() -> Self {
        Self {
            folder: rune::TextEdit::new(""),
            report: None,
            error: None,
        }
    }

    fn demo() -> Self {
        Self::production()
    }

    pub fn is_active(&self) -> bool {
        !self.folder.text.trim().is_empty() || self.report.is_some() || self.error.is_some()
    }

    pub fn check(&mut self) -> Result<crate::services::install::ByodReport, String> {
        self.report = None;
        self.error = None;
        let input = self.folder.text.trim().to_owned();
        if input.is_empty() {
            let err = "BYOD: bitte HD-Ordner angeben.".to_owned();
            self.error = Some(err.clone());
            return Err(err);
        }
        match crate::services::install::install_byod_pack(std::path::Path::new(&input)) {
            Ok(report) => {
                self.report = Some(report.clone());
                Ok(report)
            }
            Err(err) => {
                self.error = Some(err.clone());
                Err(err)
            }
        }
    }
}

/// Screen action for `byod-check-button`: prüft einen eigenen HD-Ordner und schreibt `hd.json`.
pub fn byod_check_action(s: &mut State) {
    s.stage = Stage::Running;
    match s.byod.check() {
        Ok(_) => s.stage = Stage::Success,
        Err(_) => s.stage = Stage::Error,
    }
}

/// Live state for the game folder check and Express installation on the Setup screen.
#[derive(Clone)]
pub struct SetupUi {
    pub folder: rune::TextEdit,
    pub report: Option<crate::services::game::GameDir>,
    pub error: Option<String>,
    pub url_opener: fn(&str) -> Result<(), String>,
    pub install_dir: std::path::PathBuf,
    pub express_result: Option<Result<crate::services::install::InstallReport, String>>,
    pub express_running: bool,
    pub express_progress: Option<(crate::services::install::Phase, u64, u64)>,
    express_shared: std::sync::Arc<std::sync::Mutex<ExpressShared>>,
}

#[derive(Default)]
struct ExpressShared {
    result: Option<Result<crate::services::install::InstallReport, String>>,
    progress: Option<(crate::services::install::Phase, u64, u64)>,
}

impl std::fmt::Debug for SetupUi {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("SetupUi")
            .field("folder", &self.folder)
            .field("report", &self.report)
            .field("error", &self.error)
            .field("install_dir", &self.install_dir)
            .field("express_result", &self.express_result)
            .field("express_running", &self.express_running)
            .field("express_progress", &self.express_progress)
            .finish_non_exhaustive()
    }
}

impl PartialEq for SetupUi {
    fn eq(&self, other: &Self) -> bool {
        self.folder == other.folder
            && self.report == other.report
            && self.error == other.error
            && self.url_opener as usize == other.url_opener as usize
            && self.install_dir == other.install_dir
            && self.express_result == other.express_result
            && self.express_running == other.express_running
            && self.express_progress == other.express_progress
    }
}

impl SetupUi {
    fn production() -> Self {
        let install_dir = std::env::current_exe()
            .ok()
            .and_then(|exe| exe.parent().map(|p| p.to_path_buf()))
            .unwrap_or_else(|| std::path::PathBuf::from("."));
        Self::with_install_dir(install_dir)
    }

    fn with_install_dir(install_dir: std::path::PathBuf) -> Self {
        Self {
            folder: rune::TextEdit::new(""),
            report: None,
            error: None,
            url_opener: crate::platform::open_url,
            install_dir,
            express_result: None,
            express_running: false,
            express_progress: None,
            express_shared: std::sync::Arc::new(std::sync::Mutex::new(ExpressShared::default())),
        }
    }

    fn demo(stage: Stage) -> Self {
        let mut ui = Self::with_install_dir(std::path::PathBuf::from("."));
        if stage == Stage::Success {
            ui.express_result = Some(Ok(crate::services::install::InstallReport {
                engine_version: "v0.0.75".to_owned(),
                hd_version: "1.0.11".to_owned(),
                hd_path: "/games/COMI/hd".to_owned(),
                engine_downloaded: true,
                downloaded_packages: vec!["base-1.0.11".to_owned()],
                applied_patches: Vec::new(),
                skipped_patches: Vec::new(),
                components: vec![
                    "engine".to_owned(),
                    "hd-express".to_owned(),
                    "backgrounds".to_owned(),
                ],
                patches: Vec::new(),
            }));
        }
        ui
    }

    pub fn is_active(&self) -> bool {
        !self.folder.text.trim().is_empty()
            || self.report.is_some()
            || self.error.is_some()
            || self.express_result.is_some()
            || self.express_running
    }

    fn build_express_request(
        &self,
    ) -> Result<crate::services::install::InstallRequest, String> {
        let install_dir = self.install_dir.clone();
        let state_path = install_dir.join("comi-hd-state.json");
        let input = self.folder.text.trim();
        let game_dir = if !input.is_empty() {
            std::path::PathBuf::from(input)
        } else {
            crate::services::state::read_state(&state_path)
                .ok()
                .flatten()
                .and_then(|doc| doc.game_dir)
                .map(|text| text.trim().to_owned())
                .filter(|text| !text.is_empty())
                .map(std::path::PathBuf::from)
                .ok_or_else(|| {
                    "Express-Installation: bitte zuerst den Spielordner angeben.".to_owned()
                })?
        };
        let release_path = install_dir.join("release.json");
        let release_json = std::fs::read_to_string(&release_path).map_err(|err| {
            format!(
                "Express-Installation: release.json fehlt oder ist nicht lesbar ({}): {err}",
                release_path.display()
            )
        })?;
        let hd_packages_path = install_dir.join("hd_packages.json");
        let hd_packages_json = std::fs::read_to_string(&hd_packages_path).map_err(|err| {
            format!(
                "Express-Installation: hd_packages.json fehlt oder ist nicht lesbar ({}): {err}",
                hd_packages_path.display()
            )
        })?;
        let host = crate::services::platform_caps::Platform::host();
        let _capabilities = host.capabilities();
        let platform = crate::services::updater::Platform::host().id();
        Ok(crate::services::install::InstallRequest {
            game_dir,
            target_dir: install_dir.join("hd"),
            engine_dir: install_dir.join("engine"),
            cache_dir: install_dir.join("cache"),
            state_path,
            scummvm_ini: install_dir.join("scummvm.ini"),
            platform,
            release_json,
            hd_packages_json,
            download: crate::services::download::DownloadOptions::default(),
        })
    }

    pub fn start_express(&mut self) -> Result<(), String> {
        if self.express_running {
            return Err("Express-Installation läuft bereits.".to_owned());
        }
        self.express_result = None;
        self.express_progress = None;
        self.error = None;
        let request = match self.build_express_request() {
            Ok(request) => request,
            Err(err) => {
                self.express_result = Some(Err(err.clone()));
                self.error = Some(err.clone());
                return Err(err);
            }
        };
        {
            let shared = std::sync::Arc::clone(&self.express_shared);
            let mut guard = shared
                .lock()
                .unwrap_or_else(|poison| poison.into_inner());
            guard.result = None;
            guard.progress = None;
        }
        self.express_running = true;
        let state_path = request.state_path.clone();
        let shared = std::sync::Arc::clone(&self.express_shared);
        std::thread::spawn(move || {
            let progress_shared = std::sync::Arc::clone(&shared);
            let mut progress =
                |phase: crate::services::install::Phase, done: u64, total: u64| {
                    let mut guard = progress_shared
                        .lock()
                        .unwrap_or_else(|poison| poison.into_inner());
                    guard.progress = Some((phase, done, total));
                };
            let outcome =
                crate::services::install::install_express(&request, &mut progress);
            drop(progress);
            let result = match outcome {
                Ok(report) => match persist_express_state(&state_path, &report) {
                    Ok(()) => Ok(report),
                    Err(err) => Err(err),
                },
                Err(err) => Err(err),
            };
            let mut guard = shared.lock().unwrap_or_else(|poison| poison.into_inner());
            guard.result = Some(result);
        });
        Ok(())
    }

    pub fn poll_express(
        &mut self,
    ) -> Option<Result<crate::services::install::InstallReport, String>> {
        let shared = std::sync::Arc::clone(&self.express_shared);
        let mut guard = shared.lock().unwrap_or_else(|poison| poison.into_inner());
        self.express_progress = guard.progress;
        let result = guard.result.take();
        drop(guard);
        if let Some(result) = result {
            self.express_running = false;
            self.express_progress = None;
            self.express_result = Some(result.clone());
            match &result {
                Ok(_) => self.error = None,
                Err(err) => self.error = Some(err.clone()),
            }
            return Some(result);
        }
        None
    }

    pub fn check(&mut self) -> Result<crate::services::game::GameDir, String> {
        self.report = None;
        self.error = None;
        let input = self.folder.text.trim().to_owned();
        if input.is_empty() {
            let err = "Spielordner: bitte Ordner angeben.".to_owned();
            self.error = Some(err.clone());
            return Err(err);
        }
        match crate::services::game::validate_game_dir(std::path::Path::new(&input)) {
            Ok(report) => {
                self.report = Some(report.clone());
                Ok(report)
            }
            Err(err) => {
                self.error = Some(err.clone());
                Err(err)
            }
        }
    }

    pub fn open_shop(&mut self, url: &str) -> Result<(), String> {
        self.error = None;
        match (self.url_opener)(url) {
            Ok(()) => Ok(()),
            Err(err) => {
                self.error = Some(err.clone());
                Err(err)
            }
        }
    }
}

fn persist_express_state(
    state_path: &std::path::Path,
    report: &crate::services::install::InstallReport,
) -> Result<(), String> {
    let mut doc = match crate::services::state::read_state(state_path)? {
        Some(doc) => doc,
        None => {
            let mut fresh = crate::services::state::StateDoc::fresh();
            fresh.launcher_version = env!("CARGO_PKG_VERSION").to_owned();
            fresh
        }
    };
    doc.engine_version = report.engine_version.clone();
    doc.hd_version = report.hd_version.clone();
    doc.hd_path = Some(report.hd_path.clone());
    crate::services::state::write_state_atomic(state_path, &doc)
}

/// Screen action for `setup-check-button`: validiert den gewählten Spielordner.
pub fn setup_check_action(s: &mut State) {
    s.stage = Stage::Running;
    match s.setup.check() {
        Ok(_) => s.stage = Stage::Success,
        Err(_) => s.stage = Stage::Error,
    }
}

pub fn setup_express_action(s: &mut State) {
    if s.setup.express_running {
        s.stage = Stage::Running;
        return;
    }
    s.stage = Stage::Running;
    match s.setup.start_express() {
        Ok(()) => s.stage = Stage::Running,
        Err(_) => s.stage = Stage::Error,
    }
}

pub fn setup_express_poll(s: &mut State) -> bool {
    if let Some(result) = s.setup.poll_express() {
        if s.page == Page::Setup {
            s.stage = match result {
                Ok(_) => Stage::Success,
                Err(_) => Stage::Error,
            };
        }
        return true;
    }
    false
}

pub fn setup_express_wait(
    s: &mut State,
) -> Result<crate::services::install::InstallReport, String> {
    loop {
        if let Some(result) = s.setup.poll_express() {
            if s.page == Page::Setup {
                s.stage = match &result {
                    Ok(_) => Stage::Success,
                    Err(_) => Stage::Error,
                };
            }
            return result;
        }
        if !s.setup.express_running {
            if let Some(result) = s.setup.express_result.clone() {
                if s.page == Page::Setup {
                    s.stage = match &result {
                        Ok(_) => Stage::Success,
                        Err(_) => Stage::Error,
                    };
                }
                return result;
            }
            return Err("Express-Installation wurde nicht gestartet.".to_owned());
        }
        std::thread::sleep(std::time::Duration::from_millis(5));
    }
}

/// Screen action for `setup-steam-link`: öffnet die Steam-Shop-Seite.
pub fn setup_open_steam_action(s: &mut State) {
    match s.setup.open_shop(crate::screens::STEAM_SHOP_URL) {
        Ok(()) => s.stage = Stage::Success,
        Err(_) => s.stage = Stage::Error,
    }
}

/// Screen action for `setup-gog-link`: öffnet die GOG-Shop-Seite.
pub fn setup_open_gog_action(s: &mut State) {
    match s.setup.open_shop(crate::screens::GOG_SHOP_URL) {
        Ok(()) => s.stage = Stage::Success,
        Err(_) => s.stage = Stage::Error,
    }
}

/// Home screen status values read from `comi-hd-state.json`.
const HOME_STATUS_UNKNOWN: &str = "unbekannt";
const HOME_STATUS_MISSING: &str = "nicht installiert";

#[derive(Clone, Debug, PartialEq)]
pub struct HomeUi {
    pub hd_version: String,
    pub engine_version: String,
    pub launcher_version: String,
}

fn home_status_value(value: &str) -> String {
    let trimmed = value.trim();
    if trimmed.is_empty() {
        HOME_STATUS_UNKNOWN.to_owned()
    } else {
        trimmed.to_owned()
    }
}

pub fn home_ui_from_doc(doc: Option<&crate::services::state::StateDoc>) -> HomeUi {
    match doc {
        Some(doc) => HomeUi {
            hd_version: home_status_value(&doc.hd_version),
            engine_version: home_status_value(&doc.engine_version),
            launcher_version: home_status_value(&doc.launcher_version),
        },
        None => HomeUi {
            hd_version: HOME_STATUS_MISSING.to_owned(),
            engine_version: HOME_STATUS_MISSING.to_owned(),
            launcher_version: HOME_STATUS_MISSING.to_owned(),
        },
    }
}

pub fn home_ui_from_path(path: &std::path::Path) -> HomeUi {
    let doc = crate::services::state::read_state(path).ok().flatten();
    home_ui_from_doc(doc.as_ref())
}

impl HomeUi {
    fn production() -> Self {
        let install_dir = std::env::current_exe()
            .ok()
            .and_then(|exe| exe.parent().map(|p| p.to_path_buf()))
            .unwrap_or_else(|| std::path::PathBuf::from("."));
        let state_path = install_dir.join("comi-hd-state.json");
        home_ui_from_path(&state_path)
    }

    fn demo() -> Self {
        Self {
            hd_version: "1.0.11".to_owned(),
            engine_version: "v0.0.75".to_owned(),
            launcher_version: "0.1.0".to_owned(),
        }
    }
}

/// Settings screen values read from `comi-hd-state.json`.
#[derive(Clone, Debug, PartialEq)]
pub struct SettingsUi {
    pub channel: String,
    pub language: String,
    pub install_dir: String,
    pub game_dir: String,
    pub hd_path: String,
    pub hd_base: String,
    pub package_cache: String,
    pub last_check: String,
    pub official_build: String,
}

fn settings_status_value(value: Option<&str>) -> String {
    match value.map(str::trim) {
        Some(trimmed) if !trimmed.is_empty() => trimmed.to_owned(),
        _ => HOME_STATUS_UNKNOWN.to_owned(),
    }
}

pub fn language_from_doc(doc: Option<&crate::services::state::StateDoc>) -> Language {
    match doc.and_then(|doc| doc.language.as_deref()) {
        Some("en") => Language::En,
        _ => Language::De,
    }
}

pub fn language_code(language: Language) -> &'static str {
    match language {
        Language::De => "de",
        Language::En => "en",
    }
}

pub fn language_de_action(s: &mut State) {
    language_action(s, Language::De);
}

pub fn language_en_action(s: &mut State) {
    language_action(s, Language::En);
}

fn language_action(s: &mut State, language: Language) {
    s.language = language;
    s.settings.language = language_code(language).to_owned();
    let path = s.engine.state_path.clone();
    if !path.as_os_str().is_empty() {
        let _ = crate::services::state::write_language(&path, language_code(language));
    }
}

pub fn settings_ui_from_doc(doc: Option<&crate::services::state::StateDoc>) -> SettingsUi {
    match doc {
        Some(doc) => SettingsUi {
            channel: settings_status_value(doc.engine_channel.as_deref()),
            language: language_code(language_from_doc(Some(doc))).to_owned(),
            install_dir: settings_status_value(doc.install_dir.as_deref()),
            game_dir: settings_status_value(doc.game_dir.as_deref()),
            hd_path: settings_status_value(doc.hd_path.as_deref()),
            hd_base: settings_status_value(doc.hd_base_version.as_deref()),
            package_cache: settings_status_value(doc.package_cache.as_deref()),
            last_check: settings_status_value(doc.last_check.as_deref()),
            official_build: if doc.official_build {
                "ja".to_owned()
            } else {
                "nein".to_owned()
            },
        },
        None => SettingsUi {
            channel: HOME_STATUS_MISSING.to_owned(),
            language: "de".to_owned(),
            install_dir: HOME_STATUS_MISSING.to_owned(),
            game_dir: HOME_STATUS_MISSING.to_owned(),
            hd_path: HOME_STATUS_MISSING.to_owned(),
            hd_base: HOME_STATUS_MISSING.to_owned(),
            package_cache: HOME_STATUS_MISSING.to_owned(),
            last_check: HOME_STATUS_MISSING.to_owned(),
            official_build: HOME_STATUS_MISSING.to_owned(),
        },
    }
}

pub fn settings_ui_from_path(path: &std::path::Path) -> SettingsUi {
    let doc = crate::services::state::read_state(path).ok().flatten();
    settings_ui_from_doc(doc.as_ref())
}

impl SettingsUi {
    fn production() -> Self {
        let install_dir = std::env::current_exe()
            .ok()
            .and_then(|exe| exe.parent().map(|p| p.to_path_buf()))
            .unwrap_or_else(|| std::path::PathBuf::from("."));
        let state_path = install_dir.join("comi-hd-state.json");
        settings_ui_from_path(&state_path)
    }

    fn demo() -> Self {
        Self {
            channel: "stable".to_owned(),
            language: "de".to_owned(),
            install_dir: "/opt/comi".to_owned(),
            game_dir: "/games/COMI".to_owned(),
            hd_path: "/games/COMI/hd".to_owned(),
            hd_base: "1.0.0".to_owned(),
            package_cache: "/opt/comi/cache".to_owned(),
            last_check: "2026-12-17T14:34:00Z".to_owned(),
            official_build: "ja".to_owned(),
        }
    }
}

/// Packs screen values read from `comi-hd-state.json`.
#[derive(Clone, Debug, PartialEq)]
pub struct PacksUi {
    pub hd_version: String,
    pub hd_base: String,
    pub patches: String,
    pub components: String,
    pub hd_path: String,
    pub package_cache: String,
    pub repair_message: Option<String>,
    pub repair_error: Option<String>,
    pub repair_report: Option<crate::services::components::RepairReport>,
}

fn packs_list_value(items: &[String]) -> String {
    let names: Vec<&str> = items
        .iter()
        .map(|item| item.trim())
        .filter(|item| !item.is_empty())
        .collect();
    if names.is_empty() {
        HOME_STATUS_UNKNOWN.to_owned()
    } else {
        format!("{} ({})", names.len(), names.join(", "))
    }
}

pub fn packs_ui_from_doc(doc: Option<&crate::services::state::StateDoc>) -> PacksUi {
    match doc {
        Some(doc) => PacksUi {
            hd_version: settings_status_value(Some(doc.hd_version.as_str())),
            hd_base: settings_status_value(doc.hd_base_version.as_deref()),
            patches: packs_list_value(&doc.patches),
            components: packs_list_value(&doc.components),
            hd_path: settings_status_value(doc.hd_path.as_deref()),
            package_cache: settings_status_value(doc.package_cache.as_deref()),
            repair_message: None,
            repair_error: None,
            repair_report: None,
        },
        None => PacksUi {
            hd_version: HOME_STATUS_MISSING.to_owned(),
            hd_base: HOME_STATUS_MISSING.to_owned(),
            patches: HOME_STATUS_MISSING.to_owned(),
            components: HOME_STATUS_MISSING.to_owned(),
            hd_path: HOME_STATUS_MISSING.to_owned(),
            package_cache: HOME_STATUS_MISSING.to_owned(),
            repair_message: None,
            repair_error: None,
            repair_report: None,
        },
    }
}

pub fn packs_ui_from_path(path: &std::path::Path) -> PacksUi {
    let doc = crate::services::state::read_state(path).ok().flatten();
    packs_ui_from_doc(doc.as_ref())
}

impl PacksUi {
    fn production() -> Self {
        let install_dir = std::env::current_exe()
            .ok()
            .and_then(|exe| exe.parent().map(|p| p.to_path_buf()))
            .unwrap_or_else(|| std::path::PathBuf::from("."));
        let state_path = install_dir.join("comi-hd-state.json");
        packs_ui_from_path(&state_path)
    }

    fn demo() -> Self {
        Self {
            hd_version: "1.0.11".to_owned(),
            hd_base: "1.0.0".to_owned(),
            patches: "4 (1.0.7, 1.0.9, 1.0.10, 1.0.11)".to_owned(),
            components: "1.204 (Hintergründe, Objekte, Kostüme, Fonts)".to_owned(),
            hd_path: "/games/COMI/hd".to_owned(),
            package_cache: "/opt/comi/cache".to_owned(),
            repair_message: None,
            repair_error: None,
            repair_report: None,
        }
    }
}

/// Live state for the Update screen: installed versions, last check result,
/// release tag, release-notes URL and a readable error line.
#[derive(Clone, Debug, PartialEq)]
pub struct UpdateUi {
    pub result: Option<crate::services::updater::UpdateState>,
    pub installed_launcher: String,
    pub installed_engine: Option<String>,
    pub available_launcher: Option<String>,
    pub available_engine: Option<String>,
    pub tag: Option<String>,
    pub notes_url: Option<String>,
    pub manifest: Option<crate::services::manifest::ReleaseManifest>,
    pub install_dir: std::path::PathBuf,
    pub launcher_path: std::path::PathBuf,
    pub engine_dir: std::path::PathBuf,
    pub state_path: std::path::PathBuf,
    pub official_build: bool,
    pub notes_link: Option<String>,
    pub rollback_result: Option<crate::services::updater::RollbackReport>,
    pub rollback_message: Option<String>,
    pub rollback_error: Option<String>,
    pub message: Option<String>,
    pub error: Option<String>,
}

impl UpdateUi {
    fn production() -> Self {
        let exe = std::env::current_exe().ok();
        let install_dir = exe
            .as_ref()
            .and_then(|exe| exe.parent().map(|p| p.to_path_buf()))
            .unwrap_or_else(|| std::path::PathBuf::from("."));
        let launcher_path = exe.unwrap_or_else(|| {
            install_dir.join(if cfg!(windows) {
                "comi-hd-launcher.exe"
            } else {
                "comi-hd-launcher"
            })
        });
        let engine_dir = install_dir.clone();
        let state_path = engine_dir.join("comi-hd-state.json");
        let doc = crate::services::state::read_state(&state_path)
            .ok()
            .flatten();
        let installed_engine = doc
            .as_ref()
            .map(|state| state.engine_version.clone())
            .filter(|version| !version.trim().is_empty());
        let official_build = doc.as_ref().map(|state| state.official_build).unwrap_or(true);
        Self {
            result: None,
            installed_launcher: env!("CARGO_PKG_VERSION").to_owned(),
            installed_engine,
            available_launcher: None,
            available_engine: None,
            tag: None,
            notes_url: None,
            manifest: None,
            install_dir,
            launcher_path,
            engine_dir,
            state_path,
            official_build,
            notes_link: None,
            rollback_result: None,
            rollback_message: None,
            rollback_error: None,
            message: None,
            error: None,
        }
    }

    fn demo() -> Self {
        let install_dir = std::path::PathBuf::from(".");
        let engine_dir = std::path::PathBuf::from("engine");
        let launcher_path = install_dir.join(if cfg!(windows) {
            "comi-hd-launcher.exe"
        } else {
            "comi-hd-launcher"
        });
        let state_path = engine_dir.join("comi-hd-state.json");
        Self {
            result: None,
            installed_launcher: "0.1.0".to_owned(),
            installed_engine: Some("v0.0.75".to_owned()),
            available_launcher: None,
            available_engine: None,
            tag: None,
            notes_url: None,
            manifest: None,
            install_dir,
            launcher_path,
            engine_dir,
            state_path,
            official_build: true,
            notes_link: None,
            rollback_result: None,
            rollback_message: None,
            rollback_error: None,
            message: None,
            error: None,
        }
    }
}

fn update_check_options(ui: &UpdateUi) -> crate::services::updater::CheckOptions {
    let mut options = crate::services::updater::CheckOptions::new(
        crate::services::updater::Platform::host(),
        crate::services::updater::Channel::Stable,
        ui.installed_launcher.clone(),
    );
    if let Some(engine) = ui
        .installed_engine
        .clone()
        .filter(|version| !version.trim().is_empty())
    {
        options.installed_engine = Some(engine);
    }
    options.official_build = ui.official_build;
    options
}

fn update_check_status_line(check: &crate::services::updater::UpdateCheck) -> String {
    use crate::services::updater::UpdateState;
    match check.state {
        UpdateState::UpdateAvailable => format!(
            "Update verfügbar: Launcher {} und Engine {} (Tag {}).",
            check.launcher.available, check.engine.available, check.tag
        ),
        UpdateState::UpToDate => format!(
            "Alles aktuell: Launcher {} und Engine {} (Tag {}).",
            check.launcher.available, check.engine.available, check.tag
        ),
        UpdateState::DevBuild => format!(
            "Entwicklungs-Build: Launcher {} und Engine {} (Tag {}), kein Self-Update.",
            check.launcher.available, check.engine.available, check.tag
        ),
    }
}

/// Screen action for `action-button` on the Update page: runs the update check
/// service against the public release repository. Failures are stored in
/// `UpdateUi::error` instead of panicking.
pub fn update_check_action(s: &mut State) {
    let mut transport = crate::services::updater::UreqTransport::default();
    update_check_with_transport(s, &mut transport);
}

/// Testable update check handler with an injected HTTP transport.
pub fn update_check_with_transport(
    s: &mut State,
    transport: &mut dyn crate::services::updater::Transport,
) {
    use crate::services::updater::{self, UpdateState};
    s.stage = Stage::Running;
    s.update.result = None;
    s.update.available_launcher = None;
    s.update.available_engine = None;
    s.update.tag = None;
    s.update.notes_url = None;
    s.update.manifest = None;
    s.update.notes_link = None;
    s.update.rollback_result = None;
    s.update.rollback_message = None;
    s.update.rollback_error = None;
    s.update.message = None;
    s.update.error = None;
    let options = update_check_options(&s.update);
    match updater::check_update_with(transport, &options) {
        Ok(check) => {
            let notes_url = format!(
                "{}/{}/releases/tag/{}",
                updater::DEFAULT_GITHUB_BASE,
                updater::DEFAULT_REPO,
                check.tag
            );
            s.update.manifest = Some(update_manifest_from_check(&check));
            s.update.result = Some(check.state);
            s.update.available_launcher = Some(check.launcher.available.clone());
            s.update.available_engine = Some(check.engine.available.clone());
            s.update.tag = Some(check.tag.clone());
            s.update.notes_url = Some(notes_url);
            s.update.message = Some(update_check_status_line(&check));
            s.stage = match check.state {
                UpdateState::UpdateAvailable | UpdateState::UpToDate | UpdateState::DevBuild => {
                    Stage::Success
                }
            };
        }
        Err(err) => {
            let message = err.to_string();
            s.update.error = Some(message.clone());
            s.update.message = Some(format!("Update-Prüfung fehlgeschlagen: {message}"));
            s.stage = Stage::Error;
        }
    }
}

fn update_manifest_from_check(
    check: &crate::services::updater::UpdateCheck,
) -> crate::services::manifest::ReleaseManifest {
    use crate::services::manifest::{EngineRelease, LauncherRelease, ReleaseManifest};
    let mut launcher_assets = BTreeMap::new();
    launcher_assets.insert(
        check.launcher_asset.platform_key.clone(),
        check.launcher_asset.asset.clone(),
    );
    let mut helper_assets = BTreeMap::new();
    if let Some(helper) = &check.launcher_asset.helper_asset {
        helper_assets.insert(check.launcher_asset.platform_key.clone(), helper.clone());
    }
    let mut engine_assets = BTreeMap::new();
    engine_assets.insert(
        check.engine_asset.platform_key.clone(),
        check.engine_asset.asset.clone(),
    );
    ReleaseManifest {
        launcher: LauncherRelease {
            version: check.launcher_asset.version.clone(),
            assets: launcher_assets,
            helper_assets,
            pipeline_assets: BTreeMap::new(),
            official_build: check.launcher_asset.official_build,
        },
        engines: vec![EngineRelease {
            version: check.engine_asset.version.clone(),
            assets: engine_assets,
            official_build: check.engine_asset.official_build,
        }],
        build: check.build.clone(),
    }
}

fn non_empty(value: Option<&str>) -> Option<String> {
    value
        .map(str::trim)
        .filter(|text| !text.is_empty())
        .map(str::to_owned)
}

fn update_rollback_request(
    ui: &UpdateUi,
) -> Result<crate::services::updater::RollbackRequest, String> {
    let tag = non_empty(ui.tag.as_deref()).ok_or_else(|| {
        "Rollback nicht möglich: kein Update-Tag geladen; zuerst nach Updates suchen.".to_owned()
    })?;
    if non_empty(ui.available_launcher.as_deref()).is_none() {
        return Err(
            "Rollback nicht möglich: keine verfügbare Launcher-Version geladen; zuerst nach Updates suchen."
                .to_owned(),
        );
    }
    if non_empty(ui.available_engine.as_deref()).is_none() {
        return Err(
            "Rollback nicht möglich: keine verfügbare Engine-Version geladen; zuerst nach Updates suchen."
                .to_owned(),
        );
    }
    let manifest = ui.manifest.clone().ok_or_else(|| {
        "Rollback nicht möglich: Release-Metadaten fehlen; zuerst nach Updates suchen.".to_owned()
    })?;
    Ok(crate::services::updater::RollbackRequest::new(
        ui.install_dir.clone(),
        ui.launcher_path.clone(),
        ui.engine_dir.clone(),
        ui.state_path.clone(),
        crate::services::updater::Platform::host(),
        tag,
        manifest,
    ))
}

/// Screen action for `update-notes-link`: exposes the release-notes URL through
/// `UpdateUi::notes_link` and the status line. No browser process is started.
pub fn update_notes_action(s: &mut State) {
    let url = non_empty(s.update.notes_url.as_deref());
    match url {
        Some(url) => {
            s.update.notes_url = Some(url.clone());
            s.update.notes_link = Some(url.clone());
            s.update.rollback_error = None;
            s.update.rollback_message = None;
            s.update.message = Some(format!("Release-Notes: {url}"));
            s.update.error = None;
        }
        None => {
            s.update.notes_link = None;
            s.update.rollback_error = None;
            s.update.rollback_message = None;
            s.update.message = Some("Keine Release-Notes-URL vorhanden.".to_owned());
            s.update.error = None;
        }
    }
}

/// Screen action for `rollback-button`: rolls back launcher and engine through
/// the updater service over the default download fetch path.
pub fn update_rollback_action(s: &mut State) {
    let options = crate::services::download::DownloadOptions::default();
    let mut fetch = |url: &str, dest: &std::path::Path, size: u64, sha256: &str| {
        crate::services::download::download_to(url, dest, size, sha256, &options, &mut |_, _| true)
    };
    update_rollback_with_fetch(s, &mut fetch);
}

/// Testable rollback handler with an injected asset fetch path.
pub fn update_rollback_with_fetch(
    s: &mut State,
    fetch: &mut crate::services::updater::UpdateFetch<'_>,
) {
    use crate::services::updater;
    s.update.rollback_result = None;
    s.update.rollback_message = None;
    s.update.rollback_error = None;
    s.update.error = None;
    let request = match update_rollback_request(&s.update) {
        Ok(request) => request,
        Err(message) => {
            let status = format!("Rollback nicht gestartet: {message}");
            s.update.rollback_error = Some(message.clone());
            s.update.rollback_message = Some(status.clone());
            s.update.error = Some(message);
            s.update.message = Some(status);
            s.stage = Stage::Error;
            return;
        }
    };
    s.stage = Stage::Running;
    let mut progress = |_: &str, _: u64, _: u64| {};
    match updater::rollback_with(&request, fetch, &mut progress) {
        Ok(report) => {
            let status = format!(
                "Rollback erfolgreich: {} (Launcher {}, Engine {}).",
                report.tag, report.launcher_version, report.engine_version
            );
            s.update.installed_launcher = report.launcher_version.clone();
            s.update.installed_engine = Some(report.engine_version.clone());
            s.update.rollback_result = Some(report);
            s.update.rollback_message = Some(status.clone());
            s.update.error = None;
            s.update.message = Some(status);
            s.stage = Stage::Success;
        }
        Err(err) => {
            let message = err.to_string();
            let status = format!("Rollback fehlgeschlagen: {message}");
            s.update.rollback_result = None;
            s.update.rollback_error = Some(message.clone());
            s.update.rollback_message = Some(status.clone());
            s.update.error = Some(message);
            s.update.message = Some(status);
            s.stage = Stage::Error;
        }
    }
}


#[derive(Clone)]
pub struct BuildHandle {
    inner: std::sync::Arc<std::sync::Mutex<Option<crate::services::build::BuildSession>>>,
}

impl std::fmt::Debug for BuildHandle {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("BuildHandle")
    }
}

impl PartialEq for BuildHandle {
    fn eq(&self, other: &Self) -> bool {
        std::sync::Arc::ptr_eq(&self.inner, &other.inner)
    }
}

impl BuildHandle {
    fn new() -> Self {
        Self {
            inner: std::sync::Arc::new(std::sync::Mutex::new(None)),
        }
    }

    fn start(&self, request: &crate::services::build::BuildRequest) -> Result<(), String> {
        let mut guard = self
            .inner
            .lock()
            .map_err(|_| "build: Lock beschädigt.".to_owned())?;
        if guard.is_some() {
            return Err("build: es läuft bereits ein Quellcode-Build.".to_owned());
        }
        let session = crate::services::build::start_build(request)?;
        *guard = Some(session);
        Ok(())
    }

    fn cancel(&self) -> Result<crate::services::build::BuildExit, String> {
        let mut guard = self
            .inner
            .lock()
            .map_err(|_| "build: Lock beschädigt.".to_owned())?;
        match guard.as_mut() {
            Some(session) => {
                let exit = session.cancel()?;
                *guard = None;
                Ok(exit)
            }
            None => Err("build: kein laufender Quellcode-Build vorhanden.".to_owned()),
        }
    }

    fn poll(&self) -> Result<Option<crate::services::build::BuildExit>, String> {
        let mut guard = self
            .inner
            .lock()
            .map_err(|_| "build: Lock beschädigt.".to_owned())?;
        let Some(session) = guard.as_mut() else {
            return Ok(None);
        };
        let exit = session.poll()?;
        if exit.is_some() {
            *guard = None;
        }
        Ok(exit)
    }

    pub fn is_active(&self) -> bool {
        self.inner
            .lock()
            .map(|guard| guard.is_some())
            .unwrap_or(false)
    }
}

#[derive(Clone, Debug, PartialEq)]
pub struct BuildUi {
    pub local_source: rune::TextEdit,
    pub remote_ref: rune::TextEdit,
    pub preflight: Option<crate::services::build::Preflight>,
    pub status: Option<String>,
    pub error: Option<String>,
    pub progress: Option<crate::services::build::BuildProgress>,
    pub log: String,
    pub session: BuildHandle,
    pub install_dir: std::path::PathBuf,
    pub work_dir: std::path::PathBuf,
    pub log_path: std::path::PathBuf,
    pub lock_path: std::path::PathBuf,
    pub adopted: Option<crate::services::build::BuildResult>,
}

impl BuildUi {
    fn production() -> Self {
        let install_dir = std::env::current_exe()
            .ok()
            .and_then(|exe| exe.parent().map(|p| p.to_path_buf()))
            .unwrap_or_else(|| std::path::PathBuf::from("."));
        Self::with_install_dir(install_dir)
    }

    fn demo() -> Self {
        Self::with_install_dir(std::path::PathBuf::from("."))
    }

    fn with_install_dir(install_dir: std::path::PathBuf) -> Self {
        let work_dir = install_dir.join("self-build").join("work");
        let log_path = install_dir.join("self-build.log");
        let lock_path = install_dir.join("self-build.lock");
        Self {
            local_source: rune::TextEdit::new(""),
            remote_ref: rune::TextEdit::new(""),
            preflight: None,
            status: None,
            error: None,
            progress: None,
            log: String::new(),
            session: BuildHandle::new(),
            install_dir,
            work_dir,
            log_path,
            lock_path,
            adopted: None,
        }
    }

    pub fn refresh_output(&mut self) {
        match crate::services::build::read_log(&self.log_path) {
            Ok(log) => self.log = log,
            Err(err) => {
                if self.error.is_none() {
                    self.error = Some(err);
                }
            }
        }
        match crate::services::build::read_progress(&self.log_path) {
            Ok(progress) => self.progress = Some(progress),
            Err(err) => {
                if self.error.is_none() {
                    self.error = Some(err);
                }
            }
        }
    }
}

fn build_backup_path(target: &std::path::Path) -> std::path::PathBuf {
    let mut name = target
        .file_name()
        .map(|n| n.to_os_string())
        .unwrap_or_else(|| std::ffi::OsString::from("scummvm"));
    name.push(".official.bak");
    target.with_file_name(name)
}

fn install_artifact_binary(
    artifact: &std::path::Path,
    target: &std::path::Path,
) -> Result<bool, String> {
    if let Some(parent) = target.parent().filter(|p| !p.as_os_str().is_empty()) {
        std::fs::create_dir_all(parent)
            .map_err(|e| format!("build adopt: cannot create {}: {e}", parent.display()))?;
    }
    let had_original = target.exists();
    if had_original {
        let backup = build_backup_path(target);
        std::fs::copy(target, &backup).map_err(|e| {
            format!(
                "build adopt: cannot back up {} to {}: {e}",
                target.display(),
                backup.display()
            )
        })?;
    }
    let file_name = target
        .file_name()
        .and_then(|name| name.to_str())
        .ok_or_else(|| format!("build adopt: bad engine path {}", target.display()))?;
    let tmp = target.with_file_name(format!("{file_name}.adopt.tmp"));
    if let Err(err) = std::fs::copy(artifact, &tmp) {
        let _ = std::fs::remove_file(&tmp);
        return Err(format!(
            "build adopt: cannot stage {} to {}: {err}",
            artifact.display(),
            tmp.display()
        ));
    }
    if let Err(err) = std::fs::rename(&tmp, target) {
        let _ = std::fs::remove_file(&tmp);
        return Err(format!(
            "build adopt: cannot replace {}: {err}",
            target.display()
        ));
    }
    Ok(had_original)
}

fn persist_adopted_state(
    ui: &BuildUi,
    result: &crate::services::build::BuildResult,
) -> Result<(), String> {
    let state_path = ui.install_dir.join("comi-hd-state.json");
    let mut doc = match crate::services::state::read_state(&state_path)? {
        Some(doc) => doc,
        None => {
            let mut fresh = crate::services::state::StateDoc::fresh();
            fresh.launcher_version = env!("CARGO_PKG_VERSION").to_owned();
            fresh.hd_version = "none".to_owned();
            fresh
        }
    };
    doc.official_build = false;
    doc.engine_version = result.engine_version.clone();
    let binary = engine_binary_path(&ui.install_dir);
    if let Some(name) = binary.file_name().and_then(|name| name.to_str()) {
        doc.engine_file_hashes
            .insert(name.to_owned(), result.artifact_sha256.clone());
    }
    crate::services::state::write_state_atomic(&state_path, &doc)
}

/// Verifies the standard build artifact, adopts it and installs it as the
/// local engine binary while updating `comi-hd-state.json` (`official_build=false`).
pub fn adopt_build_artifact(
    ui: &mut BuildUi,
) -> Result<crate::services::build::BuildResult, String> {
    let source = ui
        .preflight
        .as_ref()
        .map(|preflight| preflight.source.clone())
        .ok_or_else(|| "Build-Uebernahme: Vorflug mit Quelle fehlt.".to_owned())?;
    let artifact = crate::services::build::check_build_artifact(&source)?;
    let result = crate::services::build::adopt(&source, &artifact)?;
    let target = engine_binary_path(&ui.install_dir);
    let had_original = install_artifact_binary(&artifact.path, &target)?;
    if let Err(err) = persist_adopted_state(ui, &result) {
        if had_original {
            let _ = std::fs::copy(build_backup_path(&target), &target);
        } else {
            let _ = std::fs::remove_file(&target);
        }
        return Err(err);
    }
    ui.adopted = Some(result.clone());
    Ok(result)
}

pub fn apply_build_exit(
    ui: &mut BuildUi,
    exit: crate::services::build::BuildExit,
) -> Stage {
    let code = exit
        .code
        .map(|value| format!("Exit {value}"))
        .unwrap_or_else(|| "ohne Exit-Code".to_owned());
    ui.log = exit.log;
    match crate::services::build::read_progress(&ui.log_path) {
        Ok(progress) => ui.progress = Some(progress),
        Err(err) => {
            if ui.error.is_none() {
                ui.error = Some(err);
            }
        }
    }
    if exit.cancelled {
        ui.error = None;
        ui.status = Some(format!(
            "Build abgebrochen ({code}). Log: {}",
            ui.log_path.display()
        ));
        Stage::Aborted
    } else if exit.success {
        ui.error = None;
        ui.adopted = None;
        match adopt_build_artifact(ui) {
            Ok(result) => {
                let status = format!(
                    "Build beendet ({code}). Uebernommen: Version {} (Commit {}, official_build=false). Log: {}",
                    result.engine_version,
                    result.commit_sha,
                    ui.log_path.display()
                );
                ui.status = Some(status);
                Stage::Success
            }
            Err(err) => {
                let message = format!("Build beendet ({code}), Uebernahme fehlgeschlagen: {err}");
                ui.error = Some(err);
                ui.status = Some(format!("{message}. Log: {}", ui.log_path.display()));
                Stage::Error
            }
        }
    } else {
        let message = format!("Build fehlgeschlagen ({code}).");
        ui.error = Some(message.clone());
        ui.status = Some(format!(
            "{message} Log: {}",
            ui.log_path.display()
        ));
        Stage::Error
    }
}

/// Screen action for `build-preflight-button`: prüft eine lokale Quelle über
/// `build::preflight` oder eine Remote-Ref über `resolve_remote_ref`,
/// `fetch_remote_source` und `preflight_source`. Fehler landen im State.
pub fn build_preflight_action(s: &mut State) {
    s.build.preflight = None;
    s.build.adopted = None;
    s.build.error = None;
    s.build.status = None;
    s.stage = Stage::Running;
    let local = s.build.local_source.text.trim().to_owned();
    let remote = s.build.remote_ref.text.trim().to_owned();
    let result: Result<crate::services::build::Preflight, String> = if !local.is_empty() {
        crate::services::build::preflight(std::path::Path::new(&local))
    } else if !remote.is_empty() {
        let work_dir = s.build.work_dir.clone();
        crate::services::build::resolve_remote_ref(&remote)
            .and_then(|resolved| {
                crate::services::build::fetch_remote_source(&resolved.ref_name, &work_dir)
            })
            .map(crate::services::build::preflight_source)
    } else {
        Err("Build-Quelle: bitte lokalen Repo-Ordner oder Remote-Ref angeben.".to_owned())
    };
    match result {
        Ok(preflight) => {
            let ready = preflight.ready();
            let commit = if preflight.source.commit_sha.trim().is_empty() {
                "(nicht ermittelbar)".to_owned()
            } else {
                preflight.source.commit_sha.clone()
            };
            let ref_name = if preflight.source.ref_name.trim().is_empty() {
                "(unbekannt)".to_owned()
            } else {
                preflight.source.ref_name.clone()
            };
            let missing = if preflight.toolchain.missing.is_empty() {
                "keine".to_owned()
            } else {
                preflight.toolchain.missing.join(", ")
            };
            let status = format!(
                "Vorflug: Commit {commit} · Ref {ref_name} · dirty={} · Toolchain fehlt: {missing}",
                if preflight.source.dirty { "ja" } else { "nein" }
            );
            s.build.preflight = Some(preflight);
            s.build.status = Some(status.clone());
            if ready {
                s.stage = Stage::Success;
            } else {
                let error = format!("Toolchain unvollständig: {missing}");
                s.build.error = Some(error.clone());
                s.build.status = Some(format!("{status} · {error}"));
                s.stage = Stage::Error;
            }
        }
        Err(err) => {
            s.build.error = Some(err.clone());
            s.build.status = Some(format!("Vorflug fehlgeschlagen: {err}"));
            s.stage = Stage::Error;
        }
    }
}

/// Screen action for `build-start-button`: startet den Build über
/// `BuildRequest` und `start_build` im Arbeitsbereich unter `install_dir`.
pub fn build_start_action(s: &mut State) {
    s.build.error = None;
    let preflight = match s.build.preflight.clone() {
        Some(preflight) => preflight,
        None => {
            let err = "Build: zuerst den Vorflug ausführen.".to_owned();
            s.build.error = Some(err.clone());
            s.build.status = Some(format!("Build nicht gestartet: {err}"));
            s.stage = Stage::Error;
            return;
        }
    };
    if !preflight.ready() {
        let missing = preflight.toolchain.missing.join(", ");
        let err = format!("Build: Toolchain unvollständig ({missing}).");
        s.build.error = Some(err.clone());
        s.build.status = Some(format!("Build nicht gestartet: {err}"));
        s.stage = Stage::Error;
        return;
    }
    if s.build.session.is_active() {
        let err = "Build: es läuft bereits ein Quellcode-Build.".to_owned();
        s.build.error = Some(err.clone());
        s.build.status = Some(format!("Build nicht gestartet: {err}"));
        s.stage = Stage::Error;
        return;
    }
    let request = crate::services::build::BuildRequest {
        source: preflight.source,
        log_path: s.build.log_path.clone(),
        lock_path: s.build.lock_path.clone(),
    };
    match s.build.session.start(&request) {
        Ok(()) => {
            s.build.progress = None;
            s.build.log.clear();
            s.build.refresh_output();
            s.build.status = Some(format!(
                "Build läuft. Log: {}",
                s.build.log_path.display()
            ));
            s.stage = Stage::Running;
        }
        Err(err) => {
            s.build.error = Some(err.clone());
            s.build.status = Some(format!("Build nicht gestartet: {err}"));
            s.stage = Stage::Error;
        }
    }
}

/// Screen action for `build-cancel-button`: bricht nur den eigenen Build-Baum
/// über `BuildSession::cancel` ab.
pub fn build_cancel_action(s: &mut State) {
    s.build.error = None;
    match s.build.session.cancel() {
        Ok(exit) => {
            s.stage = apply_build_exit(&mut s.build, exit);
        }
        Err(err) => {
            s.build.error = Some(err.clone());
            s.build.status = Some(format!("Abbruch nicht möglich: {err}"));
            s.stage = Stage::Error;
        }
    }
}

#[derive(Clone, Debug, PartialEq)]
pub struct State {
    pub page: Page,
    pub stage: Stage,
    pub language: Language,
    pub saved_size: Option<(f32, f32)>,
    pub restored: bool,
    pub last_w: f32,
    pub last_h: f32,
    pub update_notice: Option<String>,
    pub home: HomeUi,
    pub settings: SettingsUi,
    pub packs: PacksUi,
    pub update: UpdateUi,
    pub engine: EngineUi,
    pub hd_versions: HdVersionsUi,
    pub upscaler: UpscalerUi,
    pub extras: ExtrasUi,
    pub byod: ByodUi,
    pub setup: SetupUi,
    pub report: ReportUi,
    pub build: BuildUi,
}

impl Default for State {
    fn default() -> Self {
        Self::production()
    }
}

impl State {
    fn production() -> Self {
        let install_dir = std::env::current_exe()
            .ok()
            .and_then(|exe| exe.parent().map(|p| p.to_path_buf()))
            .unwrap_or_else(|| std::path::PathBuf::from("."));
        let doc = crate::services::state::read_state(&install_dir.join("comi-hd-state.json"))
            .ok()
            .flatten();
        let language = language_from_doc(doc.as_ref());
        let mut state = Self {
            page: Page::Home,
            stage: Stage::Empty,
            language,
            saved_size: load_window_size(),
            restored: false,
            last_w: 0.0,
            last_h: 0.0,
            update_notice: load_update_notice(),
            home: HomeUi::production(),
            settings: SettingsUi::production(),
            packs: PacksUi::production(),
            update: UpdateUi::production(),
            engine: EngineUi::production(),
            hd_versions: HdVersionsUi::production(),
            upscaler: UpscalerUi::production(),
            extras: ExtrasUi::production(),
            byod: ByodUi::production(),
            setup: SetupUi::production(),
            report: ReportUi::production(),
            build: BuildUi::production(),
        };
        refresh_log_preview(&mut state);
        state
    }

    /// Headless/test state without persisted window size.
    pub fn demo(page: Page, stage: Stage) -> Self {
        Self {
            page,
            stage,
            language: Language::De,
            saved_size: None,
            restored: true,
            last_w: 0.0,
            last_h: 0.0,
            update_notice: None,
            home: HomeUi::demo(),
            settings: SettingsUi::demo(),
            packs: PacksUi::demo(),
            update: UpdateUi::demo(),
            engine: EngineUi::demo(),
            hd_versions: HdVersionsUi::demo(),
            upscaler: UpscalerUi::demo(stage),
            extras: ExtrasUi::demo(),
            byod: ByodUi::demo(),
            setup: SetupUi::demo(stage),
            report: ReportUi::demo(),
            build: BuildUi::demo(),
        }
    }
}

/// Reads and clears the update result written by the helper on startup.
fn load_update_notice() -> Option<String> {
    let exe = std::env::current_exe().ok()?;
    let install_dir = exe.parent()?;
    let result = crate::services::updater::take_update_result(install_dir).ok()??;
    Some(result.notice())
}

fn config_dir() -> Option<std::path::PathBuf> {
    if let Some(dir) = std::env::var_os("XDG_CONFIG_HOME") {
        if !dir.is_empty() {
            return Some(std::path::PathBuf::from(dir).join("comi-hd-launcher"));
        }
    }
    std::env::var_os("HOME").map(|home| {
        std::path::PathBuf::from(home)
            .join(".config")
            .join("comi-hd-launcher")
    })
}

pub fn load_window_size() -> Option<(f32, f32)> {
    let path = config_dir()?.join("window.txt");
    let text = std::fs::read_to_string(path).ok()?;
    let mut parts = text.split_whitespace();
    let w: f32 = parts.next()?.parse().ok()?;
    let h: f32 = parts.next()?.parse().ok()?;
    if (420.0..=8192.0).contains(&w) && (320.0..=8192.0).contains(&h) {
        Some((w, h))
    } else {
        None
    }
}

fn save_window_size(w: f32, h: f32) {
    if let Some(dir) = config_dir() {
        let _ = std::fs::create_dir_all(&dir);
        let _ = std::fs::write(dir.join("window.txt"), format!("{} {}", w.round(), h.round()));
    }
}

/// Remember the window size the user resized to (`App::on_window_geometry`).
pub fn on_window_geometry(
    s: &mut State,
    g: rune::WindowGeometry,
    _tx: &mut rune::Tx,
) -> bool {
    if g.physical_size.0 == 0 || g.physical_size.1 == 0 || g.scale_factor <= 0.0 {
        return false;
    }
    let w = g.physical_size.0 as f32 / g.scale_factor as f32;
    let h = g.physical_size.1 as f32 / g.scale_factor as f32;
    if (w - s.last_w).abs() < 1.0 && (h - s.last_h).abs() < 1.0 {
        return false;
    }
    s.last_w = w;
    s.last_h = h;
    save_window_size(w, h);
    false
}

/// Restore the remembered window size on the first frame (`AppSpec.poll`).
pub fn poll(s: &mut State, _t: f64, tx: &mut rune::Tx) -> bool {
    if let Ok(Some(exit)) = s.build.session.poll() {
        s.stage = apply_build_exit(&mut s.build, exit);
    } else if s.build.session.is_active() {
        s.build.refresh_output();
    }
    if let Ok(Some(run)) = s.upscaler.handle.poll() {
        let phase = run.phase;
        s.upscaler.run = run;
        if s.page == Page::Upscaler {
            s.stage = match phase {
                crate::services::pipeline::RunPhase::Running => Stage::Running,
                crate::services::pipeline::RunPhase::Success => Stage::Success,
                crate::services::pipeline::RunPhase::Failed => Stage::Error,
                crate::services::pipeline::RunPhase::Aborted => Stage::Aborted,
                crate::services::pipeline::RunPhase::Ready => s.stage,
            };
        }
    }
    let _ = setup_express_poll(s);
    if s.restored {
        return false;
    }
    s.restored = true;
    if let Some((w, h)) = s.saved_size {
        tx.resize_window_instant((w, h));
    }
    false
}

pub fn view(s: &State, c: &mut Cx<State>) -> El {
    let p = theme::palette();
    let (win_w, _win_h) = c.window_size();
    let compact = win_w < 700.0;
    let pad = if compact { theme::SPACE_4 } else { theme::SPACE_6 };

    let heading = text(i18n::t(s.language, "app.title"))
        .key("title")
        .font(theme::display_style(if compact { 18.0 } else { 22.0 }, 600.0))
        .color(p.brass);
    let page_label = text(s.page.title(s.language))
        .key("header-page-title")
        .font(theme::body_style(if compact { 13.0 } else { 15.0 }, 400.0))
        .color(p.parchment_dim);

    let mut header_right = row().key("header-right").gap(theme::SPACE_2).items_center();
    if s.page != Page::Home {
        header_right = header_right.child(back_button(compact));
    }
    let header = row()
        .key("header")
        .w_full()
        .gap(theme::SPACE_3)
        .items_center()
        .justify_between()
        .child(
            col()
                .key("header-title")
                .gap(2.0)
                .child(heading)
                .child(page_label),
        )
        .child(header_right);

    let nav = nav_row(s.page, compact, s.language);

    let body = screens::screen(s.page, s.stage, compact, s)
        .key("screen-body")
        .w_full()
        .grow(1.0);

    let mut root = col()
        .key("app")
        .w_full()
        .h_full()
        .gap(theme::SPACE_4)
        .padding(pad)
        .fill(p.ocean_deep)
        .child(header)
        .child(nav);
    if s.page == Page::Update {
        if let Some(notice) = &s.update_notice {
            root = root.child(
                text(notice.clone())
                    .key("update-result-notice")
                    .font(theme::body_style(if compact { 12.0 } else { 13.0 }, 500.0))
                    .color(p.tropic_light)
                    .wrap(),
            );
        }
    }
    root.child(body)
}

fn back_button(compact: bool) -> El {
    let p = theme::palette();
    let style = theme::tab_style();
    el()
        .key("back-button")
        .role("button")
        .label("Zurück")
        .focusable(true)
        .on_press(|s: &mut State| s.page = Page::Home)
        .child(
            text("Zurück")
                .font(theme::body_style(if compact { 13.0 } else { 14.0 }, 500.0))
                .color(style.inactive_text),
        )
        .fill(p.ocean)
        .radius(style.radius)
        .border(style.border_width, style.border)
        .px(style.padding_x)
        .py(style.padding_y)
}

fn nav_row(current: Page, compact: bool, language: Language) -> El {
    nav_row_for(Platform::host(), current, compact, language)
}

fn nav_row_for(
    platform: Platform,
    current: Page,
    compact: bool,
    language: Language,
) -> El {
    let tab = theme::tab_style();
    let hidden_nav = |page: Page| matches!(page, Page::Logs | Page::Versions | Page::Engine | Page::Build);
    let extra_nav = hidden_nav(current);
    let nav_px = if extra_nav { 8.0 } else { tab.padding_x };
    let nav_gap = if extra_nav { 4.0 } else { theme::SPACE_2 };
    let mut items = Vec::new();
    for page in Page::all_for(platform) {
        if hidden_nav(page) && page != current {
            continue;
        }
        let active = page == current;
        let fill = if active { tab.active_fill } else { tab.inactive_fill };
        let color = if active { tab.active_text } else { tab.inactive_text };
        let label = i18n::t(language, page.nav_translation_key());
        let mut button = el()
            .key(page.nav_key())
            .role("tab")
            .label(label)
            .focusable(true)
            .on_press(move |s: &mut State| s.page = page)
            .fill(fill)
            .radius(tab.radius)
            .border(tab.border_width, tab.border)
            .px(nav_px)
            .py(tab.padding_y)
            .child(
                text(label)
                    .font(theme::body_style(if compact { 12.0 } else { 13.0 }, if active { 600.0 } else { 500.0 }))
                    .color(color),
            );
        if active {
            button = button.current(rune::Current::Page);
        }
        items.push(button);
    }
    row()
        .key("nav")
        .w_full()
        .gap(nav_gap)
        .flex_wrap()
        .children(items)
}
