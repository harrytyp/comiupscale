use comi_hd_launcher::services::logpreview::{
    preview_logs, search_logs, LogHit, LogState, LogView,
};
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

#[test]
fn search_reports_hits_with_line_number() {
    let dir = temp_dir("search-line");
    let path = dir.join("launcher.log");
    fs::write(&path, "Erste Zeile\r\nSpiel gestartet\r\nDritte Zeile\n").expect("write log");
    let sources = vec![source(&dir, "Launcher-Log", "launcher.log")];
    let redaction = Redaction::new("alice", "/home/alice");

    let views = preview_logs(&sources, &redaction, 1024);
    let hits = search_logs(&views, "Spiel", 10);

    assert_eq!(
        hits,
        vec![LogHit {
            view: 0,
            line: 2,
            text: "Spiel gestartet".to_owned(),
        }]
    );
}

#[test]
fn search_is_case_insensitive_and_skips_non_present_views() {
    let views = vec![
        LogView {
            name: "Fehlt".to_owned(),
            entry: "logs/missing.log".to_owned(),
            content: "Fehler im fehlenden Log".to_owned(),
            truncated: false,
            original_len: 0,
            state: LogState::Missing,
        },
        LogView {
            name: "Launcher".to_owned(),
            entry: "logs/launcher.log".to_owned(),
            content: "FEHLER: Pfad\nalles ok\nFehler wieder\n".to_owned(),
            truncated: false,
            original_len: 37,
            state: LogState::Present,
        },
    ];

    let hits = search_logs(&views, "  fehler  ", 10);

    assert_eq!(
        hits,
        vec![
            LogHit {
                view: 1,
                line: 1,
                text: "FEHLER: Pfad".to_owned(),
            },
            LogHit {
                view: 1,
                line: 3,
                text: "Fehler wieder".to_owned(),
            },
        ]
    );
}

#[test]
fn search_handles_empty_query_and_max_hits_limit() {
    let views = vec![LogView {
        name: "Launcher".to_owned(),
        entry: "logs/launcher.log".to_owned(),
        content: "Treffer eins\nkein Treffer\nTreffer zwei\nTreffer drei\n".to_owned(),
        truncated: false,
        original_len: 60,
        state: LogState::Present,
    }];

    assert!(search_logs(&views, "", 10).is_empty());
    assert!(search_logs(&views, "   ", 10).is_empty());
    assert!(search_logs(&views, "treffer", 0).is_empty());

    let limited = search_logs(&views, "treffer", 2);
    assert_eq!(limited.len(), 2);
    assert_eq!(limited[0].line, 1);
    assert_eq!(limited[1].line, 2);
}
