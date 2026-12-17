use std::fs;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::thread;
use std::time::{Duration, Instant};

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

struct Fixture {
    root: PathBuf,
    engine_dir: PathBuf,
    game_dir: PathBuf,
    state_path: PathBuf,
    starts: PathBuf,
}

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-play-button-{tag}-{}-{}",
        std::process::id(),
        COUNTER.fetch_add(1, Ordering::Relaxed)
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).expect("temp dir");
    dir
}

fn engine_name() -> &'static str {
    if cfg!(windows) {
        "scummvm.exe"
    } else {
        "scummvm"
    }
}

fn fixture(tag: &str) -> Fixture {
    let root = temp_dir(tag);
    let engine_dir = root.join("engine");
    let game_dir = root.join("game");
    let starts = root.join("starts.log");
    fs::create_dir_all(&engine_dir).expect("engine dir");
    fs::create_dir_all(&game_dir).expect("game dir");
    let engine = engine_dir.join(engine_name());
    let marker = starts.to_string_lossy().replace('\'', "'\\''");
    let script = format!(
        "#!/bin/sh\necho start >> '{marker}'\necho started\nsleep 30\n"
    );
    fs::write(&engine, script).expect("write fake engine");
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let mut perms = fs::metadata(&engine).expect("engine metadata").permissions();
        perms.set_mode(0o755);
        fs::set_permissions(&engine, perms).expect("chmod fake engine");
    }
    fs::write(
        engine_dir.join("scummvm.ini"),
        format!("[comi]\npath={}\n", game_dir.display()),
    )
    .expect("write ini");
    let state_path = engine_dir.join("comi-hd-state.json");
    Fixture {
        root,
        engine_dir,
        game_dir,
        state_path,
        starts,
    }
}

impl Fixture {
    fn state(&self) -> app::State {
        let mut state = app::State::demo(app::Page::Home, app::Stage::Empty);
        state.engine.engine_dir = self.engine_dir.clone();
        state.engine.state_path = self.state_path.clone();
        state.engine.game_dir = Some(self.game_dir.clone());
        state
    }
}

fn wait_for_starts(path: &Path, expected: usize) {
    let deadline = Instant::now() + Duration::from_secs(5);
    loop {
        let count = fs::read_to_string(path)
            .map(|text| text.lines().filter(|line| !line.is_empty()).count())
            .unwrap_or(0);
        if count >= expected {
            return;
        }
        assert!(
            Instant::now() < deadline,
            "fake engine did not record {expected} start(s): {path:?}"
        );
        thread::sleep(Duration::from_millis(20));
    }
}

fn home_elements(state: app::State) -> Vec<rune::ElementInfo> {
    let text = rune::text::TextSystem::for_window(theme::FONT_BYTES, theme::FONT_FAMILIES);
    let mut rt: rune::Runtime<app::State> = rune::Runtime::with_text(
        state,
        app::view,
        (1280.0, 800.0),
        rune::Env::new(true, 1.0),
        text,
    );
    rt.frame(0.0);
    let elements = rt.elements().to_vec();
    elements
}

// Expected numbers: one click starts exactly 1 session/process; a second click
// starts 0 additional processes and yields 1 visible error line.
#[test]
fn play_action_starts_one_session_and_second_click_is_blocked() {
    let fx = fixture("once");
    let mut state = fx.state();
    app::play_action(&mut state);
    assert_eq!(state.stage, app::Stage::Running);
    assert!(state.engine.error.is_none(), "{:?}", state.engine.error);

    wait_for_starts(&fx.starts, 1);
    assert_eq!(
        fs::read_to_string(&fx.starts).unwrap().lines().count(),
        1,
        "exactly one engine process must be recorded"
    );

    app::play_action(&mut state);
    assert_eq!(state.stage, app::Stage::Error);
    let err = state.engine.error.clone().expect("visible error");
    assert!(
        err.contains("läuft bereits") || err.contains("bereits gestartet"),
        "unexpected duplicate-start error: {err}"
    );
    thread::sleep(Duration::from_millis(100));
    assert_eq!(
        fs::read_to_string(&fx.starts).unwrap().lines().count(),
        1,
        "second click must not spawn another process"
    );

    drop(state);
    let _ = fs::remove_dir_all(&fx.root);
}

// Expected numbers: missing game path produces 0 processes and 1 status line.
#[test]
fn missing_game_dir_reports_status_without_starting() {
    let fx = fixture("missing");
    for missing in [None, Some(fx.root.join("does-not-exist"))] {
        let mut state = fx.state();
        state.engine.game_dir = missing;
        app::play_action(&mut state);
        assert_eq!(state.stage, app::Stage::Error);
        let err = state.engine.error.clone().expect("status message");
        assert!(err.contains("Spielordner fehlt"), "unexpected error: {err}");
        assert!(!fx.starts.exists(), "no engine process may be started");

        let elements = home_elements(state);
        assert!(
            elements.iter().any(|el| {
                el.key.as_deref() == Some("home-status-message")
                    && el.text.as_deref().unwrap_or("").contains("Spielordner fehlt")
            }),
            "home status line must show the missing game folder"
        );
    }
    let _ = fs::remove_dir_all(&fx.root);
}

// Expected numbers: an already running engine status blocks with 0 spawns.
#[test]
fn running_status_file_blocks_second_engine() {
    let fx = fixture("external");
    let status_path = fx.engine_dir.join("engine.pid");
    fs::write(&status_path, format!("{}\n", std::process::id())).unwrap();
    let mut state = fx.state();
    app::play_action(&mut state);
    assert_eq!(state.stage, app::Stage::Error);
    let err = state.engine.error.clone().expect("status message");
    assert!(err.contains("läuft bereits"), "unexpected error: {err}");
    assert!(!fx.starts.exists(), "no engine process may be started");
    drop(state);
    let _ = fs::remove_dir_all(&fx.root);
}
