use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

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

use services::build::{self, BuildExit, BuildRequest, Preflight, ToolchainReport};
use services::download::sha256_file;
use services::state as state_service;

const BUILD_SCRIPT: &str = r#"#!/usr/bin/env bash
set -euo pipefail
mkdir -p build/out
cp build/fake-scummvm build/out/scummvm
chmod +x build/out/scummvm
echo "Step 1/1: fixture build"
echo "build done"
"#;

const FAKE_ELF: &[u8] = &[
    0x7f, 0x45, 0x4c, 0x46, 0x02, 0x01, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x02, 0x00, 0x3e, 0x00, 0x01, 0x00, 0x00, 0x00, 0x78, 0x00, 0x40, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x40, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xd8, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x40, 0x00, 0x38, 0x00, 0x01, 0x00, 0x40, 0x00,
    0x04, 0x00, 0x03, 0x00, 0x01, 0x00, 0x00, 0x00, 0x07, 0x00, 0x00, 0x00, 0x78, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x78, 0x00, 0x40, 0x00, 0x00, 0x00, 0x00, 0x00, 0x78, 0x00,
    0x40, 0x00, 0x00, 0x00, 0x00, 0x00, 0x42, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x42,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x48, 0xc7, 0xc0, 0x01, 0x00, 0x00, 0x00, 0x48, 0xc7, 0xc7, 0x01, 0x00, 0x00, 0x00, 0x48,
    0x8d, 0x35, 0x15, 0x00, 0x00, 0x00, 0x48, 0xc7, 0xc2, 0x18, 0x00, 0x00, 0x00, 0x0f, 0x05,
    0x48, 0xc7, 0xc0, 0x3c, 0x00, 0x00, 0x00, 0x48, 0x31, 0xff, 0x0f, 0x05, 0x53, 0x63, 0x75,
    0x6d, 0x6d, 0x56, 0x4d, 0x20, 0x32, 0x2e, 0x39, 0x2e, 0x30, 0x20, 0x28, 0x66, 0x69, 0x78,
    0x74, 0x75, 0x72, 0x65, 0x29, 0x0a, 0x00, 0x2e, 0x73, 0x68, 0x73, 0x74, 0x72, 0x74, 0x61,
    0x62, 0x00, 0x2e, 0x74, 0x65, 0x78, 0x74, 0x00, 0x2e, 0x72, 0x6f, 0x64, 0x61, 0x74, 0x61,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x0b, 0x00, 0x00, 0x00, 0x01,
    0x00, 0x00, 0x00, 0x07, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x78, 0x00, 0x40, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x78, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x2a, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x01, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x11,
    0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x02, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0xa2, 0x00, 0x40, 0x00, 0x00, 0x00, 0x00, 0x00, 0xa2, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x18, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x03, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xba, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x19, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
];

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-build-adopt-{tag}-{}",
        std::process::id()
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).unwrap();
    dir
}

#[cfg(unix)]
fn write_executable(path: &Path, bytes: &[u8]) {
    use std::os::unix::fs::PermissionsExt;
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).unwrap();
    }
    fs::write(path, bytes).unwrap();
    let mut perms = fs::metadata(path).unwrap().permissions();
    perms.set_mode(0o755);
    fs::set_permissions(path, perms).unwrap();
}

fn git(root: &Path, args: &[&str]) -> String {
    let output = Command::new("git")
        .arg("-C")
        .arg(root)
        .args(args)
        .stdin(Stdio::null())
        .output()
        .expect("git");
    assert!(
        output.status.success(),
        "git {:?} failed: {}",
        args,
        String::from_utf8_lossy(&output.stderr)
    );
    String::from_utf8_lossy(&output.stdout).trim().to_owned()
}

fn init_fixture_git(root: &Path) -> String {
    git(root, &["init", "-q"]);
    git(root, &["add", "."]);
    git(
        root,
        &[
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-q",
            "-m",
            "fixture",
        ],
    );
    git(root, &["rev-parse", "HEAD"])
}

fn fixture_dir(tag: &str, script: &str, with_fake_elf: bool) -> PathBuf {
    let root = temp_dir(tag);
    fs::create_dir_all(root.join("build")).unwrap();
    fs::create_dir_all(root.join("scummvm").join("fork")).unwrap();
    fs::write(root.join("build").join("build-all.sh"), script).unwrap();
    if with_fake_elf {
        #[cfg(unix)]
        write_executable(&root.join("build").join("fake-scummvm"), FAKE_ELF);
    }
    root
}

