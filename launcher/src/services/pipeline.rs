//! Full-Upscaler-Bridge: Kindprozess mit Argumentliste (keine Shell), JSON-Zeilen-Events,
//! Vorflug, Abbruch nur des eigenen Prozessbaums, Wiederaufnahme und Maschinen-Lock.

use std::io::{BufRead, BufReader, Write};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, ExitStatus, Stdio};
use std::sync::mpsc::{Receiver, RecvError, TryRecvError};
use std::thread::JoinHandle;

use super::json::{self, Json};
use super::lock::Lock;
use super::state::{UpscalerResult, write_upscaler_result};

pub const REQUIRED_DISK_BYTES: u64 = 12 * 1024 * 1024 * 1024;
pub const REQUIRED_RAM_BYTES: u64 = 4 * 1024 * 1024 * 1024;

pub const DEFAULT_STEPS: [&str; 13] = [
    "System pruefen",
    "Spielordner pruefen",
    "Download pruefen",
    "Extraktion",
    "Hochskalieren",
    "Videos",
    "Alpha-Fixup",
    "Alpha-Bleed",
    "Deploy",
    "Manifest",
    "Randpruefung",
    "Packcheck",
    "Zusammenfassung",
];

/// Abbild der Optionen aus `config.yaml` fuer den Full-Lauf.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct UpscaleConfig {
    pub mode: String,
    pub game_path: String,
    pub install_ziel: String,
    pub upscale_enabled: bool,
    pub engine: String,
    pub model: String,
    pub scale: u32,
    pub gpu: String,
    pub tile_size: u32,
    pub backend: String,
    pub kaggle_dataset_slug: String,
    pub kaggle_kernel_slug: String,
    pub kaggle_accelerator: String,
    pub kaggle_timeout_min: u32,
    pub alpha_enabled: bool,
    pub alpha_filter: String,
    pub alpha_edge: String,
    pub keyfill: bool,
    pub key_distance: u32,
    pub key_transparent: bool,
}

impl Default for UpscaleConfig {
    fn default() -> Self {
        Self {
            mode: "express".to_owned(),
            game_path: String::new(),
            install_ziel: String::new(),
            upscale_enabled: true,
            engine: "realesrgan-ncnn-vulkan".to_owned(),
            model: "realesrgan-x4plus-anime".to_owned(),
            scale: 4,
            gpu: "auto".to_owned(),
            tile_size: 0,
            backend: "local".to_owned(),
            kaggle_dataset_slug: String::new(),
            kaggle_kernel_slug: String::new(),
            kaggle_accelerator: "NvidiaTeslaT4".to_owned(),
            kaggle_timeout_min: 60,
            alpha_enabled: true,
            alpha_filter: "lanczos".to_owned(),
            alpha_edge: "filter".to_owned(),
            keyfill: true,
            key_distance: 20,
            key_transparent: true,
        }
    }
}

fn strip_comment(line: &str) -> &str {
    let mut quote: Option<char> = None;
    let mut end = line.len();
    for (idx, ch) in line.char_indices() {
        match quote {
            Some(q) => {
                if ch == q {
                    quote = None;
                }
            }
            None => {
                if ch == '"' || ch == '\'' {
                    quote = Some(ch);
                } else if ch == '#' {
                    end = idx;
                    break;
                }
            }
        }
    }
    &line[..end]
}

fn unquote(value: &str) -> String {
    let value = value.trim();
    if value.len() >= 2 {
        let bytes = value.as_bytes();
        if (bytes[0] == b'"' && bytes[value.len() - 1] == b'"')
            || (bytes[0] == b'\'' && bytes[value.len() - 1] == b'\'')
        {
            return value[1..value.len() - 1].to_owned();
        }
    }
    value.to_owned()
}

fn parse_bool(value: &str, default: bool) -> bool {
    match value.trim().to_ascii_lowercase().as_str() {
        "true" | "yes" | "on" | "1" => true,
        "false" | "no" | "off" | "0" => false,
        _ => default,
    }
}

fn parse_u32(value: &str, default: u32) -> u32 {
    value.trim().parse::<u32>().unwrap_or(default)
}

