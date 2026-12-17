use std::fs;
use std::io::{BufRead, BufReader, Write};
use std::net::TcpListener;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::{Arc, Mutex};
use std::thread;
use std::time::{Duration, Instant};

use flate2::Compression;
use flate2::write::GzEncoder;

use comi_hd_launcher::platform;
use comi_hd_launcher::services::build::{self, BinaryFormat, BuildRequest};
use comi_hd_launcher::services::download::{DownloadOptions, sha256_file};
use comi_hd_launcher::services::lock::Lock;

const BUILD_SCRIPT: &str = r#"#!/usr/bin/env bash
set -euo pipefail
mkdir -p build/out
cp build/fake-scummvm build/out/scummvm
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
        write_executable(&root.join("build").join("fake-scummvm"), FAKE_ELF);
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

struct FixtureReply {
    status: u16,
    body: Vec<u8>,
}

fn fixture_opts() -> DownloadOptions {
    DownloadOptions {
        retries: 0,
        timeout: Duration::from_secs(5),
        user_agent: "self-build-test".to_owned(),
        retry_delay: Duration::from_millis(5),
    }
}

fn start_fixture_server(
    handler: impl Fn(&str) -> FixtureReply + Send + Sync + 'static,
) -> (String, Arc<Mutex<Vec<String>>>, thread::JoinHandle<()>) {
    let listener = TcpListener::bind("127.0.0.1:0").expect("bind fixture server");
    let base = format!("http://{}", listener.local_addr().unwrap());
    let requests = Arc::new(Mutex::new(Vec::new()));
    let recorded = requests.clone();
    let handle = thread::spawn(move || {
        for _ in 0..256 {
            let Ok((mut stream, _)) = listener.accept() else {
                break;
            };
            let mut reader = BufReader::new(stream.try_clone().expect("clone stream"));
            let mut first = String::new();
            let mut line = String::new();
            loop {
                line.clear();
                if reader.read_line(&mut line).unwrap_or(0) == 0 {
                    break;
                }
                if first.is_empty() {
                    first.push_str(&line);
                }
                if line == "\r\n" {
                    break;
                }
            }
            let path = first
                .split_whitespace()
                .nth(1)
                .unwrap_or("")
                .to_owned();
            recorded.lock().unwrap().push(path.clone());
            let reply = handler(&path);
            let reason = match reply.status {
                200 => "OK",
                404 => "Not Found",
                422 => "Unprocessable Entity",
                _ => "Error",
            };
            let head = format!(
                "HTTP/1.1 {} {reason}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
                reply.status,
                reply.body.len()
            );
            let _ = stream.write_all(head.as_bytes());
            let _ = stream.write_all(&reply.body);
            let _ = stream.flush();
        }
    });
    (base, requests, handle)
}

fn tar_header(name: &str, size: usize, typeflag: u8) -> [u8; 512] {
    let mut header = [0u8; 512];
    header[..name.len()].copy_from_slice(name.as_bytes());
    header[100..108].copy_from_slice(b"0000644\0");
    header[108..116].copy_from_slice(b"0000000\0");
    header[116..124].copy_from_slice(b"0000000\0");
    let size_text = format!("{:011o}\0", size);
    header[124..136].copy_from_slice(size_text.as_bytes());
    header[136..148].copy_from_slice(b"00000000000\0");
    header[156] = typeflag;
    header[257..263].copy_from_slice(b"ustar\0");
    header[263..265].copy_from_slice(b"00");
    let checksum: u32 = header.iter().map(|&b| b as u32).sum();
    header[148..156].copy_from_slice(format!("{:06o}\0 ", checksum).as_bytes());
    header
}

fn build_tar_gz(files: &[(String, Vec<u8>)]) -> Vec<u8> {
    let mut tar = Vec::new();
    for (name, data) in files {
        tar.extend_from_slice(&tar_header(name, data.len(), b'0'));
        tar.extend_from_slice(data);
        let pad = (512 - data.len() % 512) % 512;
        tar.extend(std::iter::repeat_n(0u8, pad));
    }
    tar.extend(std::iter::repeat_n(0u8, 1024));
    let mut encoder = GzEncoder::new(Vec::new(), Compression::default());
    encoder.write_all(&tar).unwrap();
    encoder.finish().unwrap()
}

fn fixture_tarball(commit: &str, with_script: bool, with_fork: bool) -> Vec<u8> {
    let prefix = format!("comiupscale-{commit}");
    let mut files = vec![(format!("{prefix}/README.md"), b"fixture\n".to_vec())];
    if with_script {
        files.push((
            format!("{prefix}/build/build-all.sh"),
            BUILD_SCRIPT.as_bytes().to_vec(),
        ));
        files.push((
            format!("{prefix}/build/fake-scummvm"),
            FAKE_ELF.to_vec(),
        ));
    }
    if with_fork {
        files.push((format!("{prefix}/scummvm/fork/.keep"), Vec::new()));
    }
    build_tar_gz(&files)
}