fn fixture_repo(tag: &str, script: &str, with_fake_elf: bool) -> (PathBuf, String) {
    let root = fixture_dir(tag, script, with_fake_elf);
    let sha = init_fixture_git(&root);
    (root, sha)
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

#[cfg(all(target_os = "linux", target_arch = "x86_64"))]
#[test]
fn successful_build_adopts_artifact_into_install_and_state() {
    let (root, commit) = fixture_repo("ok", BUILD_SCRIPT, true);
    let source = build::check_source(&root).expect("source");
    let work = temp_dir("ok-work");
    let install = work.join("install");
    fs::create_dir_all(&install).unwrap();
    let old_state = br#"{"schema":1,"launcher_version":"0.1.0","engine_version":"v0.0.1","engine_file_hashes":{"old.dll":"abc"},"hd_version":"1.0.11","components":["engine"],"patches":["1.0.11"],"official_build":true,"language":"de"}"#;
    let old_binary = b"official-engine\n";
    fs::write(install.join("comi-hd-state.json"), old_state).unwrap();
    fs::write(install.join("scummvm"), old_binary).unwrap();

    let req = BuildRequest {
        source: source.clone(),
        log_path: work.join("build.log"),
        lock_path: work.join("build.lock"),
    };
    let mut session = build::start_build(&req).expect("start");
    let exit = session.wait().expect("wait");
    assert!(exit.success, "build failed: {exit:?}");

    let mut state = app::State::demo(app::Page::Build, app::Stage::Running);
    state.build.install_dir = install.clone();
    state.build.log_path = req.log_path.clone();
    state.build.preflight = Some(Preflight {
        source: source.clone(),
        toolchain: ToolchainReport::default(),
    });

    let stage = app::apply_build_exit(&mut state.build, exit);
    assert_eq!(stage, app::Stage::Success);
    assert!(state.build.error.is_none(), "{:?}", state.build.error);
    let result = state.build.adopted.clone().expect("adopted result in BuildUi");
    assert!(!result.official_build);
    assert_eq!(result.engine_version, "2.9.0");
    assert_eq!(result.commit_sha, commit);
    let status = state.build.status.as_deref().expect("status");
    assert!(status.contains("2.9.0"), "{status}");

    let artifact_path = root.join("build").join("out").join("scummvm");
    let expected_sha = sha256_file(&artifact_path).unwrap();
    let engine = install.join("scummvm");
    assert_eq!(fs::read(&engine).unwrap(), fs::read(&artifact_path).unwrap());
    assert!(install.join("scummvm.official.bak").exists());
    assert_eq!(
        fs::read(install.join("scummvm.official.bak")).unwrap(),
        old_binary
    );

    let doc = state_service::read_state(&install.join("comi-hd-state.json"))
        .unwrap()
        .expect("state");
    assert!(!doc.official_build);
    assert_eq!(doc.engine_version, "2.9.0");
    assert_eq!(
        doc.engine_file_hashes.get("scummvm").map(String::as_str),
        Some(expected_sha.as_str())
    );
    assert_eq!(
        doc.engine_file_hashes.get("old.dll").map(String::as_str),
        Some("abc")
    );
    assert_eq!(doc.hd_version, "1.0.11");
    assert_eq!(doc.components, vec!["engine".to_owned()]);
    assert_eq!(doc.patches, vec!["1.0.11".to_owned()]);
    assert_eq!(doc.language.as_deref(), Some("de"));

    state.stage = stage;
    let els = elements(state, (1280.0, 800.0));
    assert!(has_key(&els, "build-status"));
    assert!(has_key(&els, "build-adopted"));
    assert!(els.iter().any(|el| {
        el.key.as_deref() == Some("build-adopted")
            && el.text.as_deref().unwrap_or("").contains("2.9.0")
            && el.text.as_deref().unwrap_or("").contains(&commit)
            && el
                .text
                .as_deref()
                .unwrap_or("")
                .contains("official_build=false")
    }));

    let _ = fs::remove_dir_all(&work);
    let _ = fs::remove_dir_all(&root);
}

#[cfg(all(target_os = "linux", target_arch = "x86_64"))]
#[test]
fn missing_or_invalid_artifact_leaves_install_untouched_and_reports_error() {
    let (root, _commit) = fixture_repo("bad", BUILD_SCRIPT, true);
    let source = build::check_source(&root).expect("source");
    let work = temp_dir("bad-work");
    let install = work.join("install");
    fs::create_dir_all(&install).unwrap();
    let old_state = br#"{"schema":1,"launcher_version":"0.1.0","engine_version":"v0.0.1","hd_version":"1.0.11","official_build":true}"#;
    let old_binary = b"official-engine\n";
    fs::write(install.join("comi-hd-state.json"), old_state).unwrap();
    fs::write(install.join("scummvm"), old_binary).unwrap();

    let mut state = app::State::demo(app::Page::Build, app::Stage::Running);
    state.build.install_dir = install.clone();
    state.build.log_path = work.join("missing.log");
    state.build.preflight = Some(Preflight {
        source: source.clone(),
        toolchain: ToolchainReport::default(),
    });
    let exit = BuildExit {
        code: Some(0),
        success: true,
        cancelled: false,
        log_path: state.build.log_path.clone(),
        log: String::new(),
    };
    let stage = app::apply_build_exit(&mut state.build, exit);
    assert_eq!(stage, app::Stage::Error);
    assert!(state.build.adopted.is_none());
    let err = state.build.error.clone().expect("error text");
    assert!(err.contains("missing") || err.contains("build artifact"), "{err}");
    assert_eq!(
        fs::read(install.join("scummvm")).unwrap().as_slice(),
        old_binary
    );
    assert_eq!(
        fs::read(install.join("comi-hd-state.json")).unwrap().as_slice(),
        old_state
    );

    let out_dir = root.join("build").join("out");
    fs::create_dir_all(&out_dir).unwrap();
    #[cfg(unix)]
    write_executable(&out_dir.join("scummvm"), b"#!/bin/sh\necho nope\n");
    let mut state = app::State::demo(app::Page::Build, app::Stage::Running);
    state.build.install_dir = install.clone();
    state.build.log_path = work.join("invalid.log");
    state.build.preflight = Some(Preflight {
        source,
        toolchain: ToolchainReport::default(),
    });
    let exit = BuildExit {
        code: Some(0),
        success: true,
        cancelled: false,
        log_path: state.build.log_path.clone(),
        log: String::new(),
    };
    let stage = app::apply_build_exit(&mut state.build, exit);
    assert_eq!(stage, app::Stage::Error);
    assert!(state.build.adopted.is_none());
    let err = state.build.error.clone().expect("error text");
    assert!(err.contains("build artifact"), "{err}");
    assert_eq!(
        fs::read(install.join("scummvm")).unwrap().as_slice(),
        old_binary
    );
    assert_eq!(
        fs::read(install.join("comi-hd-state.json")).unwrap().as_slice(),
        old_state
    );
    assert!(!install.join("scummvm.official.bak").exists());

    let _ = fs::remove_dir_all(&work);
    let _ = fs::remove_dir_all(&root);
}

#[cfg(all(target_os = "linux", target_arch = "x86_64"))]
#[test]
fn adopt_error_without_commit_sha_leaves_install_untouched() {
    let root = fixture_dir("nogit", BUILD_SCRIPT, true);
    let out_dir = root.join("build").join("out");
    #[cfg(unix)]
    write_executable(&out_dir.join("scummvm"), FAKE_ELF);
    let source = build::check_source(&root).expect("source");
    assert!(
        source.commit_sha.is_empty(),
        "fixture must not be a git checkout"
    );
    let work = temp_dir("nogit-work");
    let install = work.join("install");
    fs::create_dir_all(&install).unwrap();
    let old_state = br#"{"schema":1,"launcher_version":"0.1.0","engine_version":"v0.0.1","hd_version":"1.0.11","official_build":true}"#;
    let old_binary = b"official-engine\n";
    fs::write(install.join("comi-hd-state.json"), old_state).unwrap();
    fs::write(install.join("scummvm"), old_binary).unwrap();

    let mut state = app::State::demo(app::Page::Build, app::Stage::Running);
    state.build.install_dir = install.clone();
    state.build.log_path = work.join("nogit.log");
    state.build.preflight = Some(Preflight {
        source,
        toolchain: ToolchainReport::default(),
    });
    let exit = BuildExit {
        code: Some(0),
        success: true,
        cancelled: false,
        log_path: state.build.log_path.clone(),
        log: String::new(),
    };
    let stage = app::apply_build_exit(&mut state.build, exit);
    assert_eq!(stage, app::Stage::Error);
    assert!(state.build.adopted.is_none());
    let err = state.build.error.clone().expect("error text");
    assert!(err.contains("commit SHA") || err.contains("build adopt"), "{err}");
    assert_eq!(
        fs::read(install.join("scummvm")).unwrap().as_slice(),
        old_binary
    );
    assert_eq!(
        fs::read(install.join("comi-hd-state.json")).unwrap().as_slice(),
        old_state
    );
    assert!(!install.join("scummvm.official.bak").exists());

    let _ = fs::remove_dir_all(&work);
    let _ = fs::remove_dir_all(&root);
}