/// Liest die relevanten Felder aus `config.yaml` ohne YAML-Abhaengigkeit.
pub fn parse_config(text: &str) -> UpscaleConfig {
    let mut cfg = UpscaleConfig::default();
    let mut top = String::new();
    let mut sub = String::new();
    for raw in text.lines() {
        let cleaned = strip_comment(raw).trim_end();
        if cleaned.trim().is_empty() {
            continue;
        }
        let indent = cleaned.len() - cleaned.trim_start().len();
        let trimmed = cleaned.trim();
        let Some((key, value)) = trimmed.split_once(':') else {
            continue;
        };
        let key = key.trim();
        let value = value.trim();
        let quoted = unquote(value);
        match indent {
            0 => {
                top = key.to_owned();
                sub.clear();
                if key == "mode" && !value.is_empty() {
                    cfg.mode = quoted;
                }
            }
            2 => {
                if value.is_empty() {
                    sub = key.to_owned();
                    continue;
                }
                match top.as_str() {
                    "game" => {
                        if key == "path" {
                            cfg.game_path = quoted;
                        }
                    }
                    "install" => {
                        if key == "ziel" {
                            cfg.install_ziel = quoted;
                        }
                    }
                    "upscale" => match key {
                        "enabled" => cfg.upscale_enabled = parse_bool(value, cfg.upscale_enabled),
                        "engine" => cfg.engine = quoted,
                        "model" => cfg.model = quoted,
                        "scale" => cfg.scale = parse_u32(value, cfg.scale),
                        "gpu" => cfg.gpu = quoted,
                        "tile_size" => cfg.tile_size = parse_u32(value, cfg.tile_size),
                        "backend" => cfg.backend = quoted,
                        "kaggle" => sub = key.to_owned(),
                        _ => {}
                    },
                    "alpha" => match key {
                        "enabled" => cfg.alpha_enabled = parse_bool(value, cfg.alpha_enabled),
                        "filter" => cfg.alpha_filter = quoted,
                        "edge" => cfg.alpha_edge = quoted,
                        "keyfill" => cfg.keyfill = parse_bool(value, cfg.keyfill),
                        "key_distance" => {
                            cfg.key_distance = parse_u32(value, cfg.key_distance)
                        }
                        "key_transparent" => {
                            cfg.key_transparent = parse_bool(value, cfg.key_transparent)
                        }
                        _ => {}
                    },
                    _ => {}
                }
            }
            4 => {
                if top == "upscale" && sub == "kaggle" {
                    match key {
                        "dataset_slug" => cfg.kaggle_dataset_slug = quoted,
                        "kernel_slug" => cfg.kaggle_kernel_slug = quoted,
                        "accelerator" => cfg.kaggle_accelerator = quoted,
                        "timeout_min" => {
                            cfg.kaggle_timeout_min = parse_u32(value, cfg.kaggle_timeout_min)
                        }
                        _ => {}
                    }
                }
            }
            _ => {}
        }
    }
    cfg
}

pub fn load_config(path: &Path) -> Result<UpscaleConfig, String> {
    let text = std::fs::read_to_string(path)
        .map_err(|e| format!("config: cannot read {}: {e}", path.display()))?;
    Ok(parse_config(&text))
}

/// Ein Ereignis aus der JSON-Zeilen-Schnittstelle der Bridge.
#[derive(Clone, Debug, PartialEq)]
pub enum Event {
    StepStart {
        index: usize,
        name: String,
        total: usize,
    },
    Progress {
        index: usize,
        fraction: f32,
    },
    Result {
        index: usize,
        status: String,
    },
    Log {
        message: String,
    },
    Error {
        message: String,
        step: Option<String>,
    },
    Done {
        status: String,
        exit: i32,
    },
}

fn json_uint(value: &Json, field: &str) -> Result<usize, String> {
    match value {
        Json::Num(n) if n.is_finite() && n.fract() == 0.0 && *n >= 0.0 => Ok(*n as usize),
        _ => Err(format!(
            "event: field `{field}` must be a non-negative integer"
        )),
    }
}

fn json_int(value: &Json, field: &str) -> Result<i32, String> {
    match value {
        Json::Num(n)
            if n.is_finite()
                && n.fract() == 0.0
                && *n >= i32::MIN as f64
                && *n <= i32::MAX as f64 =>
        {
            Ok(*n as i32)
        }
        _ => Err(format!("event: field `{field}` must be an integer")),
    }
}

fn required_str<'a>(root: &'a Json, field: &str) -> Result<&'a str, String> {
    root.str_field(field)
        .ok_or_else(|| format!("event: missing string field `{field}`"))
}

