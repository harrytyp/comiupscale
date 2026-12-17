use std::fs;
use std::path::{Path, PathBuf};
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

struct Fixture {
    root: PathBuf,
    engine_dir: PathBuf,
    state_path: PathBuf,
}

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-report-buttons-{tag}-{}-{}",
        std::process::id(),
        COUNTER.fetch_add(1, Ordering::Relaxed)
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).expect("temp dir");
    dir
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
        state
    }

    fn write_log(&self, name: &str, content: &str) {
        fs::write(self.engine_dir.join(name), content).expect("write log");
    }

    fn zip_files(&self) -> Vec<PathBuf> {
        fs::read_dir(&self.engine_dir)
            .expect("read engine dir")
            .filter_map(|entry| entry.ok().map(|entry| entry.path()))
            .filter(|path| path.extension().and_then(|ext| ext.to_str()) == Some("zip"))
            .collect()
    }
}

fn read_zip_text(path: &Path, dest: &Path) -> String {
    let bytes = fs::read(path).expect("read report zip");
    services::archive::extract_zip(&bytes, dest, services::archive::Limits::default())
        .expect("extract report zip");
    let mut out = String::new();
    let mut stack = vec![dest.to_path_buf()];
    while let Some(current) = stack.pop() {
        for entry in fs::read_dir(&current).expect("read extracted dir") {
            let entry = entry.expect("dir entry");
            let path = entry.path();
            if path.is_dir() {
                stack.push(path);
            } else {
                out.push_str(&String::from_utf8_lossy(&fs::read(&path).expect("read extracted")));
                out.push('\n');
            }
        }
    }
    out
}

// Expected numbers: 1 handler call -> exactly 1 ZIP named comi-hd-report-<Datum>.zip,
// 0 occurrences of the supplied username or home path inside the extracted ZIP.
#[test]
fn report_save_action_writes_one_redacted_zip() {
    let fx = fixture("save");
    fx.write_log("launcher.log", "alice startet /home/alice/Kiste/COMI\n");
    fx.write_log("pipeline.log", "ALICE schreibt /home/alice/out\n");
    fx.write_log("hd_state.log", "Home /home/alice/hd_state.log\n");
    fx.write_log("engine.log", "Engine von alice aus /home/alice/engine.log\n");
    let mut state = fx.state();

    app::report_save_action(&mut state);
    assert_eq!(state.report.error, None, "{:?}", state.report.error);
    let report = state.report.report.as_ref().expect("report in state");
    assert_eq!(report.zip_name, format!("comi-hd-report-{}.zip", report.date_stamp));
    assert_eq!(report.date_stamp.len(), 8);
    assert!(report.date_stamp.chars().all(|c| c.is_ascii_digit()));
    assert_eq!(report.present_sources, 4);
    assert!(report.missing.is_empty(), "{:?}", report.missing);

    let zips = fx.zip_files();
    assert_eq!(zips.len(), 1, "exactly one ZIP must be written: {zips:?}");
    let path = state.report.report_path.clone().expect("report path in state");
    assert_eq!(zips[0], path);
    assert_eq!(path.file_name().and_then(|n| n.to_str()), Some(report.zip_name.as_str()));

    let extract_dir = fx.root.join("unzipped");
    let extracted = read_zip_text(&path, &extract_dir);
    let lower = extracted.to_ascii_lowercase();
    assert!(!lower.contains("alice"), "username leaked: {extracted}");
    assert!(!lower.contains("/home/alice"), "home path leaked: {extracted}");
    assert!(extracted.contains("<HOME>"), "{extracted}");
    assert!(extracted.contains("<USER>"), "{extracted}");

    let _ = fs::remove_dir_all(&fx.root);
}

// Expected numbers: 0 log files available -> report still exists with 0 present
// sources, 4 missing sources, 1 ZIP and no error status.
#[test]
fn report_save_action_survives_missing_log_sources() {
    let fx = fixture("missing");
    let mut state = fx.state();

    app::report_save_action(&mut state);
    assert_eq!(state.report.error, None, "{:?}", state.report.error);
    let report = state.report.report.as_ref().expect("report in state");
    assert_eq!(report.present_sources, 0);
    assert_eq!(report.missing.len(), 4, "{:?}", report.missing);
    let zips = fx.zip_files();
    assert_eq!(zips.len(), 1, "exactly one ZIP must be written: {zips:?}");
    assert_eq!(state.report.report_path.as_deref(), Some(zips[0].as_path()));
    assert!(zips[0].is_file());

    let _ = fs::remove_dir_all(&fx.root);
}

// Expected numbers: 1 issue URL in state, containing the GitHub new-issue path
// and the percent-encoded title.
#[test]
fn issue_open_action_exposes_prefilled_url() {
    let fx = fixture("issue");
    fx.write_log("engine.log", "Engine-Log\n");
    let mut state = fx.state();

    app::issue_open_action(&mut state);
    let url = state.report.issue_url.clone().expect("issue url in state");
    assert!(
        url.contains("github.com/harrytyp/comiupscale/issues/new"),
        "{url}"
    );
    let encoded_title = services::report::percent_encode(app::ISSUE_TITLE);
    assert!(url.contains(&format!("title={encoded_title}")), "{url}");
    assert!(url.contains("&body="), "{url}");
    assert!(
        state
            .report
            .message
            .as_deref()
            .unwrap_or("")
            .contains(&url),
        "status line must carry the URL: {:?}",
        state.report.message
    );

    let _ = fs::remove_dir_all(&fx.root);
}