#[test]
fn remote_ref_resolution_handles_main_tag_and_commit() {
    let commit = "0123456789abcdef0123456789abcdef01234567";
    let commit_path = format!("/api/commits/{commit}");
    let (base, requests, handle) = start_fixture_server(move |path| {
        if path == "/api/commits/main"
            || path == "/api/commits/v1.2.3"
            || path == commit_path.as_str()
        {
            FixtureReply {
                status: 200,
                body: format!("{{\"sha\":\"{commit}\"}}").into_bytes(),
            }
        } else {
            FixtureReply {
                status: 404,
                body: b"{\"message\":\"Not Found\"}".to_vec(),
            }
        }
    });
    let api_base = format!("{base}/api");
    let archive_base = format!("{base}/archive");
    let opts = fixture_opts();
    for ref_name in ["main", "v1.2.3", commit] {
        let resolved = build::resolve_remote_ref_with(ref_name, &api_base, &archive_base, &opts)
            .unwrap_or_else(|err| panic!("resolve {ref_name}: {err}"));
        assert_eq!(resolved.ref_name, ref_name);
        assert_eq!(resolved.commit_sha, commit);
        assert_eq!(resolved.commit_sha.len(), 40);
        assert_eq!(
            resolved.archive_url,
            format!("{archive_base}/{commit}.tar.gz")
        );
    }
    let err = build::resolve_remote_ref_with("no-such-ref", &api_base, &archive_base, &opts)
        .expect_err("unknown ref");
    assert!(err.contains("unknown ref"), "{err}");
    assert!(err.contains("no-such-ref"), "{err}");

    let empty = build::resolve_remote_ref_with("  ", &api_base, &archive_base, &opts)
        .expect_err("empty ref");
    assert!(empty.contains("must not be empty"), "{empty}");
    let seen = requests.lock().unwrap().clone();
    let commit_request = format!("/api/commits/{commit}");
    assert!(
        seen.iter()
            .any(|request| request.as_str() == "/api/commits/main")
    );
    assert!(
        seen.iter()
            .any(|request| request.as_str() == "/api/commits/v1.2.3")
    );
    assert!(
        seen.iter()
            .any(|request| request.as_str() == commit_request.as_str())
    );
    assert!(
        seen.iter()
            .any(|request| request.as_str() == "/api/commits/no-such-ref")
    );
    drop(handle);
}

#[test]
fn remote_ref_resolution_reports_unreachable_server() {
    let listener = TcpListener::bind("127.0.0.1:0").expect("bind probe port");
    let addr = listener.local_addr().unwrap();
    drop(listener);
    let err = build::resolve_remote_ref_with(
        "main",
        &format!("http://{addr}/api"),
        &format!("http://{addr}/archive"),
        &fixture_opts(),
    )
    .expect_err("unreachable server");
    assert!(err.contains("cannot resolve ref"), "{err}");
    assert!(err.contains("main"), "{err}");
}

#[cfg(all(target_os = "linux", target_arch = "x86_64"))]
#[test]
fn remote_source_downloads_extracts_builds_and_adopts_tarball() {
    let commit = "abcdef0123456789abcdef0123456789abcdef01";
    let tarball = fixture_tarball(commit, true, true);
    let api_path = "/api/commits/main".to_owned();
    let archive_path = format!("/archive/{commit}.tar.gz");
    let archive_path_check = archive_path.clone();
    let (base, requests, handle) = start_fixture_server(move |path| {
        if path == api_path.as_str() {
            FixtureReply {
                status: 200,
                body: format!("{{\"sha\":\"{commit}\"}}").into_bytes(),
            }
        } else if path == archive_path.as_str() {
            FixtureReply {
                status: 200,
                body: tarball.clone(),
            }
        } else {
            FixtureReply {
                status: 404,
                body: Vec::new(),
            }
        }
    });
    let api_base = format!("{base}/api");
    let archive_base = format!("{base}/archive");
    let opts = fixture_opts();
    let work = temp_dir("remote-run");
    let source = build::fetch_remote_source_with(
        "main",
        &work,
        &api_base,
        &archive_base,
        &opts,
    )
    .expect("remote source");
    assert_eq!(source.commit_sha, commit);
    assert_eq!(source.commit_sha.len(), 40);
    assert!(source.commit_sha.bytes().all(|b| b.is_ascii_hexdigit()));
    assert_eq!(source.ref_name, "main");
    assert!(source.root.starts_with(&work));
    assert_eq!(
        source.build_script,
        source.root.join("build").join("build-all.sh")
    );
    assert_eq!(
        source.fork_dir,
        source.root.join("scummvm").join("fork")
    );
    assert!(!source.dirty);
    assert!(source.warnings.is_empty());

    let seen = requests.lock().unwrap().clone();
    assert!(
        seen.iter()
            .any(|request| request.as_str() == "/api/commits/main")
    );
    assert_eq!(
        seen.iter()
            .filter(|request| request.as_str() == archive_path_check.as_str())
            .count(),
        2,
        "probe plus download_to: {seen:?}"
    );

    let preflight = build::preflight_source(source.clone());
    assert_eq!(preflight.source, source);
    assert_eq!(preflight.source.commit_sha, commit);

    let install = work.join("install");
    fs::create_dir_all(&install).unwrap();
    fs::write(install.join("scummvm"), b"official-engine\n").unwrap();
    fs::write(install.join("comi-hd-state.json"), b"{\"schema\":1}\n").unwrap();

    let req = BuildRequest {
        source: source.clone(),
        log_path: work.join("build.log"),
        lock_path: work.join("build.lock"),
    };
    let mut session = build::start_build(&req).expect("start remote build");
    let exit = session.wait().expect("wait remote build");
    assert!(exit.success, "{exit:?}");
    assert_eq!(exit.code, Some(0));

    let artifact = build::check_build_artifact(&source).expect("artifact");
    assert_eq!(artifact.format, BinaryFormat::Elf);
    assert_eq!(artifact.version, "2.9.0");
    let result = build::adopt(&source, &artifact).expect("adopt");
    assert!(!result.official_build);
    assert_eq!(result.engine_version, "2.9.0");
    assert_eq!(result.commit_sha, commit);
    assert_eq!(result.ref_name, "main");
    assert_eq!(result.artifact_sha256, artifact.sha256);
    assert_eq!(
        fs::read(install.join("scummvm")).unwrap().as_slice(),
        b"official-engine\n"
    );
    assert_eq!(
        fs::read(install.join("comi-hd-state.json")).unwrap().as_slice(),
        b"{\"schema\":1}\n"
    );

    let _ = fs::remove_dir_all(&work);
    drop(handle);
}