/// Parst genau eine JSON-Zeile nach dem Ereignisvertrag.
pub fn parse_event(line: &str) -> Result<Event, String> {
    let root = json::parse(line.trim()).map_err(|e| format!("event: {e}"))?;
    let kind = required_str(&root, "type")?;
    match kind {
        "step_start" => {
            let index = json_uint(
                root.get("index")
                    .ok_or_else(|| "event: missing field `index`".to_owned())?,
                "index",
            )?;
            let name = required_str(&root, "name")?.to_owned();
            let total = json_uint(
                root.get("total")
                    .ok_or_else(|| "event: missing field `total`".to_owned())?,
                "total",
            )?;
            Ok(Event::StepStart {
                index,
                name,
                total,
            })
        }
        "progress" => {
            let index = json_uint(
                root.get("index")
                    .ok_or_else(|| "event: missing field `index`".to_owned())?,
                "index",
            )?;
            let fraction = root
                .num_field("fraction")
                .ok_or_else(|| "event: missing number field `fraction`".to_owned())?;
            if !fraction.is_finite() {
                return Err("event: field `fraction` must be finite".to_owned());
            }
            Ok(Event::Progress {
                index,
                fraction: fraction.clamp(0.0, 1.0) as f32,
            })
        }
        "result" => {
            let index = json_uint(
                root.get("index")
                    .ok_or_else(|| "event: missing field `index`".to_owned())?,
                "index",
            )?;
            let status = required_str(&root, "status")?;
            if status != "ok" && status != "skipped" {
                return Err(format!(
                    "event: result status must be `ok` or `skipped`, got {status:?}"
                ));
            }
            Ok(Event::Result {
                index,
                status: status.to_owned(),
            })
        }
        "log" => {
            let message = required_str(&root, "message")?.to_owned();
            Ok(Event::Log { message })
        }
        "error" => {
            let message = required_str(&root, "message")?.to_owned();
            let step = match root.get("step") {
                Some(Json::Str(s)) => Some(s.clone()),
                _ => None,
            };
            Ok(Event::Error { message, step })
        }
        "done" => {
            let status = required_str(&root, "status")?;
            if status != "ok" && status != "aborted" && status != "failed" {
                return Err(format!(
                    "event: done status must be `ok`, `aborted` or `failed`, got {status:?}"
                ));
            }
            let exit = json_int(
                root.get("exit")
                    .ok_or_else(|| "event: missing field `exit`".to_owned())?,
                "exit",
            )?;
            Ok(Event::Done {
                status: status.to_owned(),
                exit,
            })
        }
        other => Err(format!("event: unknown type {other:?}")),
    }
}

fn event_log_line(event: &Event) -> String {
    match event {
        Event::StepStart {
            index,
            name,
            total,
        } => format!("[step {}/{}] {name}", index + 1, total),
        Event::Progress { index, fraction } => {
            format!("[progress {index}] {:.0} %", fraction * 100.0)
        }
        Event::Result { index, status } => format!("[result {index}] {status}"),
        Event::Log { message } => message.clone(),
        Event::Error { message, step } => match step {
            Some(step) => format!("[error {step}] {message}"),
            None => format!("[error] {message}"),
        },
        Event::Done { status, exit } => format!("[done] {status} exit={exit}"),
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum RunPhase {
    Ready,
    Running,
    Success,
    Failed,
    Aborted,
}

impl RunPhase {
    pub fn id(self) -> &'static str {
        match self {
            Self::Ready => "ready",
            Self::Running => "running",
            Self::Success => "success",
            Self::Failed => "failed",
            Self::Aborted => "aborted",
        }
    }

    pub fn label(self) -> &'static str {
        match self {
            Self::Ready => "Bereit",
            Self::Running => "Laeuft",
            Self::Success => "Fertig",
            Self::Failed => "Fehler",
            Self::Aborted => "Abgebrochen",
        }
    }

    pub fn is_terminal(self) -> bool {
        matches!(self, Self::Success | Self::Failed | Self::Aborted)
    }
}

#[derive(Clone, Debug, PartialEq)]
pub struct StepRun {
    pub index: usize,
    pub name: String,
    pub fraction: f32,
    pub status: String,
}

#[derive(Clone, Debug, PartialEq)]
pub struct RunState {
    pub phase: RunPhase,
    pub steps: Vec<StepRun>,
    pub total: usize,
    pub current: Option<usize>,
    pub percent: f32,
    pub logs: Vec<String>,
    pub error: Option<String>,
    pub error_step: Option<String>,
    pub exit: Option<i32>,
    pub target: String,
    pub resume: bool,
    pub results: Vec<(usize, String)>,
}

impl RunState {
    pub fn ready(target: impl Into<String>, resume: bool) -> Self {
        let target = target.into();
        let mut state = Self {
            phase: RunPhase::Ready,
            steps: Vec::new(),
            total: 0,
            current: None,
            percent: 0.0,
            logs: Vec::new(),
            error: None,
            error_step: None,
            exit: None,
            target,
            resume,
            results: Vec::new(),
        };
        state.ensure_steps(DEFAULT_STEPS.len());
        state
    }

    fn ensure_steps(&mut self, count: usize) {
        while self.steps.len() < count {
            let index = self.steps.len();
            let name = DEFAULT_STEPS
                .get(index)
                .copied()
                .unwrap_or("Schritt")
                .to_owned();
            self.steps.push(StepRun {
                index,
                name,
                fraction: 0.0,
                status: "offen".to_owned(),
            });
        }
        if count > self.total {
            self.total = count;
        }
        if self.total == 0 && !self.steps.is_empty() {
            self.total = self.steps.len();
        }
    }

