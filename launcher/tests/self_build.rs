use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::thread;
use std::time::{Duration, Instant};

use comi_hd_launcher::platform;
use comi_hd_launcher::services::build::{self, BinaryFormat, BuildRequest};
use comi_hd_launcher::services::download::sha256_file;
use comi_hd_launcher::services::lock::Lock;

const BUILD_SCRIPT: &str = r#"#!/usr/bin/env bash
set -euo pipefail
mkdir -p build/out
cp scummvm/fork/fake-scummvm build/out/scummvm
chmod +x build/out/scummvm
echo "Step 1/1: fixture build"
echo "build done"
"#;

const CANCEL_SCRIPT: &str = r#"#!/usr/bin/env bash
set -euo pipefail
mkdir -p build/out
echo "started"
sleep 30 &
echo $! > build/out/child.pid
wait
"#;

const FAIL_SCRIPT: &str = r#"#!/usr/bin/env bash
set -euo pipefail
echo "compile exploded" >&2
exit 7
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
        "comi-hd-self-build-{tag}-{}",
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

fn fixture_repo(tag: &str, script: &str, with_fake_elf: bool) -> (PathBuf, String) {
    let root = temp_dir(tag);
    fs::create_dir_all(root.join("build")).unwrap();
    fs::create_dir_all(root.join("scummvm").join("fork")).unwrap();
    fs::write(root.join("build").join("build-all.sh"), script).unwrap();
    if with_fake_elf {
        #[cfg(unix)]
        write_executable(&root.join("scummvm").join("fork").join("fake-scummvm"), FAKE_ELF);
    }
    let sha = init_fixture_git(&root);
    (root, sha)
}

#[test]
fn source_check_requires_build_script_and_fork_dir_before_start() {
    let root = temp_dir("source");
    let err = build::check_source(&root).expect_err("missing script");
    assert!(err.contains("build/build-all.sh"), "{err}");
    fs::create_dir_all(root.join("build")).unwrap();
    fs::write(root.join("build").join("build-all.sh"), "#!/bin/sh\n").unwrap();
    let err = build::check_source(&root).expect_err("missing fork");
    assert!(err.contains("scummvm/fork"), "{err}");
    fs::create_dir_all(root.join("scummvm").join("fork")).unwrap();
    let source = build::check_source(&root).expect("source recognized");
    assert_eq!(source.root, root);
    assert_eq!(source.build_script, root.join("build").join("build-all.sh"));
    assert_eq!(source.fork_dir, root.join("scummvm").join("fork"));
    assert!(
        source
            .warnings
            .iter()
            .any(|warning| warning.contains("commit")),
        "{:?}",
        source.warnings
    );
    let _ = fs::remove_dir_all(&root);
}

#[cfg(unix)]
#[test]
fn toolchain_check_names_missing_tools_individually() {
    let (root, commit) = fixture_repo("tool-root", BUILD_SCRIPT, true);
    let bin = temp_dir("tool-bin");
    for tool in ["gcc", "make", "pkg-config", "git", "bash"] {
        write_executable(&bin.join(tool), b"#!/bin/sh\nexit 0\n");
    }
    let preflight = build::preflight_with_path(&root, bin.as_os_str()).expect("preflight");
    assert_eq!(preflight.toolchain.missing, vec!["cmake".to_owned()]);
    assert!(!preflight.toolchain.ok());
    assert!(!preflight.ready());
    assert!(preflight.toolchain.available.contains(&"gcc".to_owned()));
    assert_eq!(preflight.source.commit_sha, commit);

    let empty = temp_dir("tool-empty");
    let empty_report = build::check_toolchain_with_path(empty.as_os_str());
    assert_eq!(
        empty_report.missing,
        vec![
            "gcc/clang".to_owned(),
            "make".to_owned(),
            "cmake".to_owned(),
            "pkg-config".to_owned(),
            "git".to_owned(),
            "bash".to_owned(),
        ]
    );
    assert!(!empty_report.ok());

    let clang_bin = temp_dir("tool-clang");
    for tool in ["clang", "make", "cmake", "pkg-config", "git", "bash"] {
        write_executable(&clang_bin.join(tool), b"#!/bin/sh\nexit 0\n");
    }
    let clang_report = build::check_toolchain_with_path(clang_bin.as_os_str());
    assert!(clang_report.ok(), "{clang_report:?}");
    assert!(clang_report.available.contains(&"clang".to_owned()));

    let _ = fs::remove_dir_all(&root);
    let _ = fs::remove_dir_all(&bin);
    let _ = fs::remove_dir_all(&empty);
    let _ = fs::remove_dir_all(&clang_bin);
}

