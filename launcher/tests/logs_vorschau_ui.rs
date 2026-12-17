use std::fs;
use std::path::PathBuf;
use std::sync::atomic::{AtomicU64, Ordering};

mod services {
    pub use comi_hd_launcher::services::*;
}

mod platform {
    pub use comi_hd_launcher::platform::*;
}

#[path = "../src/theme.rs"]
mod theme;

#[path = "../src/screens.rs"]
mod screens;

#[path = "../src/app.rs"]
mod app;

static COUNTER: AtomicU64 = AtomicU64::new(0);

const LOG_FILES: [(&str, &str); 4] = [
    ("Launcher-Log", "launcher.log"),
    ("Pipeline-Log", "pipeline.log"),
    ("hd_state.log", "hd_state.log"),
    ("Engine-Log", "engine.log"),
];

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-logs-vorschau-ui-{tag}-{}-{}",
        std::process::id(),
        COUNTER.fetch_add(1, Ordering::Relaxed)
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).expect("temp dir");
    dir
}

struct Fixture {
    root: PathBuf,
    engine_dir: PathBuf,
    state_path: PathBuf,
}

fn fixture(tag: &str) -> Fixture {
    let root = temp_dir(tag);
    let engine_dir = root.join("engine");
    fs::create_dir_all(&engine_dir).expect("engine dir");
    let state_path = engine_dir.join("comi-hd-state.json");
    fs::write(
        &state_path,
        r#"{"schema": 1, "launcher_version": "0.1.0", "engine_version": "v0.0.75", "hd_version": "1.0.11"}"#,
    )
    .expect("write state");
    Fixture {
        root,
        engine_dir,
        state_path,
    }
}

impl Fixture {
    fn state(&self) -> app::State {
        let mut state = app::State::demo(app::Page::Logs, app::Stage::Empty);
        state.engine.engine_dir = self.engine_dir.clone();
        state.engine.state_path = self.state_path.clone();
        state.engine.game_dir = Some(self.root.join("game"));
        state.report.redaction = services::report::Redaction::new("alice", "/home/alice");
        app::refresh_log_preview(&mut state);
        state
    }

    fn write_log(&self, name: &str, content: &str) {
        fs::write(self.engine_dir.join(name), content).expect("write log");
    }

    fn write_log_bytes(&self, name: &str, content: &[u8]) {
        fs::write(self.engine_dir.join(name), content).expect("write log bytes");
    }
}

fn logs_elements(state: app::State) -> Vec<rune::ElementInfo> {
    let text = rune::text::TextSystem::for_window(theme::FONT_BYTES, theme::FONT_FAMILIES);
    let mut rt: rune::Runtime<app::State> = rune::Runtime::with_text(
        state,
        app::view,
        (1280.0, 800.0),
        rune::Env::new(true, 1.0),
        text,
    );
    rt.frame(0.0);
    rt.elements().to_vec()
}

fn texts_for(elements: &[rune::ElementInfo], key: &str) -> Vec<String> {
    elements
        .iter()
        .filter(|el| el.key.as_deref() == Some(key))
        .map(|el| el.text.clone().unwrap_or_default())
        .collect()
}

fn text_joined(elements: &[rune::ElementInfo], key: &str) -> String {
    let values = texts_for(elements, key);
    assert!(!values.is_empty(), "missing text key {key}");
    values.join("\n")
}

// Expected numbers: 4 Present entries, 4 state elements "vorhanden", no static
// log-line elements, preview content still rendered after log files were deleted.
#[test]
fn all_four_sources_present_are_redacted_and_visible() {
    let fx = fixture("present");
    fx.write_log(
        "launcher.log",
        "Start von alice unter /home/alice/spiele/comi\nSpiel gestartet\n",
    );
    fx.write_log("pipeline.log", "Pipeline-Schritt fertig\n");
    fx.write_log("hd_state.log", "hd.json gelesen\n");
    fx.write_log("engine.log", "Engine bereit\n");
    let state = fx.state();

    assert_eq!(
        state.report.logs.len(),
        4,
        "{:?}",
        state.report.logs
    );
    for (index, (name, _)) in LOG_FILES.iter().enumerate() {
        let view = &state.report.logs[index];
        assert_eq!(view.name, *name);
        assert_eq!(view.state, services::logpreview::LogState::Present);
        assert!(!view.truncated);
        assert!(!view.content.contains("alice"), "{}", view.content);
        assert!(!view.content.contains("/home/alice"), "{}", view.content);
    }
    assert!(state.report.logs[0].content.contains("<HOME>"));
    assert!(state.report.logs[0].content.contains("<USER>"));
    assert!(state.report.logs[0].content.contains("Spiel gestartet"));
    assert!(state.report.logs[1].content.contains("Pipeline-Schritt fertig"));
    assert!(state.report.logs[2].content.contains("hd.json gelesen"));
    assert!(state.report.logs[3].content.contains("Engine bereit"));

    for (_, file) in LOG_FILES {
        let _ = fs::remove_file(fx.engine_dir.join(file));
    }

    let elements = logs_elements(state);
    for (index, (name, _)) in LOG_FILES.iter().enumerate() {
        let entry_key = format!("log-entry-{index}");
        assert!(
            elements.iter().any(|el| el.key.as_deref() == Some(entry_key.as_str())),
            "{entry_key} missing"
        );
        let name_key = format!("log-entry-name-{index}");
        let name_text = text_joined(&elements, &name_key);
        assert_eq!(name_text, *name);
        let content_key = format!("log-entry-content-{index}");
        let content = text_joined(&elements, &content_key);
        assert!(!content.is_empty(), "{content_key} empty");
    }
    let content = text_joined(&elements, "log-entry-content-0");
    assert!(content.contains("<HOME>"), "{content}");
    assert!(content.contains("<USER>"), "{content}");
    assert!(!content.contains("alice"), "{content}");

    let states = texts_for(&elements, "log-entry-state");
    assert_eq!(states.len(), 4, "{states:?}");
    assert!(states.iter().all(|text| text == "vorhanden"), "{states:?}");
    assert!(
        !elements
            .iter()
            .any(|el| el.key.as_deref().unwrap_or("").starts_with("log-line-")),
        "static demo log lines must not be rendered"
    );
    assert!(texts_for(&elements, "log-entry-truncated").is_empty());

    let _ = fs::remove_dir_all(&fx.root);
}

