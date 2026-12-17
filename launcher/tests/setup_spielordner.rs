use std::fs;
use std::path::PathBuf;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::Mutex;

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

static COUNTER: AtomicUsize = AtomicUsize::new(0);
static OPENER_CALLS: AtomicUsize = AtomicUsize::new(0);
static LAST_URL: Mutex<Option<String>> = Mutex::new(None);

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-setup-game-{tag}-{}-{}",
        std::process::id(),
        COUNTER.fetch_add(1, Ordering::Relaxed)
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).expect("temp dir");
    dir
}

fn write_required(dir: &std::path::Path) {
    for name in services::game::REQUIRED_FILES {
        fs::write(dir.join(name), b"fixture").expect("write required file");
    }
}

fn elements(state: app::State, size: (f32, f32)) -> Vec<rune::ElementInfo> {
    let text = rune::text::TextSystem::for_window(theme::FONT_BYTES, theme::FONT_FAMILIES);
    let mut rt: rune::Runtime<app::State> = rune::Runtime::with_text(
        state,
        app::view,
        size,
        rune::Env::new(true, 1.0),
        text,
    );
    rt.frame(0.0);
    rt.elements().to_vec()
}

fn has_key(elements: &[rune::ElementInfo], key: &str) -> bool {
    elements.iter().any(|el| el.key.as_deref() == Some(key))
}

fn rejecting_opener(url: &str) -> Result<(), String> {
    OPENER_CALLS.fetch_add(1, Ordering::SeqCst);
    *LAST_URL.lock().expect("url mutex") = Some(url.to_owned());
    Err(format!(
        "platform: URL scheme not allowed (only http/https): {url}"
    ))
}

// Expected numbers: seven required files present -> 1 successful report with 7 found names.
#[test]
fn valid_temp_folder_with_seven_files_succeeds() {
    let root = temp_dir("valid");
    write_required(&root);
    let mut state = app::State::demo(app::Page::Setup, app::Stage::Empty);
    state.setup.folder = rune::TextEdit::new(root.to_string_lossy().as_ref());

    app::setup_check_action(&mut state);
    assert_eq!(state.stage, app::Stage::Success, "{:?}", state.setup.error);
    assert!(state.setup.error.is_none(), "{:?}", state.setup.error);
    let report = state.setup.report.clone().expect("game report in state");
    assert_eq!(report.found.len(), 7);
    assert_eq!(report.path, root);
    for name in services::game::REQUIRED_FILES {
        assert!(report.found.contains(name), "missing found entry {name}");
    }

    let els = elements(state, (1280.0, 800.0));
    assert!(has_key(&els, "setup-status"));
    assert!(els.iter().any(|el| {
        el.key.as_deref() == Some("setup-status")
            && el.text.as_deref().unwrap_or("").contains("gültig")
    }));

    let _ = fs::remove_dir_all(&root);
}

// Expected numbers: empty folder -> 1 error naming all 7 missing required files, 0 report.
#[test]
fn empty_folder_names_all_seven_missing_files() {
    let root = temp_dir("empty");
    let mut state = app::State::demo(app::Page::Setup, app::Stage::Empty);
    state.setup.folder = rune::TextEdit::new(root.to_string_lossy().as_ref());

    app::setup_check_action(&mut state);
    assert_eq!(state.stage, app::Stage::Error);
    assert!(state.setup.report.is_none());
    let err = state.setup.error.clone().expect("setup error in state");
    for name in services::game::REQUIRED_FILES {
        assert!(err.contains(name), "error missing required file {name}: {err}");
    }

    let els = elements(state, (1280.0, 800.0));
    assert!(els.iter().any(|el| {
        el.key.as_deref() == Some("setup-error")
            && el.text.as_deref().unwrap_or("").contains("COMI.LA0")
    }));

    let _ = fs::remove_dir_all(&root);
}

// Expected numbers: non-http(s) schemes -> 0 spawn calls; rejecting opener -> actions
// record exactly 1 call each, 0 processes started, and surface the error in SetupUi.
#[test]
fn actions_never_spawn_when_scheme_check_rejects() {
    for bad in [
        "file:///tmp/comi",
        "ftp://example.com/comi",
        "javascript:alert(1)",
        "data:text/html,comi",
        "",
    ] {
        let mut spawned = 0usize;
        let result = platform::open_url_with(bad, |_| {
            spawned += 1;
            Ok(())
        });
        assert!(result.is_err(), "scheme should be rejected: {bad}");
        assert_eq!(spawned, 0, "spawn called for rejected URL {bad}");
    }

    let mut allowed = Vec::new();
    let result = platform::open_url_with("https://example.com/comi", |url| {
        allowed.push(url.to_owned());
        Ok(())
    });
    assert!(result.is_ok());
    assert_eq!(allowed, vec!["https://example.com/comi".to_owned()]);

    OPENER_CALLS.store(0, Ordering::SeqCst);
    *LAST_URL.lock().expect("url mutex") = None;

    let mut state = app::State::demo(app::Page::Setup, app::Stage::Empty);
    state.setup.url_opener = rejecting_opener;
    app::setup_open_steam_action(&mut state);
    assert_eq!(state.stage, app::Stage::Error);
    assert_eq!(OPENER_CALLS.load(Ordering::SeqCst), 1);
    assert_eq!(
        LAST_URL.lock().unwrap().as_deref(),
        Some(screens::STEAM_SHOP_URL)
    );
    assert!(
        state
            .setup
            .error
            .as_deref()
            .unwrap_or("")
            .contains("scheme not allowed"),
        "{:?}",
        state.setup.error
    );

    app::setup_open_gog_action(&mut state);
    assert_eq!(state.stage, app::Stage::Error);
    assert_eq!(OPENER_CALLS.load(Ordering::SeqCst), 2);
    assert_eq!(
        LAST_URL.lock().unwrap().as_deref(),
        Some(screens::GOG_SHOP_URL)
    );
    assert!(
        state
            .setup
            .error
            .as_deref()
            .unwrap_or("")
            .contains("scheme not allowed"),
        "{:?}",
        state.setup.error
    );
}

// Expected numbers: 4 required keys in active tree at desktop and compact sizes; 0 setup
// keys in the empty default state (card hidden like BYOD).
#[test]
fn active_setup_tree_has_keys_and_empty_setup_tree_hides_card() {
    let required = [
        "setup-game-field",
        "setup-check-button",
        "setup-steam-link",
        "setup-gog-link",
    ];

    let state = app::State::demo(app::Page::Setup, app::Stage::Empty);
    let hidden = elements(state, (1280.0, 800.0));
    for key in required
        .iter()
        .copied()
        .chain(["setup-card", "setup-error", "setup-status", "setup-help", "byod-card"])
    {
        assert!(!has_key(&hidden, key), "empty setup tree must hide {key}");
    }

    for (label, size) in [("compact", (390.0, 844.0)), ("desktop", (1280.0, 800.0))] {
        let mut state = app::State::demo(app::Page::Setup, app::Stage::Empty);
        state.setup.folder = rune::TextEdit::new("/games/COMI");
        let els = elements(state, size);
        for key in required {
            assert!(
                has_key(&els, key),
                "setup tree missing {key} at {label} {size:?}"
            );
        }
        assert!(has_key(&els, "setup-error") || has_key(&els, "setup-status"));
    }
}