    fn recompute_percent(&mut self) {
        if self.phase == RunPhase::Success {
            self.percent = 1.0;
            return;
        }
        if self.total == 0 {
            self.percent = 0.0;
            return;
        }
        if let Some(index) = self.current {
            let fraction = self
                .steps
                .get(index)
                .map(|s| s.fraction)
                .unwrap_or(0.0)
                .clamp(0.0, 1.0);
            self.percent = ((index as f32 + fraction) / self.total as f32).clamp(0.0, 1.0);
            return;
        }
        let done = self
            .steps
            .iter()
            .filter(|s| s.status == "ok" || s.status == "skipped")
            .count();
        self.percent = (done as f32 / self.total as f32).clamp(0.0, 1.0);
    }

    pub fn apply(&mut self, event: &Event) {
        match event {
            Event::StepStart {
                index,
                name,
                total,
            } => {
                let wanted = (*total).max(*index + 1);
                if wanted > 0 && self.steps.len() > wanted {
                    self.steps.truncate(wanted);
                }
                self.ensure_steps(wanted);
                self.total = wanted;
                if let Some(step) = self.steps.get_mut(*index) {
                    step.name = name.clone();
                    step.fraction = 0.0;
                    step.status = "laeuft".to_owned();
                }
                self.current = Some(*index);
                self.phase = RunPhase::Running;
                self.recompute_percent();
            }
            Event::Progress { index, fraction } => {
                self.ensure_steps(*index + 1);
                if let Some(step) = self.steps.get_mut(*index) {
                    step.fraction = fraction.clamp(0.0, 1.0);
                    if step.status == "offen" {
                        step.status = "laeuft".to_owned();
                    }
                }
                self.current = Some(*index);
                self.phase = RunPhase::Running;
                self.recompute_percent();
            }
            Event::Result { index, status } => {
                self.ensure_steps(*index + 1);
                if let Some(step) = self.steps.get_mut(*index) {
                    step.status = status.clone();
                    if status == "ok" {
                        step.fraction = 1.0;
                    }
                }
                self.results.retain(|(i, _)| i != index);
                self.results.push((*index, status.clone()));
                if self.current == Some(*index) {
                    self.current = None;
                }
                if self.phase != RunPhase::Failed {
                    self.phase = RunPhase::Running;
                }
                self.recompute_percent();
            }
            Event::Log { message } => {
                self.logs.push(message.clone());
            }
            Event::Error { message, step } => {
                self.error = Some(message.clone());
                self.error_step = step.clone();
                self.phase = RunPhase::Failed;
                if let Some(step_name) = step {
                    if let Some(active) = self.current {
                        if let Some(s) = self.steps.get_mut(active) {
                            if &s.name == step_name || s.status == "laeuft" {
                                s.status = "fehler".to_owned();
                            }
                        }
                    } else if let Some(s) = self
                        .steps
                        .iter_mut()
                        .find(|s| &s.name == step_name)
                    {
                        s.status = "fehler".to_owned();
                    }
                }
            }
            Event::Done { status, exit } => {
                self.exit = Some(*exit);
                match status.as_str() {
                    "ok" => {
                        self.phase = RunPhase::Success;
                        self.percent = 1.0;
                        for step in &mut self.steps {
                            if step.status == "laeuft" {
                                step.status = "ok".to_owned();
                                step.fraction = 1.0;
                            }
                        }
                    }
                    "aborted" => {
                        self.phase = RunPhase::Aborted;
                    }
                    _ => {
                        self.phase = RunPhase::Failed;
                        if self.error.is_none() {
                            self.error = Some(format!(
                                "Full-Lauf fehlgeschlagen (Exit-Code {exit})."
                            ));
                        }
                    }
                }
            }
        }
    }