// Expected numbers: states Present/Missing/Skipped/Present, 4 state elements
// with "fehlend" and "uebersprungen", no content elements for missing/skipped.
#[test]
fn missing_and_binary_sources_show_their_states() {
    let fx = fixture("states");
    fx.write_log("launcher.log", "Launcher bereit\n");
    fx.write_log("engine.log", "Engine bereit\n");
    fx.write_log_bytes("hd_state.log", b"vorher\0nachher");
    let state = fx.state();

    assert_eq!(state.report.logs.len(), 4);
    let states: Vec<_> = state.report.logs.iter().map(|view| view.state).collect();
    assert_eq!(
        states,
        vec![
            services::logpreview::LogState::Present,
            services::logpreview::LogState::Missing,
            services::logpreview::LogState::Skipped,
            services::logpreview::LogState::Present,
        ]
    );
    assert!(state.report.logs[1].content.is_empty());
    assert!(state.report.logs[2].content.is_empty());
    assert!(!state.report.logs[1].truncated);
    assert!(!state.report.logs[2].truncated);

    let elements = logs_elements(state);
    let state_texts = texts_for(&elements, "log-entry-state");
    assert_eq!(state_texts.len(), 4, "{state_texts:?}");
    assert!(state_texts.iter().any(|text| text == "vorhanden"), "{state_texts:?}");
    assert!(state_texts.iter().any(|text| text == "fehlend"), "{state_texts:?}");
    assert!(
        state_texts.iter().any(|text| text == "uebersprungen"),
        "{state_texts:?}"
    );
    for index in [1usize, 2] {
        let content_key = format!("log-entry-content-{index}");
        assert!(
            elements
                .iter()
                .all(|el| el.key.as_deref() != Some(content_key.as_str())),
            "{content_key} must not be rendered for empty state"
        );
    }
    assert!(elements
        .iter()
        .any(|el| el.key.as_deref() == Some("log-entry-content-0")));
    assert!(elements
        .iter()
        .any(|el| el.key.as_deref() == Some("log-entry-content-3")));

    let _ = fs::remove_dir_all(&fx.root);
}

// Expected numbers: 1 truncated entry, original_len > 64 KiB, capped content
// with marker, 1 "log-entry-truncated" element.
#[test]
fn oversized_source_is_capped_with_truncated_marker() {
    let fx = fixture("truncated");
    let mut raw = String::new();
    for i in 0..1200 {
        raw.push_str(&format!("Zeile {i:04}: Pipeline-Schritt abgeschlossen\n"));
    }
    assert!(
        raw.len() > services::report::MAX_LOG_BYTES,
        "fixture must exceed 64 KiB: {}",
        raw.len()
    );
    fx.write_log("launcher.log", &raw);
    let state = fx.state();

    assert_eq!(state.report.logs.len(), 4);
    let view = &state.report.logs[0];
    assert_eq!(view.state, services::logpreview::LogState::Present);
    assert!(view.truncated);
    assert_eq!(view.original_len, raw.len());
    assert!(
        view.content.len() <= services::report::MAX_LOG_BYTES,
        "content {} > cap {}",
        view.content.len(),
        services::report::MAX_LOG_BYTES
    );
    assert!(
        view.content.starts_with("[... gekuerzt"),
        "marker missing: {:?}",
        view.content.chars().take(40).collect::<String>()
    );

    let elements = logs_elements(state);
    let truncated = text_joined(&elements, "log-entry-truncated");
    assert!(truncated.contains("gekuerzt"), "{truncated}");
    assert!(
        truncated.contains(&raw.len().to_string()),
        "original length missing: {truncated}"
    );
    let content = text_joined(&elements, "log-entry-content-0");
    assert!(content.contains("[... gekuerzt"), "{content}");
    assert!(
        !elements
            .iter()
            .any(|el| el.key.as_deref().unwrap_or("").starts_with("log-line-")),
        "static demo log lines must not be rendered"
    );

    let _ = fs::remove_dir_all(&fx.root);
}