#[test]
fn artifact_check_recognizes_elf_pe_macho_and_rejects_missing_or_bad_magic() {
    assert_eq!(
        build::detect_format(b"\x7fELF\x02\x01"),
        Some(BinaryFormat::Elf)
    );
    assert_eq!(
        build::detect_format(&[0x4d, 0x5a, 0x90, 0x00]),
        Some(BinaryFormat::Pe)
    );
    assert_eq!(
        build::detect_format(&[0xcf, 0xfa, 0xed, 0xfe]),
        Some(BinaryFormat::MachO)
    );
    assert_eq!(
        build::detect_format(&[0xfe, 0xed, 0xfa, 0xcf]),
        Some(BinaryFormat::MachO)
    );
    assert_eq!(build::detect_format(b"#!/bin/sh"), None);
    assert_eq!(
        build::parse_version("ScummVM 2.9.0 (fixture)").as_deref(),
        Some("2.9.0")
    );
    assert_eq!(build::parse_version("no version here"), None);

    let root = temp_dir("artifact-bad");
    let missing = root.join("missing");
    let err = build::check_artifact(&missing, Duration::from_secs(1)).unwrap_err();
    assert!(err.contains("missing"), "{err}");
    let script = root.join("not-a-binary");
    fs::write(&script, "#!/bin/sh\necho nope\n").unwrap();
    let err = build::check_artifact(&script, Duration::from_secs(1)).unwrap_err();
    assert!(err.contains("ELF, PE or Mach-O"), "{err}");
    let _ = fs::remove_dir_all(&root);
}

#[cfg(all(target_os = "linux", target_arch = "x86_64"))]
#[test]
fn fixture_repo_builds_with_log_verifies_artifact_and_adopts_non_official() {
    let (root, commit) = fixture_repo("run", BUILD_SCRIPT, true);
    let source = build::check_source(&root).expect("source");
    assert_eq!(source.commit_sha, commit);
    assert!(!source.ref_name.is_empty());
    assert!(!source.dirty);

    let work = temp_dir("run-work");
    let install = work.join("install");
    fs::create_dir_all(&install).unwrap();
    let old_engine: &[u8] = b"official-engine-bytes\n";
    let old_state: &[u8] = b"{\"schema\":1,\"official_build\":true}\n";
    fs::write(install.join("scummvm"), old_engine).unwrap();
    fs::write(install.join("comi-hd-state.json"), old_state).unwrap();

    let req = BuildRequest {
        source: source.clone(),
        log_path: work.join("build.log"),
        lock_path: work.join("build.lock"),
    };
    let mut session = build::start_build(&req).expect("start");
    assert!(session.pid() > 0);
    let exit = session.wait().expect("wait");
    assert!(exit.success, "build failed: {exit:?}");
    assert_eq!(exit.code, Some(0));
    assert!(!exit.cancelled);
    assert!(exit.log.contains("build done"), "{}", exit.log);
    assert!(!req.lock_path.exists());

    let log = build::read_log(&req.log_path).unwrap();
    assert!(log.contains("build done"));
    let tail = build::read_log_tail(&req.log_path, 8).unwrap();
    assert!(tail.len() <= 8);
    let progress = build::read_progress(&req.log_path).unwrap();
    assert_eq!(progress.percent, Some(100));
    assert_eq!(progress.last_line.as_deref(), Some("build done"));

    let artifact = build::check_build_artifact(&source).expect("artifact");
    assert_eq!(artifact.path, root.join("build").join("out").join("scummvm"));
    assert_eq!(artifact.format, BinaryFormat::Elf);
    assert_eq!(artifact.version, "2.9.0");
    assert_eq!(artifact.version_output, "ScummVM 2.9.0 (fixture)");
    let expected_sha = sha256_file(&artifact.path).unwrap();
    assert_eq!(artifact.sha256, expected_sha);
    assert_eq!(artifact.sha256.len(), 64);

    let before_engine = fs::read(install.join("scummvm")).unwrap();
    let before_state = fs::read(install.join("comi-hd-state.json")).unwrap();
    let result = build::adopt(&source, &artifact).expect("adopt");
    assert!(!result.official_build);
    assert_eq!(result.engine_version, "2.9.0");
    assert_eq!(result.commit_sha, commit);
    assert_eq!(result.ref_name, source.ref_name);
    assert_eq!(result.format, BinaryFormat::Elf);
    assert_eq!(result.artifact_sha256, artifact.sha256);
    assert!(result.build_time.parse::<u64>().is_ok());
    assert_eq!(fs::read(install.join("scummvm")).unwrap(), before_engine);
    assert_eq!(
        fs::read(install.join("comi-hd-state.json")).unwrap(),
        before_state
    );
    assert_eq!(before_engine.as_slice(), old_engine);
    assert_eq!(before_state.as_slice(), old_state);

    let _ = fs::remove_dir_all(&work);
    let _ = fs::remove_dir_all(&root);
}

