use comi_hd_launcher::services::logpreview::{preview_logs, LogState, LogView};
use comi_hd_launcher::services::report::{LogSource, Redaction};
use std::fs;
use std::path::PathBuf;
use std::sync::atomic::{AtomicU64, Ordering};

static COUNTER: AtomicU64 = AtomicU64::new(0);

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-log-preview-{tag}-{}-{}",
        std::process::id(),
        COUNTER.fetch_add(1, Ordering::Relaxed)
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).expect("temp dir");
    dir
}

fn source(dir: &PathBuf, name: &'static str, file: &str) -> LogSource {
    LogSource::file(name, "logs/test.log", dir.join(file), true)
}

#[test]
fn present_log_is_redacted_and_visible() {
    let dir = temp_dir("redact");
    let path = dir.join("launcher.log");
    fs::write(
        &path,
        "Start fuer Nutzer alice unter /home/alice/spiele/comi\nSpiel gestartet\n",
    )
    .expect("write log");
    let sources = vec![source(&dir, "Launcher-Log", "launcher.log")];
    let redaction = Redaction::new("alice", "/home/alice");

    let views = preview_logs(&sources, &redaction, 64 * 1024);

    assert_eq!(views.len(), 1);
    let view = &views[0];
    assert_eq!(view.name, "Launcher-Log");
    assert_eq!(view.entry, "logs/test.log");
    assert_eq!(view.state, LogState::Present);
    assert!(!view.truncated);
    assert!(view.content.contains("Spiel gestartet"));
    assert!(!view.content.contains("alice"));
    assert!(!view.content.contains("/home/alice"));
    assert!(view.content.contains("<HOME>"));
    assert_eq!(view.original_len, fs::read(&path).unwrap().len());
}

#[test]
fn oversized_log_is_truncated_with_marker() {
    let dir = temp_dir("truncate");
    let path = dir.join("pipeline.log");
    let mut raw = String::new();
    for i in 0..80 {
        raw.push_str(&format!("Zeile {i:03}: Pipeline-Schritt abgeschlossen\n"));
    }
    assert!(raw.len() > 256);
    fs::write(&path, &raw).expect("write log");
    let sources = vec![source(&dir, "Pipeline-Log", "pipeline.log")];
    let redaction = Redaction::new("alice", "/home/alice");

    let views = preview_logs(&sources, &redaction, 256);

    assert_eq!(views.len(), 1);
    let view = &views[0];
    assert_eq!(view.state, LogState::Present);
    assert!(view.truncated);
    assert!(view.content.starts_with("[... gekuerzt"));
    assert!(view.content.len() <= 256);
    assert_eq!(view.original_len, raw.len());
}

#[test]
fn binary_or_invalid_log_is_skipped() {
    let dir = temp_dir("skip");
    let nul_path = dir.join("nul.log");
    let invalid_path = dir.join("invalid.log");
    fs::write(&nul_path, b"vorher\0nachher").expect("write nul log");
    fs::write(&invalid_path, [0xff, 0xfe, 0xfd]).expect("write invalid log");
    let sources = vec![
        source(&dir, "NUL-Log", "nul.log"),
        source(&dir, "UTF8-Log", "invalid.log"),
    ];
    let redaction = Redaction::new("alice", "/home/alice");

    let views = preview_logs(&sources, &redaction, 1024);

    assert_eq!(views.len(), 2);
    for view in &views {
        assert_eq!(view.state, LogState::Skipped);
        assert!(view.content.is_empty());
        assert!(!view.truncated);
    }
}

#[test]
fn missing_log_and_empty_sources_are_handled() {
    let dir = temp_dir("missing");
    let sources = vec![source(&dir, "Engine-Log", "fehlt.log")];
    let redaction = Redaction::new("alice", "/home/alice");

    let views = preview_logs(&sources, &redaction, 1024);

    assert_eq!(
        views,
        vec![LogView {
            name: "Engine-Log".to_owned(),
            entry: "logs/test.log".to_owned(),
            content: String::new(),
            truncated: false,
            original_len: 0,
            state: LogState::Missing,
        }]
    );
    assert!(preview_logs(&[], &redaction, 1024).is_empty());
}
