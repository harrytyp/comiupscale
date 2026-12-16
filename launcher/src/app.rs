//! App shell: pages, demo stages, navigation and the outer window layout.

use std::collections::{BTreeMap, BTreeSet};
use rune::{Cx, El, col, el, row, text};

use crate::screens;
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
}

impl Page {
    pub const ALL: [Page; 10] = [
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
    ];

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
            other => Err(format!(
                "unknown page {other:?}; supported pages: home, setup, packs, upscaler, extras, settings, update, logs, versions, engine"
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
        }
    }

    pub fn title(self) -> &'static str {
        match self {
            Self::Home => "Übersicht",
            Self::Setup => "Einrichtung",
            Self::Packs => "HD-Pakete",
            Self::Upscaler => "Upscaler",
            Self::Extras => "Extras",
            Self::Settings => "Einstellungen",
            Self::Update => "Update",
            Self::Logs => "Logs",
            Self::Versions => "Versionen",
            Self::Engine => "Engine",
        }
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
}

impl Stage {
    pub const ALL: [Stage; 5] = [
        Stage::Empty,
        Stage::Running,
        Stage::Error,
        Stage::Success,
        Stage::Disabled,
    ];

    pub fn parse(value: &str) -> Result<Self, String> {
        match value {
            "empty" => Ok(Self::Empty),
            "running" => Ok(Self::Running),
            "error" => Ok(Self::Error),
            "success" => Ok(Self::Success),
            "disabled" => Ok(Self::Disabled),
            other => Err(format!(
                "unknown state {other:?}; supported states: empty, running, error, success, disabled"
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
        }
    }

    pub fn badge(self) -> &'static str {
        match self {
            Self::Empty => "Leer",
            Self::Running => "Läuft",
            Self::Error => "Fehler",
            Self::Success => "Fertig",
            Self::Disabled => "Gesperrt",
        }
    }
}

/// Live state for the engine version screen. The catalog and the on-disk
/// locations come from the real installation; `switch_engine` is called by the
/// screen action below.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct EngineUi {
    pub catalog: crate::services::engine_versions::EngineCatalog,
    pub catalog_error: Option<String>,
    pub platform: String,
    pub engine_dir: std::path::PathBuf,
    pub cache_dir: std::path::PathBuf,
    pub state_path: std::path::PathBuf,
    pub installed_version: Option<String>,
    pub selected_version: Option<String>,
    pub report: Option<crate::services::engine_versions::EngineSwitchReport>,
    pub error: Option<String>,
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
            installed_version,
            selected_version,
            report: None,
            error: None,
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
            installed_version: Some("v0.0.75".to_owned()),
            selected_version: Some("v0.0.75".to_owned()),
            report: None,
            error: None,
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
#[derive(Clone, Debug, PartialEq, Eq)]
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
}

/// Screen action for `engine-switch-button`: real version switch via service.
pub fn engine_switch_action(s: &mut State) {
    match s.engine.switch_selected() {
        Ok(_) => s.stage = Stage::Success,
        Err(_) => s.stage = Stage::Error,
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

#[derive(Clone, Debug, PartialEq)]
pub struct State {
    pub page: Page,
    pub stage: Stage,
    pub saved_size: Option<(f32, f32)>,
    pub restored: bool,
    pub last_w: f32,
    pub last_h: f32,
    pub update_notice: Option<String>,
    pub engine: EngineUi,
    pub extras: ExtrasUi,
}

impl Default for State {
    fn default() -> Self {
        Self {
            page: Page::Home,
            stage: Stage::Empty,
            saved_size: load_window_size(),
            restored: false,
            last_w: 0.0,
            last_h: 0.0,
            update_notice: load_update_notice(),
            engine: EngineUi::production(),
            extras: ExtrasUi::production(),
        }
    }
}

impl State {
    /// Headless/test state without persisted window size.
    pub fn demo(page: Page, stage: Stage) -> Self {
        Self {
            page,
            stage,
            saved_size: None,
            restored: true,
            last_w: 0.0,
            last_h: 0.0,
            update_notice: None,
            engine: EngineUi::demo(),
            extras: ExtrasUi::demo(),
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

    let heading = text("COMI HD Launcher")
        .key("title")
        .font(theme::display_style(if compact { 18.0 } else { 22.0 }, 600.0))
        .color(p.brass);
    let page_label = text(s.page.title())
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

    let nav = nav_row(s.page, compact);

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

fn nav_row(current: Page, compact: bool) -> El {
    let tab = theme::tab_style();
    let hidden_nav = |page: Page| matches!(page, Page::Logs | Page::Versions | Page::Engine);
    let extra_nav = hidden_nav(current);
    let nav_px = if extra_nav { 8.0 } else { tab.padding_x };
    let nav_gap = if extra_nav { 4.0 } else { theme::SPACE_2 };
    let mut items = Vec::new();
    for page in Page::ALL {
        if hidden_nav(page) && page != current {
            continue;
        }
        let active = page == current;
        let fill = if active { tab.active_fill } else { tab.inactive_fill };
        let color = if active { tab.active_text } else { tab.inactive_text };
        let mut button = el()
            .key(page.nav_key())
            .role("tab")
            .label(page.title())
            .focusable(true)
            .on_press(move |s: &mut State| s.page = page)
            .fill(fill)
            .radius(tab.radius)
            .border(tab.border_width, tab.border)
            .px(nav_px)
            .py(tab.padding_y)
            .child(
                text(page.title())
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
