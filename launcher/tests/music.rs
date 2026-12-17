use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::atomic::{AtomicU64, Ordering};

use comi_hd_launcher::services::components::{Component, ComponentSpec};
use comi_hd_launcher::services::download;
use comi_hd_launcher::services::music::{self, MusicCoverage, MusicRequest};
use comi_hd_launcher::services::state::{self, StateDoc};

static COUNTER: AtomicU64 = AtomicU64::new(0);

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-music-{tag}-{}-{}",
        std::process::id(),
        COUNTER.fetch_add(1, Ordering::Relaxed)
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).unwrap();
    dir
}

fn fixture_map() -> String {
    r#"{
      "100-A~1IMX": {"offset_sec": 0.0, "ost": "ost_01_One.wav"},
      "101-B~1IMX": {"offset_sec": 1.5, "ost": "ost_02_Two.wav"},
      "102-C~1IMX": {"offset_sec": -2.0, "ost": "ost_03_Three.wav"}
    }"#
    .to_owned()
}

fn repo_convert_script() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("..")
        .join("tools")
        .join("music_map")
        .join("convert_ost.py")
}

fn sha_for(dir: &Path, payload: &[u8]) -> String {
    let path = dir.join(format!(
        "sha-{}-{}.tmp",
        std::process::id(),
        COUNTER.fetch_add(1, Ordering::Relaxed)
    ));
    fs::write(&path, payload).unwrap();
    let sha = download::sha256_file(&path).unwrap();
    let _ = fs::remove_file(&path);
    sha
}

fn ffmpeg_spec(dir: &Path, payload: &[u8]) -> ComponentSpec {
    ComponentSpec {
        component: Component::Ffmpeg,
        version: "1.0.0".to_owned(),
        file_name: "ffmpeg".to_owned(),
        url: "https://example.invalid/ffmpeg".to_owned(),
        size: payload.len() as u64,
        sha256: sha_for(dir, payload),
        entry_id: String::new(),
        target_dir: String::new(),
    }
}

fn fake_ffmpeg_script() -> String {
    "#!/bin/sh\nout=\"\"\nfor arg in \"$@\"; do out=\"$arg\"; done\nprintf 'FAKE-WAV' > \"$out\"\n"
        .to_owned()
}

fn prepare_fixture(root: &Path) -> (PathBuf, PathBuf, PathBuf, PathBuf, PathBuf) {
    let music_dir = root.join("music");
    fs::create_dir_all(&music_dir).unwrap();
    let map_path = music_dir.join("hq_music_map.json");
    fs::write(&map_path, fixture_map()).unwrap();
    let script_path = music_dir.join("convert_ost.py");
    fs::copy(repo_convert_script(), &script_path).unwrap();

    let ost_dir = root.join("ost");
    fs::create_dir_all(&ost_dir).unwrap();
    fs::write(ost_dir.join("01_One.flac"), b"fixture-ost-one").unwrap();
    fs::write(ost_dir.join("02 Two.flac"), b"fixture-ost-two").unwrap();

    let game_dir = root.join("game");
    fs::create_dir_all(game_dir.join("hd").join("audio")).unwrap();
    let state_path = root.join("comi-hd-state.json");
    (map_path, script_path, ost_dir, game_dir, state_path)
}

fn write_fixture_state(path: &Path, game_dir: &Path) -> StateDoc {
    let mut doc = StateDoc::fresh();
    doc.launcher_version = "0.1.0".to_owned();
    doc.engine_version = "v0.0.75".to_owned();
    doc.hd_version = "1.0.11".to_owned();
    doc.hd_path = Some(game_dir.join("hd").to_string_lossy().into_owned());
    state::write_state_atomic(path, &doc).unwrap();
    doc
}