#[test]
fn remote_source_reports_missing_script_missing_fork_and_bad_archive() {
    let missing_script_sha = "1111111111111111111111111111111111111111";
    let missing_fork_sha = "2222222222222222222222222222222222222222";
    let bad_archive_sha = "3333333333333333333333333333333333333333";
    let missing_script_ref = "no-script";
    let missing_fork_ref = "no-fork";
    let bad_archive_ref = "bad-archive";
    let missing_script_tarball = fixture_tarball(missing_script_sha, false, true);
    let missing_fork_tarball = fixture_tarball(missing_fork_sha, true, false);
    let bad_archive_tarball = b"not a gzip tarball".to_vec();
    let missing_script_archive = format!("/archive/{missing_script_sha}.tar.gz");
    let missing_fork_archive = format!("/archive/{missing_fork_sha}.tar.gz");
    let bad_archive_archive = format!("/archive/{bad_archive_sha}.tar.gz");
    let (base, _requests, handle) = start_fixture_server(move |path| {
        let sha = match path {
            "/api/commits/no-script" => Some(missing_script_sha),
            "/api/commits/no-fork" => Some(missing_fork_sha),
            "/api/commits/bad-archive" => Some(bad_archive_sha),
            _ => None,
        };
        if let Some(sha) = sha {
            return FixtureReply {
                status: 200,
                body: format!("{{\"sha\":\"{sha}\"}}").into_bytes(),
            };
        }
        if path == missing_script_archive.as_str() {
            return FixtureReply {
                status: 200,
                body: missing_script_tarball.clone(),
            };
        }
        if path == missing_fork_archive.as_str() {
            return FixtureReply {
                status: 200,
                body: missing_fork_tarball.clone(),
            };
        }
        if path == bad_archive_archive.as_str() {
            return FixtureReply {
                status: 200,
                body: bad_archive_tarball.clone(),
            };
        }
        FixtureReply {
            status: 404,
            body: Vec::new(),
        }
    });
    let api_base = format!("{base}/api");
    let archive_base = format!("{base}/archive");
    let opts = fixture_opts();
    let work = temp_dir("remote-bad");

    let err = build::fetch_remote_source_with(
        missing_script_ref,
        &work,
        &api_base,
        &archive_base,
        &opts,
    )
    .expect_err("missing build script");
    assert!(err.contains("remote source:"), "{err}");
    assert!(err.contains("build/build-all.sh"), "{err}");

    let err = build::fetch_remote_source_with(
        missing_fork_ref,
        &work,
        &api_base,
        &archive_base,
        &opts,
    )
    .expect_err("missing fork dir");
    assert!(err.contains("remote source:"), "{err}");
    assert!(err.contains("scummvm/fork"), "{err}");

    let err = build::fetch_remote_source_with(
        bad_archive_ref,
        &work,
        &api_base,
        &archive_base,
        &opts,
    )
    .expect_err("bad archive");
    assert!(err.contains("remote source:"), "{err}");
    assert!(err.contains("cannot extract"), "{err}");

    let _ = fs::remove_dir_all(&work);
    drop(handle);
}

#[cfg(unix)]
#[test]
fn local_folder_source_check_remains_git_based() {
    let (root, commit) = fixture_repo("local-still", BUILD_SCRIPT, true);
    let source = build::check_source(&root).expect("local source");
    assert_eq!(source.commit_sha, commit);
    assert!(!source.ref_name.is_empty());
    assert_eq!(
        source.build_script,
        root.join("build").join("build-all.sh")
    );
    assert_eq!(source.fork_dir, root.join("scummvm").join("fork"));
    assert!(!source.dirty);
    assert!(source.warnings.is_empty());
    let _ = fs::remove_dir_all(&root);
}