#[cfg(unix)]
#[test]
fn cancel_ends_own_process_tree_releases_lock_and_keeps_install_untouched() {
    let (root, _) = fixture_repo("cancel", CANCEL_SCRIPT, false);
    let source = build::check_source(&root).expect("source");
    let work = temp_dir("cancel-work");
    let install = work.join("install");
    fs::create_dir_all(&install).unwrap();
    let old_engine: &[u8] = b"installed-engine-v1\n";
    let old_state: &[u8] = b"{\"schema\":1}\n";
    fs::write(install.join("scummvm"), old_engine).unwrap();
    fs::write(install.join("comi-hd-state.json"), old_state).unwrap();

    let req = BuildRequest {
        source,
        log_path: work.join("build.log"),
        lock_path: work.join("build.lock"),
    };
    let mut session = build::start_build(&req).expect("start");
    let second = build::start_build(&req).err().expect("second build blocked");
    assert!(second.contains("another build"), "{second}");

    let deadline = Instant::now() + Duration::from_secs(5);
    let child_pid = loop {
        if let Ok(text) = fs::read_to_string(root.join("build").join("out").join("child.pid")) {
            if let Ok(pid) = text.trim().parse::<u32>() {
                break pid;
            }
        }
        assert!(Instant::now() < deadline, "child pid not written");
        thread::sleep(Duration::from_millis(20));
    };

    let log_deadline = Instant::now() + Duration::from_secs(5);
    loop {
        let log = build::read_log(&req.log_path).unwrap_or_default();
        if log.contains("started") {
            break;
        }
        assert!(Instant::now() < log_deadline, "log did not show start");
        thread::sleep(Duration::from_millis(20));
    }

    let exit = session.cancel().expect("cancel");
    assert!(!exit.success);
    assert!(exit.cancelled);
    assert!(exit.log.contains("started"), "{}", exit.log);
    assert!(!req.lock_path.exists());
    let lock = Lock::acquire(&req.lock_path).expect("lock free after cancel");
    drop(lock);

    let dead_deadline = Instant::now() + Duration::from_secs(5);
    while platform::process_alive(child_pid) && Instant::now() < dead_deadline {
        thread::sleep(Duration::from_millis(20));
    }
    assert!(!platform::process_alive(child_pid), "child sleep still alive");
    assert_eq!(
        fs::read(install.join("scummvm")).unwrap().as_slice(),
        old_engine
    );
    assert_eq!(
        fs::read(install.join("comi-hd-state.json")).unwrap().as_slice(),
        old_state
    );

    let _ = fs::remove_dir_all(&work);
    let _ = fs::remove_dir_all(&root);
}

#[cfg(unix)]
#[test]
fn failed_build_reports_exit_and_leaves_installation_untouched() {
    let (root, _) = fixture_repo("fail", FAIL_SCRIPT, false);
    let source = build::check_source(&root).expect("source");
    let work = temp_dir("fail-work");
    let install = work.join("install");
    fs::create_dir_all(&install).unwrap();
    let old_engine: &[u8] = b"official-engine-v2\n";
    let old_state: &[u8] = b"state-old\n";
    fs::write(install.join("scummvm"), old_engine).unwrap();
    fs::write(install.join("comi-hd-state.json"), old_state).unwrap();

    let req = BuildRequest {
        source: source.clone(),
        log_path: work.join("build.log"),
        lock_path: work.join("build.lock"),
    };
    let mut session = build::start_build(&req).expect("start");
    let exit = session.wait().expect("wait");
    assert!(!exit.success);
    assert!(!exit.cancelled);
    assert_eq!(exit.code, Some(7));
    assert!(exit.log.contains("compile exploded"), "{}", exit.log);
    assert!(!req.lock_path.exists());
    let err = build::check_build_artifact(&source).expect_err("no artifact after failed build");
    assert!(err.contains("missing"), "{err}");
    assert_eq!(
        fs::read(install.join("scummvm")).unwrap().as_slice(),
        old_engine
    );
    assert_eq!(
        fs::read(install.join("comi-hd-state.json")).unwrap().as_slice(),
        old_state
    );

    let _ = fs::remove_dir_all(&work);
    let _ = fs::remove_dir_all(&root);
}