#[test]
fn fixture_map_with_two_ost_files_reports_two_of_three_cues() {
    let root = temp_dir("coverage");
    let (map_path, _script, ost_dir, _game, _state) = prepare_fixture(&root);
    let cues = music::read_map(&map_path).unwrap();
    assert_eq!(cues.len(), 3);
    let coverage = music::analyze_coverage(&cues, &ost_dir);
    assert_eq!(
        coverage,
        MusicCoverage {
            total: 3,
            covered: 2,
            missing: 1,
        }
    );
    assert!(music::ost_source_for(&ost_dir, "ost_01_One.wav").is_some());
    assert!(music::ost_source_for(&ost_dir, "ost_02_Two.wav").is_some());
    assert!(music::ost_source_for(&ost_dir, "ost_03_Three.wav").is_none());
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn import_runs_convert_script_updates_music_state_and_keeps_existing_wav() {
    let root = temp_dir("run");
    let (map_path, script_path, ost_dir, game_dir, state_path) = prepare_fixture(&root);
    let doc = write_fixture_state(&state_path, &game_dir);
    let audio_dir = game_dir.join("hd").join("audio");
    let existing_wav = audio_dir.join("02 Two.wav");
    fs::write(&existing_wav, b"USER-KEEP-WAV").unwrap();

    let cache_dir = root.join("cache");
    let fake = fake_ffmpeg_script();
    let spec = ffmpeg_spec(&root, fake.as_bytes());
    let request = MusicRequest {
        map_path,
        script_path,
        ost_dir: ost_dir.clone(),
        game_dir: game_dir.clone(),
        state_path: state_path.clone(),
        cache_dir: cache_dir.clone(),
        ffmpeg_specs: vec![spec],
        python: music::default_python(),
    };

    let mut calls = 0usize;
    let mut fetch = |spec: &ComponentSpec, target: &Path| -> Result<(), String> {
        calls += 1;
        assert_eq!(spec.component, Component::Ffmpeg);
        fs::write(target, fake.as_bytes()).map_err(|e| format!("write fake ffmpeg: {e}"))?;
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            let mut perms = fs::metadata(target).unwrap().permissions();
            perms.set_mode(0o755);
            fs::set_permissions(target, perms).unwrap();
        }
        Ok(())
    };
    let report = music::import_ost(&request, &mut fetch).expect("music import");
    drop(fetch);

    assert_eq!(calls, 1, "ffmpeg must be fetched exactly once");
    assert!(cache_dir.join("ffmpeg").join("1.0.0").join("ffmpeg").is_file());
    assert_eq!(report.coverage.covered, 2);
    assert_eq!(report.coverage.missing, 1);
    assert_eq!(report.coverage.total, 3);
    assert_eq!(report.state.covered, 2);
    assert_eq!(report.state.missing, 1);
    assert_eq!(report.state.total, 3);
    assert_eq!(report.state.status, "konvertiert");
    assert_eq!(
        report.state.ost_dir.as_deref(),
        Some(ost_dir.to_string_lossy().as_ref())
    );

    assert_eq!(fs::read(&existing_wav).unwrap(), b"USER-KEEP-WAV");
    assert_eq!(fs::read(audio_dir.join("01 One.wav")).unwrap(), b"FAKE-WAV");
    assert!(!audio_dir.join("03 Three.wav").exists());

    let text = fs::read_to_string(&state_path).unwrap();
    assert!(text.contains("\"music\""));
    let parsed = state::parse_state(&text).unwrap();
    assert_eq!(parsed.schema, 1);
    assert_eq!(parsed, doc, "existing state fields and schema stay intact");
    let music_state = state::parse_music_state(&text).unwrap().unwrap();
    assert_eq!(music_state.status, "konvertiert");
    assert_eq!(music_state.covered, 2);
    assert_eq!(music_state.missing, 1);
    assert_eq!(music_state.total, 3);
    assert_eq!(state::read_music_state(&state_path).unwrap(), Some(music_state));
    assert!(!root.join("comi-hd-state.json.tmp").exists());
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn missing_ffmpeg_reports_clear_error_without_panicking() {
    let root = temp_dir("missing-ffmpeg");
    let (map_path, script_path, ost_dir, game_dir, state_path) = prepare_fixture(&root);
    let doc = write_fixture_state(&state_path, &game_dir);
    let cache_dir = root.join("cache");
    let mut request = MusicRequest {
        map_path,
        script_path,
        ost_dir,
        game_dir: game_dir.clone(),
        state_path: state_path.clone(),
        cache_dir: cache_dir.clone(),
        ffmpeg_specs: Vec::new(),
        python: music::default_python(),
    };

    let mut unused_fetch = |_spec: &ComponentSpec, _target: &Path| -> Result<(), String> {
        Err("fetch must not run without a spec".to_owned())
    };
    let err = music::import_ost(&request, &mut unused_fetch).unwrap_err();
    assert!(err.contains("ffmpeg"), "{err}");
    assert!(!game_dir.join("hd").join("audio").join("01 One.wav").exists());
    let text = fs::read_to_string(&state_path).unwrap();
    assert_eq!(state::parse_state(&text).unwrap(), doc);
    assert_eq!(state::parse_music_state(&text).unwrap(), None);

    let fake = fake_ffmpeg_script();
    request.ffmpeg_specs = vec![ffmpeg_spec(&root, fake.as_bytes())];
    let mut offline_fetch = |_spec: &ComponentSpec, _target: &Path| -> Result<(), String> {
        Err("offline fixture".to_owned())
    };
    let err = music::import_ost(&request, &mut offline_fetch).unwrap_err();
    assert!(err.contains("ffmpeg"), "{err}");
    assert!(err.contains("music-ffmpeg"), "{err}");
    let text = fs::read_to_string(&state_path).unwrap();
    assert_eq!(state::parse_music_state(&text).unwrap(), None);
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn repo_music_map_has_125_cues_and_stays_unchanged() {
    let map_path = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("..")
        .join("tools")
        .join("music_map")
        .join("hq_music_map.json");
    let before = download::sha256_file(&map_path).unwrap();
    let cues = music::read_map(&map_path).unwrap();
    assert_eq!(cues.len(), 125);
    let after = download::sha256_file(&map_path).unwrap();
    assert_eq!(
        before, "efee430c8e9684f826927bf802f7594b39e9489aa365a82a746555baa9c5f4d2"
    );
    assert_eq!(before, after);
}

#[test]
fn extras_dump_tree_shows_music_import_controls() {
    let binary = env!("CARGO_BIN_EXE_comi-hd-launcher");
    let output = Command::new(binary)
        .args([
            "--dump-tree",
            "--page",
            "extras",
            "--state",
            "success",
            "--size",
            "1280x800",
        ])
        .output()
        .expect("run extras dump-tree");
    assert!(
        output.status.success(),
        "extras dump-tree failed: {}",
        String::from_utf8_lossy(&output.stderr)
    );
    let tree = String::from_utf8_lossy(&output.stdout);
    for key in [
        "music-card",
        "music-title",
        "music-path-field",
        "music-coverage",
        "music-status",
        "music-import-button",
    ] {
        assert!(tree.contains(key), "extras tree missing {key}: {tree}");
    }
    assert!(tree.contains("68 von 125 Cues"), "music coverage missing: {tree}");
}