    pub fn active_step(&self) -> Option<&StepRun> {
        if let Some(index) = self.current {
            return self.steps.get(index);
        }
        self.steps
            .iter()
            .find(|s| s.status == "laeuft" || s.status == "fehler")
            .or_else(|| self.steps.iter().find(|s| s.status != "offen"))
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct PreflightFacts {
    pub platform: String,
    pub vulkan_available: bool,
    pub ram_available_bytes: u64,
    pub ram_required_bytes: u64,
    pub disk_free_bytes: u64,
    pub disk_required_bytes: u64,
    pub missing_components: Vec<String>,
}

impl PreflightFacts {
    pub fn healthy() -> Self {
        Self {
            platform: "linux-x64".to_owned(),
            vulkan_available: true,
            ram_available_bytes: 6 * 1024 * 1024 * 1024,
            ram_required_bytes: REQUIRED_RAM_BYTES,
            disk_free_bytes: 48 * 1024 * 1024 * 1024,
            disk_required_bytes: REQUIRED_DISK_BYTES,
            missing_components: Vec::new(),
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct PreflightCheck {
    pub id: String,
    pub label: String,
    pub ok: bool,
    pub detail: String,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct PreflightReport {
    pub checks: Vec<PreflightCheck>,
    pub errors: Vec<String>,
    pub ok: bool,
    pub express_offered: bool,
}

impl PreflightReport {
    pub fn message(&self) -> String {
        if self.errors.is_empty() {
            "Vorflug ok: GPU/Vulkan, RAM, Plattenplatz und Komponenten bereit.".to_owned()
        } else {
            format!("{} Stattdessen Express anbieten.", self.errors.join(" "))
        }
    }
}

fn format_bytes(bytes: u64) -> String {
    let gb = bytes as f64 / (1024.0 * 1024.0 * 1024.0);
    format!("{gb:.1} GB")
}

pub fn check_preflight(facts: &PreflightFacts) -> PreflightReport {
    let mut checks = Vec::new();
    let mut errors = Vec::new();
    let supported_platforms = ["linux-x64", "windows-x64", "macos-arm64"];
    let platform_ok = supported_platforms.contains(&facts.platform.as_str());
    checks.push(PreflightCheck {
        id: "platform".to_owned(),
        label: "Betriebssystem/Architektur".to_owned(),
        ok: platform_ok,
        detail: if platform_ok {
            format!("erkannte Plattform: {}", facts.platform)
        } else {
            format!(
                "erkannte Plattform: {}; unterstuetzt: {}",
                facts.platform,
                supported_platforms.join(", ")
            )
        },
    });
    if !platform_ok {
        errors.push(format!(
            "Vorflug: nicht unterstuetzte Plattform {} (unterstuetzt: {}).",
            facts.platform,
            supported_platforms.join(", ")
        ));
    }

    let gpu_ok = facts.vulkan_available;
    checks.push(PreflightCheck {
        id: "gpu".to_owned(),
        label: "GPU/Vulkan".to_owned(),
        ok: gpu_ok,
        detail: if gpu_ok {
            "Vulkan-Geraet gefunden".to_owned()
        } else {
            "keine Vulkan-faehige GPU gefunden".to_owned()
        },
    });
    if !gpu_ok {
        errors.push("Vorflug: keine Vulkan-faehige GPU gefunden (GPU/Vulkan fehlt).".to_owned());
    }

    let ram_ok = facts.ram_available_bytes >= facts.ram_required_bytes;
    checks.push(PreflightCheck {
        id: "ram".to_owned(),
        label: "RAM".to_owned(),
        ok: ram_ok,
        detail: format!(
            "frei {}, benoetigt {}",
            format_bytes(facts.ram_available_bytes),
            format_bytes(facts.ram_required_bytes)
        ),
    });
    if !ram_ok {
        errors.push(format!(
            "Vorflug: zu wenig RAM: benoetigt {}, frei sind {}.",
            format_bytes(facts.ram_required_bytes),
            format_bytes(facts.ram_available_bytes)
        ));
    }

    let disk_ok = facts.disk_free_bytes >= facts.disk_required_bytes;
    checks.push(PreflightCheck {
        id: "disk".to_owned(),
        label: "Plattenplatz".to_owned(),
        ok: disk_ok,
        detail: format!(
            "frei {}, benoetigt {}",
            format_bytes(facts.disk_free_bytes),
            format_bytes(facts.disk_required_bytes)
        ),
    });
    if !disk_ok {
        errors.push(format!(
            "Vorflug: nicht genug Plattenplatz: Der Lauf braucht {}, frei sind {}.",
            format_bytes(facts.disk_required_bytes),
            format_bytes(facts.disk_free_bytes)
        ));
    }

    let components_ok = facts.missing_components.is_empty();
    checks.push(PreflightCheck {
        id: "components".to_owned(),
        label: "Komponenten".to_owned(),
        ok: components_ok,
        detail: if components_ok {
            "alle Komponenten vorhanden".to_owned()
        } else {
            format!("fehlt: {}", facts.missing_components.join(", "))
        },
    });
    if !components_ok {
        errors.push(format!(
            "Vorflug: fehlende Komponenten: {}.",
            facts.missing_components.join(", ")
        ));
    }

    let ok = errors.is_empty();
    PreflightReport {
        ok,
        checks,
        errors,
        express_offered: !ok,
    }
}

fn detect_vulkan() -> bool {
    if !cfg!(target_os = "linux") {
        return true;
    }
    for dir in ["/etc/vulkan/icd.d", "/usr/share/vulkan/icd.d"] {
        if std::fs::read_dir(dir)
            .map(|mut entries| entries.next().is_some())
            .unwrap_or(false)
        {
            return true;
        }
    }
    [
        "/usr/lib/chromium/vk_swiftshader_icd.json",
        "/usr/lib/x86_64-linux-gnu/vulkan/icd.d/lvp_icd.x86_64.json",
        "/usr/lib/x86_64-linux-gnu/vulkan/icd.d/lvp_icd.json",
        "/usr/share/vulkan/icd.d/lvp_icd.x86_64.json",
    ]
    .iter()
    .any(|path| Path::new(path).is_file())
}

fn available_ram_bytes() -> u64 {
    let Ok(text) = std::fs::read_to_string("/proc/meminfo") else {
        return u64::MAX;
    };
    for line in text.lines() {
        if let Some(rest) = line.strip_prefix("MemAvailable:") {
            if let Some(kb) = rest
                .split_whitespace()
                .next()
                .and_then(|value| value.parse::<u64>().ok())
            {
                return kb.saturating_mul(1024);
            }
        }
    }
    u64::MAX
}

fn existing_dir(path: &Path) -> PathBuf {
    let mut current = if path.as_os_str().is_empty() {
        PathBuf::from(".")
    } else {
        path.to_path_buf()
    };
    for _ in 0..64 {
        if current.is_dir() {
            return current;
        }
        match current.parent() {
            Some(parent) if !parent.as_os_str().is_empty() => {
                current = parent.to_path_buf();
            }
            _ => break,
        }
    }
    PathBuf::from(".")
}

pub(crate) fn free_disk_bytes(path: &Path) -> u64 {
    let dir = existing_dir(path);
    let output = Command::new("df").arg("-Pk").arg(&dir).output();
    match output {
        Ok(output) if output.status.success() => {
            let text = String::from_utf8_lossy(&output.stdout);
            let Some(line) = text.lines().rev().find(|line| !line.trim().is_empty()) else {
                return 0;
            };
            let columns: Vec<&str> = line.split_whitespace().collect();
            columns
                .get(3)
                .and_then(|value| value.parse::<u64>().ok())
                .map(|kb| kb.saturating_mul(1024))
                .unwrap_or(0)
        }
        _ => 0,
    }
}

/// Ermittelt die Vorflug-Werte der aktuellen Maschine fuer den Zielordner.
pub fn preflight_facts(
    _config: &UpscaleConfig,
    target_dir: &Path,
    missing_components: Vec<String>,
) -> PreflightFacts {
    PreflightFacts {
        platform: crate::services::updater::Platform::host().id(),
        vulkan_available: detect_vulkan(),
        ram_available_bytes: available_ram_bytes(),
        ram_required_bytes: REQUIRED_RAM_BYTES,
        disk_free_bytes: free_disk_bytes(target_dir),
        disk_required_bytes: REQUIRED_DISK_BYTES,
        missing_components,
    }
}

/// Startbeschreibung der Bridge; `program` + `args` werden als Argumentliste uebergeben.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct BridgeRequest {
    pub program: PathBuf,
    pub args: Vec<String>,
    pub config_path: PathBuf,
    pub target_dir: PathBuf,
    pub resume: bool,
    pub lock_path: PathBuf,
    pub cancel_file: PathBuf,
    pub log_path: Option<PathBuf>,
    pub state_path: PathBuf,
}

impl BridgeRequest {
    pub fn command_args(&self) -> Vec<String> {
        let mut args = self.args.clone();
        args.push("--config".to_owned());
        args.push(self.config_path.to_string_lossy().into_owned());
        args.push("--target".to_owned());
        args.push(self.target_dir.to_string_lossy().into_owned());
        args.push("--json-events".to_owned());
        args.push("--abort-file".to_owned());
        args.push(self.cancel_file.to_string_lossy().into_owned());
        if self.resume {
            args.push("--resume".to_owned());
        }
        args
    }
}

struct EventReader {
    rx: Receiver<Result<Event, String>>,
    handle: Option<JoinHandle<()>>,
    eof: bool,
}

pub struct RunningPipeline {
    child: Child,
    reader: EventReader,
    lock: Option<Lock>,
    state: RunState,
    cancel_file: PathBuf,
    log_file: Option<std::fs::File>,
    state_path: PathBuf,
    cancel_requested: bool,
    done_event: bool,
    finished: bool,
}

fn terminate_process_tree(pid: u32) -> Result<(), String> {
    #[cfg(unix)]
    {
        let group = format!("-{pid}");
        let _ = Command::new("kill")
            .args(["-TERM", "--", group.as_str()])
            .status();
        std::thread::sleep(std::time::Duration::from_millis(30));
        let _ = Command::new("kill")
            .args(["-KILL", "--", group.as_str()])
            .status();
        Ok(())
    }
    #[cfg(windows)]
    {
        let pid_text = pid.to_string();
        Command::new("taskkill")
            .args(["/PID", pid_text.as_str(), "/T", "/F"])
            .status()
            .map(|_| ())
            .map_err(|e| format!("pipeline: taskkill failed: {e}"))
    }
    #[cfg(not(any(unix, windows)))]
    {
        let _ = pid;
        Err("pipeline: no process-tree termination on this platform".to_owned())
    }
}

/// Startet die Bridge nach erfolgreichem Vorflug und unter dem Maschinen-Lock.
/// Alle Argumente gehen als Liste an das Kind, nie ueber eine Shell.
pub fn start_run(
    request: &BridgeRequest,
    facts: &PreflightFacts,
) -> Result<RunningPipeline, String> {
    let report = check_preflight(facts);
    if !report.ok {
        return Err(report.message());
    }

    let lock = Lock::acquire(&request.lock_path)?;
    let _ = std::fs::remove_file(&request.cancel_file);
    if let Some(parent) = request
        .cancel_file
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
    {
        let _ = std::fs::create_dir_all(parent);
    }

    let log_file = match &request.log_path {
        Some(path) => {
            if let Some(parent) = path.parent().filter(|p| !p.as_os_str().is_empty()) {
                std::fs::create_dir_all(parent).map_err(|e| {
                    format!("pipeline: cannot create {}: {e}", parent.display())
                })?;
            }
            Some(
                std::fs::OpenOptions::new()
                    .create(true)
                    .append(true)
                    .open(path)
                    .map_err(|e| {
                        format!("pipeline: cannot open log {}: {e}", path.display())
                    })?,
            )
        }
        None => None,
    };

    let mut command = Command::new(&request.program);
    command.args(&request.args);
    command
        .arg("--config")
        .arg(&request.config_path)
        .arg("--target")
        .arg(&request.target_dir)
        .arg("--json-events")
        .arg("--abort-file")
        .arg(&request.cancel_file);
    if request.resume {
        command.arg("--resume");
    }
    command
        .stdin(Stdio::null())
        .stdout(Stdio::piped());
    if let Some(file) = &log_file {
        if let Ok(clone) = file.try_clone() {
            command.stderr(Stdio::from(clone));
        } else {
            command.stderr(Stdio::null());
        }
    } else {
        command.stderr(Stdio::null());
    }
    #[cfg(unix)]
    {
        use std::os::unix::process::CommandExt;
        command.process_group(0);
    }

    let mut child = command
        .spawn()
        .map_err(|e| format!("pipeline: cannot start {}: {e}", request.program.display()))?;
    let Some(stdout) = child.stdout.take() else {
        let _ = child.kill();
        let _ = child.wait();
        return Err("pipeline: bridge stdout was not piped".to_owned());
    };

    let (tx, rx) = std::sync::mpsc::channel::<Result<Event, String>>();
    let handle = std::thread::spawn(move || {
        let reader = BufReader::new(stdout);
        for line in reader.lines() {
            match line {
                Ok(text) => {
                    let trimmed = text.trim();
                    if trimmed.is_empty() {
                        continue;
                    }
                    let parsed = parse_event(trimmed);
                    if tx.send(parsed).is_err() {
                        break;
                    }
                }
                Err(err) => {
                    let _ = tx.send(Err(format!("event: read failed: {err}")));
                    break;
                }
            }
        }
    });

    let target = request.target_dir.to_string_lossy().into_owned();
    let mut state = RunState::ready(target, request.resume);
    state.phase = RunPhase::Running;
    Ok(RunningPipeline {
        child,
        reader: EventReader {
            rx,
            handle: Some(handle),
            eof: false,
        },
        lock: Some(lock),
        state,
        cancel_file: request.cancel_file.clone(),
        log_file,
        state_path: request.state_path.clone(),
        cancel_requested: false,
        done_event: false,
        finished: false,
    })
}

impl RunningPipeline {
    pub fn state(&self) -> &RunState {
        &self.state
    }

    pub fn lock_held(&self) -> bool {
        self.lock.is_some()
    }

    fn record_event(&mut self, event: &Event) {
        if matches!(event, Event::Done { .. }) {
            self.done_event = true;
        }
        self.state.apply(event);
        if let Some(file) = &mut self.log_file {
            let _ = writeln!(file, "{}", event_log_line(event));
            let _ = file.flush();
        }
    }

    pub fn next_event(&mut self) -> Result<Option<Event>, String> {
        if self.reader.eof {
            return Ok(None);
        }
        match self.reader.rx.recv() {
            Ok(Ok(event)) => {
                self.record_event(&event);
                Ok(Some(event))
            }
            Ok(Err(err)) => Err(err),
            Err(RecvError) => {
                self.reader.eof = true;
                Ok(None)
            }
        }
    }

    pub fn try_next_event(&mut self) -> Result<Option<Event>, String> {
        if self.reader.eof {
            return Ok(None);
        }
        match self.reader.rx.try_recv() {
            Ok(Ok(event)) => {
                self.record_event(&event);
                Ok(Some(event))
            }
            Ok(Err(err)) => Err(err),
            Err(TryRecvError::Empty) => Ok(None),
            Err(TryRecvError::Disconnected) => {
                self.reader.eof = true;
                Ok(None)
            }
        }
    }

    pub fn drain_events(&mut self) -> Result<Vec<Event>, String> {
        let mut events = Vec::new();
        while let Some(event) = self.next_event()? {
            events.push(event);
        }
        Ok(events)
    }

    /// Schreibt das Storno-Sentinel und beendet nur die Prozessgruppe des Kindes.
    pub fn cancel(&mut self) -> Result<(), String> {
        if self.finished {
            return Ok(());
        }
        self.cancel_requested = true;
        if let Some(parent) = self
            .cancel_file
            .parent()
            .filter(|p| !p.as_os_str().is_empty())
        {
            let _ = std::fs::create_dir_all(parent);
        }
        let _ = std::fs::write(&self.cancel_file, b"cancel\n");
        if !matches!(
            self.state.phase,
            RunPhase::Success | RunPhase::Failed | RunPhase::Aborted
        ) {
            self.state.phase = RunPhase::Aborted;
        }
        let pid = self.child.id();
        if terminate_process_tree(pid).is_err() {
            let _ = self.child.kill();
        }
        Ok(())
    }

    fn complete(&mut self, status: ExitStatus) -> Result<(), String> {
        let code = status.code().unwrap_or(-1);
        if self.state.exit.is_none() {
            self.state.exit = Some(code);
        }
        if self.cancel_requested {
            self.state.phase = RunPhase::Aborted;
        } else if !self.done_event {
            if status.success() {
                if self.state.phase != RunPhase::Failed {
                    self.state.phase = RunPhase::Success;
                }
            } else {
                self.state.phase = RunPhase::Failed;
                if self.state.error.is_none() {
                    self.state.error =
                        Some(format!("Full-Lauf fehlgeschlagen (Exit-Code {code})."));
                }
            }
        } else if !status.success() && self.state.phase == RunPhase::Success {
            self.state.phase = RunPhase::Failed;
            if self.state.error.is_none() {
                self.state.error = Some(format!(
                    "Full-Lauf fehlgeschlagen (Exit-Code {code})."
                ));
            }
        }
        if self.state.phase == RunPhase::Success {
            self.state.percent = 1.0;
        }
        self.finished = true;
        self.lock.take();
        if let Some(handle) = self.reader.handle.take() {
            let _ = handle.join();
        }
        self.persist_result()
    }

    fn persist_result(&self) -> Result<(), String> {
        let phase = self.state.phase;
        if !phase.is_terminal() {
            return Ok(());
        }
        let status = match phase {
            RunPhase::Success => "ok",
            RunPhase::Aborted => "aborted",
            _ => "failed",
        };
        let step = self.state.active_step().map(|step| step.name.clone());
        let steps_done = self
            .state
            .steps
            .iter()
            .filter(|step| step.status == "ok" || step.status == "skipped")
            .count();
        let result = UpscalerResult {
            status: status.to_owned(),
            target: self.state.target.clone(),
            step,
            steps_done,
            steps_total: self.state.steps.len(),
            exit_code: self.state.exit.unwrap_or(-1),
        };
        write_upscaler_result(&self.state_path, &result)
    }

    pub fn finish(&mut self) -> Result<RunState, String> {
        if self.finished {
            return Ok(self.state.clone());
        }
        loop {
            match self.next_event() {
                Ok(Some(_)) => {}
                Ok(None) => break,
                Err(err) => {
                    self.state.error = Some(err);
                    self.state.phase = RunPhase::Failed;
                }
            }
        }
        let status = self
            .child
            .wait()
            .map_err(|e| format!("pipeline: wait failed: {e}"))?;
        self.complete(status)?;
        Ok(self.state.clone())
    }

    /// Nicht blockierender Fortschritt; gibt fertigen Zustand zurueck, wenn der Lauf endet.
    pub fn poll(&mut self) -> Result<Option<RunState>, String> {
        if self.finished {
            return Ok(Some(self.state.clone()));
        }
        loop {
            match self.try_next_event() {
                Ok(Some(_)) => {}
                Ok(None) => break,
                Err(err) => {
                    self.state.error = Some(err);
                    self.state.phase = RunPhase::Failed;
                }
            }
        }
        match self
            .child
            .try_wait()
            .map_err(|e| format!("pipeline: wait failed: {e}"))?
        {
            Some(status) => {
                loop {
                    match self.next_event() {
                        Ok(Some(_)) => {}
                        Ok(None) => break,
                        Err(err) => {
                            self.state.error = Some(err);
                            self.state.phase = RunPhase::Failed;
                        }
                    }
                }
                self.complete(status)?;
                Ok(Some(self.state.clone()))
            }
            None => Ok(None),
        }
    }
}

impl Drop for RunningPipeline {
    fn drop(&mut self) {
        if !self.finished {
            self.cancel_requested = true;
            let pid = self.child.id();
            let _ = terminate_process_tree(pid);
            let _ = self.child.kill();
            let _ = self.child.wait();
            self.lock.take();
        }
    }
}
