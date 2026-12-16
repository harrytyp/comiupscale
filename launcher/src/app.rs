//! App shell: pages, demo stages, navigation and the outer window layout.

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

#[derive(Clone, Debug, PartialEq)]
pub struct State {
    pub page: Page,
    pub stage: Stage,
    pub saved_size: Option<(f32, f32)>,
    pub restored: bool,
    pub last_w: f32,
    pub last_h: f32,
    pub update_notice: Option<String>,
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

    let body = screens::screen(s.page, s.stage, compact)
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
