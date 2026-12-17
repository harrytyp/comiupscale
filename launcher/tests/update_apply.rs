use std::collections::BTreeMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Output};
use std::thread;
use std::time::{Duration, Instant};

use comi_hd_launcher::services::download::sha256_file;
use comi_hd_launcher::services::lock::Lock;
use comi_hd_launcher::services::manifest::Asset;
use comi_hd_launcher::services::updater::{
    self, ApplyError, StageRequest, UpdateResultStatus,
};
use sha2::{Digest, Sha256};

fn temp_root(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-update-apply-it-{tag}-{}",
        std::process::id()
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).unwrap();
    dir
}

fn helper_bin() -> PathBuf {
    PathBuf::from(env!("CARGO_BIN_EXE_update_helper"))
}

fn sha256_bytes(bytes: &[u8]) -> String {
    let mut hasher = Sha256::new();
    hasher.update(bytes);
    let digest = hasher.finalize();
    let mut out = String::with_capacity(64);
    for byte in digest {
        out.push_str(&format!("{byte:02x}"));
    }
    out
}

fn asset(url: &str, bytes: &[u8]) -> Asset {
    Asset {
        url: url.to_owned(),
        size: bytes.len() as u64,
        sha256: sha256_bytes(bytes),
    }
}

#[cfg(unix)]
fn write_exec(path: &Path, bytes: &[u8]) {
    use std::os::unix::fs::PermissionsExt;
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).unwrap();
    }
    fs::write(path, bytes).unwrap();
    let mut perms = fs::metadata(path).unwrap().permissions();
    perms.set_mode(0o755);
    fs::set_permissions(path, perms).unwrap();
}

#[cfg(not(unix))]
fn write_exec(path: &Path, bytes: &[u8]) {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).unwrap();
    }
    fs::write(path, bytes).unwrap();
}

fn old_script(marker: &Path) -> Vec<u8> {
    format!("#!/bin/sh\necho OLD >> '{}'\n", marker.display()).into_bytes()
}

fn new_script(marker: &Path) -> Vec<u8> {
    format!("#!/bin/sh\necho NEW >> '{}'\n", marker.display()).into_bytes()
}

fn wait_for_marker(path: &Path, expected: &[&str]) {
    let start = Instant::now();
    loop {
        let text = fs::read_to_string(path).unwrap_or_default();
        if expected.iter().all(|word| text.contains(word)) {
            return;
        }
        if start.elapsed() > Duration::from_secs(5) {
            panic!(
                "marker {} did not contain {:?}; got {:?}",
                path.display(),
                expected,
                text
            );
        }
        thread::sleep(Duration::from_millis(20));
    }
}

fn run_helper_direct(
    launcher: &Path,
    staged: &Path,
    staging: &Path,
    result: &Path,
    from: &str,
    to: &str,
    expected_sha: &str,
    extra: &[&str],
) -> Output {
    let mut cmd = Command::new(helper_bin());
    cmd.arg("--launcher")
        .arg(launcher)
        .arg("--staged")
        .arg(staged)
        .arg("--staging")
        .arg(staging)
        .arg("--result")
        .arg(result)
        .arg("--wait-pid")
        .arg("0")
        .arg("--from-version")
        .arg(from)
        .arg("--to-version")
        .arg(to)
        .arg("--sha256")
        .arg(expected_sha);
    for arg in extra {
        cmd.arg(arg);
    }
    cmd.output().expect("run update helper")
}

#[test]
fn success_from_fresh_install_swaps_restarts_and_second_start_cleans_up() {
    let root = temp_root("success-chain");
    let install = root.join("install");
    fs::create_dir_all(&install).unwrap();
    let launcher = install.join("comi-hd-launcher");
    let marker = root.join("launch.log");
    let old_bytes = format!(
        "#!/bin/sh\nsleep 0.15\necho OLD >> '{}'\n",
        marker.display()
    )
    .into_bytes();
    write_exec(&launcher, &old_bytes);
    let old_sha = sha256_file(&launcher).unwrap();
    // Fresh installation starts with only the old launcher executable.
    assert_eq!(fs::read_dir(&install).unwrap().count(), 1);

    let helper_bytes = fs::read(helper_bin()).unwrap();
    let new_bytes = new_script(&marker);
    let new_sha = sha256_bytes(&new_bytes);
    let helper_url = "https://example.invalid/update_helper";
    let launcher_url = "https://example.invalid/launcher-linux-x64";
    let mut routes: BTreeMap<String, Vec<u8>> = BTreeMap::new();
    routes.insert(helper_url.to_owned(), helper_bytes.clone());
    routes.insert(launcher_url.to_owned(), new_bytes.clone());
    let mut calls = Vec::new();
    let mut fetch = |url: &str, dest: &Path, _size: u64, _sha: &str| -> Result<(), String> {
        calls.push(url.to_owned());
        let bytes = routes
            .get(url)
            .ok_or_else(|| format!("fixture: no route {url}"))?;
        if let Some(parent) = dest.parent() {
            fs::create_dir_all(parent).map_err(|e| e.to_string())?;
        }
        fs::write(dest, bytes).map_err(|e| e.to_string())
    };
    let req = StageRequest::new(
        &install,
        &launcher,
        "linux-x64",
        "0.1.0",
        "0.1.1",
        asset(launcher_url, &new_bytes),
        Some(asset(helper_url, &helper_bytes)),
    );
    let staged = updater::stage_update_with(&req, &mut fetch).expect("stage update");
    assert_eq!(calls.len(), 2, "staged downloads: {calls:?}");
    assert!(updater::staging_dir(&install).is_dir());
    assert!(staged.helper_path.is_file());
    assert!(staged.staged_launcher_path.is_file());
    assert!(!updater::result_path(&install).exists());

    let mut old_process = Command::new(&launcher).spawn().expect("start old launcher");
    let mut helper_process = updater::launch_update_helper(&staged, old_process.id())
        .expect("launch helper");
    assert!(old_process.wait().unwrap().success());
    let helper_status = helper_process.wait().unwrap();
    assert!(helper_status.success(), "helper failed: {helper_status:?}");
    wait_for_marker(&marker, &["OLD", "NEW"]);
    let log = fs::read_to_string(&marker).unwrap();
    assert!(
        log.find("OLD").unwrap() < log.find("NEW").unwrap(),
        "helper must wait for old launcher exit before restart: {log:?}"
    );

    assert_eq!(fs::read(&launcher).unwrap(), new_bytes);
    assert_eq!(sha256_file(&launcher).unwrap(), new_sha);
    assert_ne!(sha256_file(&launcher).unwrap(), old_sha);

    let result = updater::read_update_result(&updater::result_path(&install))
        .unwrap()
        .expect("result file written");
    assert_eq!(result.status, UpdateResultStatus::Applied);
    assert_eq!(result.from_version, "0.1.0");
    assert_eq!(result.to_version, "0.1.1");
    assert_eq!(result.restored_version, "0.1.1");
    assert!(result.notice().contains("0.1.1"), "{}", result.notice());

    // Second launcher start consumes the result and removes staging/result.
    let second = updater::take_update_result(&install)
        .unwrap()
        .expect("result on second start");
    assert_eq!(second.status, UpdateResultStatus::Applied);
    assert!(second.notice().contains("0.1.1"), "{}", second.notice());
    assert!(!updater::result_path(&install).exists());
    assert!(!updater::staging_dir(&install).exists());
    let _ = fs::remove_dir_all(&root);
}


#[test]
fn second_stage_run_reuses_verified_files_without_downloads() {
    let root = temp_root("reuse");
    let install = root.join("install");
    fs::create_dir_all(&install).unwrap();
    let marker = root.join("launch.log");
    let old_bytes = old_script(&marker);
    let launcher = install.join("comi-hd-launcher");
    write_exec(&launcher, &old_bytes);
    let old_sha = sha256_file(&launcher).unwrap();

    let helper_bytes = fs::read(helper_bin()).unwrap();
    let new_bytes = new_script(&marker);
    let helper_url = "https://example.invalid/update_helper";
    let launcher_url = "https://example.invalid/launcher-linux-x64";
    let mut routes: BTreeMap<String, Vec<u8>> = BTreeMap::new();
    routes.insert(helper_url.to_owned(), helper_bytes.clone());
    routes.insert(launcher_url.to_owned(), new_bytes.clone());
    let mut calls = Vec::new();
    let mut fetch = |url: &str, dest: &Path, _size: u64, _sha: &str| -> Result<(), String> {
        calls.push(url.to_owned());
        let bytes = routes
            .get(url)
            .ok_or_else(|| format!("fixture: no route {url}"))?;
        if let Some(parent) = dest.parent() {
            fs::create_dir_all(parent).map_err(|e| e.to_string())?;
        }
        fs::write(dest, bytes).map_err(|e| e.to_string())
    };
    let req = StageRequest::new(
        &install,
        &launcher,
        "linux-x64",
        "0.1.0",
        "0.1.1",
        asset(launcher_url, &new_bytes),
        Some(asset(helper_url, &helper_bytes)),
    );
    updater::stage_update_with(&req, &mut fetch).expect("first stage");
    updater::stage_update_with(&req, &mut fetch).expect("second stage");
    assert_eq!(calls.len(), 2, "second stage downloaded again: {calls:?}");
    assert_eq!(sha256_file(&updater::staged_launcher_path(&install)).unwrap(), sha256_bytes(&new_bytes));
    assert_eq!(sha256_file(&updater::staged_helper_path(&install)).unwrap(), sha256_bytes(&helper_bytes));
    assert_eq!(sha256_file(&launcher).unwrap(), old_sha);
    assert!(!updater::result_path(&install).exists());
    updater::cleanup_update_staging(&install);
    assert!(!updater::staging_dir(&install).exists());
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn cancel_during_stage_leaves_old_binary_startable_and_no_result() {
    let root = temp_root("cancel");
    let install = root.join("install");
    fs::create_dir_all(&install).unwrap();
    let marker = root.join("launch.log");
    let old_bytes = old_script(&marker);
    let launcher = install.join("comi-hd-launcher");
    write_exec(&launcher, &old_bytes);
    let old_sha = sha256_file(&launcher).unwrap();

    let helper_bytes = fs::read(helper_bin()).unwrap();
    let new_bytes = new_script(&marker);
    let helper_url = "https://example.invalid/update_helper";
    let launcher_url = "https://example.invalid/launcher-linux-x64";
    let mut fetch = |url: &str, dest: &Path, _size: u64, _sha: &str| -> Result<(), String> {
        if url == helper_url {
            if let Some(parent) = dest.parent() {
                fs::create_dir_all(parent).map_err(|e| e.to_string())?;
            }
            return fs::write(dest, &helper_bytes).map_err(|e| e.to_string());
        }
        Err("cancelled by user".to_owned())
    };
    let req = StageRequest::new(
        &install,
        &launcher,
        "linux-x64",
        "0.1.0",
        "0.1.1",
        asset(launcher_url, &new_bytes),
        Some(asset(helper_url, &helper_bytes)),
    );
    let err = updater::stage_update_with(&req, &mut fetch).expect_err("cancel aborts stage");
    match &err {
        ApplyError::Aborted { component, .. } => assert_eq!(component, "launcher"),
        other => panic!("unexpected error: {other}"),
    }
    assert_eq!(err.code(), "aborted");
    assert_eq!(sha256_file(&launcher).unwrap(), old_sha);
    assert_eq!(fs::read(&launcher).unwrap(), old_bytes);
    assert!(!updater::result_path(&install).exists());
    assert!(!updater::staged_launcher_path(&install).exists());
    assert!(!updater::staged_launcher_path(&install).with_file_name("launcher.new.download").exists());
    // Old binary stays startable.
    assert!(Command::new(&launcher).status().unwrap().success());
    wait_for_marker(&marker, &["OLD"]);
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn wrong_hash_is_rejected_before_swap_and_old_sha_stays_identical() {
    let root = temp_root("wrong-hash");
    let install = root.join("install");
    fs::create_dir_all(&install).unwrap();
    let marker = root.join("launch.log");
    let old_bytes = old_script(&marker);
    let launcher = install.join("comi-hd-launcher");
    write_exec(&launcher, &old_bytes);
    let old_sha = sha256_file(&launcher).unwrap();

    let helper_bytes = fs::read(helper_bin()).unwrap();
    let new_bytes = new_script(&marker);
    let helper_url = "https://example.invalid/update_helper";
    let launcher_url = "https://example.invalid/launcher-linux-x64";
    let mut routes: BTreeMap<String, Vec<u8>> = BTreeMap::new();
    routes.insert(helper_url.to_owned(), helper_bytes.clone());
    routes.insert(launcher_url.to_owned(), new_bytes.clone());
    let mut fetch = |url: &str, dest: &Path, _size: u64, _sha: &str| -> Result<(), String> {
        let bytes = routes
            .get(url)
            .ok_or_else(|| format!("fixture: no route {url}"))?;
        if let Some(parent) = dest.parent() {
            fs::create_dir_all(parent).map_err(|e| e.to_string())?;
        }
        fs::write(dest, bytes).map_err(|e| e.to_string())
    };
    let mut bad_asset = asset(launcher_url, &new_bytes);
    bad_asset.sha256 = "0".repeat(64);
    let req = StageRequest::new(
        &install,
        &launcher,
        "linux-x64",
        "0.1.0",
        "0.1.1",
        bad_asset,
        Some(asset(helper_url, &helper_bytes)),
    );
    let err = updater::stage_update_with(&req, &mut fetch).expect_err("wrong hash must fail");
    match &err {
        ApplyError::HashMismatch {
            component, expected, ..
        } => {
            assert_eq!(component, "launcher");
            assert_eq!(expected, &"0".repeat(64));
        }
        other => panic!("unexpected error: {other}"),
    }
    assert_eq!(err.code(), "hash_mismatch");
    assert_eq!(sha256_file(&launcher).unwrap(), old_sha);
    assert_eq!(fs::read(&launcher).unwrap(), old_bytes);
    assert!(!updater::staged_launcher_path(&install).exists());
    assert!(!updater::result_path(&install).exists());
    assert!(Command::new(&launcher).status().unwrap().success());
    wait_for_marker(&marker, &["OLD"]);
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn missing_or_failing_helper_fetch_blocks_update_cleanly() {
    let root = temp_root("missing-helper");
    let install = root.join("install");
    fs::create_dir_all(&install).unwrap();
    let marker = root.join("launch.log");
    let old_bytes = old_script(&marker);
    let launcher = install.join("comi-hd-launcher");
    write_exec(&launcher, &old_bytes);
    let old_sha = sha256_file(&launcher).unwrap();
    let new_bytes = new_script(&marker);
    let helper_bytes = fs::read(helper_bin()).unwrap();
    let helper_url = "https://example.invalid/update_helper";
    let launcher_url = "https://example.invalid/launcher-linux-x64";

    let mut no_calls = Vec::new();
    let mut fetch_none = |url: &str, _dest: &Path, _size: u64, _sha: &str| -> Result<(), String> {
        no_calls.push(url.to_owned());
        Err("fixture: offline".to_owned())
    };
    let req_missing = StageRequest::new(
        &install,
        &launcher,
        "linux-x64",
        "0.1.0",
        "0.1.1",
        asset(launcher_url, &new_bytes),
        None,
    );
    let err = updater::stage_update_with(&req_missing, &mut fetch_none)
        .expect_err("missing helper asset must fail");
    assert_eq!(err.code(), "missing_helper_asset");
    assert!(no_calls.is_empty(), "no fetch without helper asset: {no_calls:?}");
    assert_eq!(sha256_file(&launcher).unwrap(), old_sha);
    assert!(!updater::result_path(&install).exists());

    let mut calls = Vec::new();
    let mut fetch_fail = |url: &str, _dest: &Path, _size: u64, _sha: &str| -> Result<(), String> {
        calls.push(url.to_owned());
        Err("fixture: helper unavailable".to_owned())
    };
    let req_failing = StageRequest::new(
        &install,
        &launcher,
        "linux-x64",
        "0.1.0",
        "0.1.1",
        asset(launcher_url, &new_bytes),
        Some(asset(helper_url, &helper_bytes)),
    );
    let err = updater::stage_update_with(&req_failing, &mut fetch_fail)
        .expect_err("helper fetch failure must fail");
    match &err {
        ApplyError::Download { component, .. } => assert_eq!(component, "update helper"),
        other => panic!("unexpected error: {other}"),
    }
    assert_eq!(calls, vec![helper_url.to_owned()]);
    assert_eq!(sha256_file(&launcher).unwrap(), old_sha);
    assert!(!updater::result_path(&install).exists());
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn crash_mid_swap_keeps_old_binary_byte_identical_and_startable() {
    let root = temp_root("crash-mid-swap");
    let install = root.join("install");
    fs::create_dir_all(&install).unwrap();
    let marker = root.join("launch.log");
    let old_bytes = old_script(&marker);
    let new_bytes = new_script(&marker);
    let launcher = install.join("comi-hd-launcher");
    write_exec(&launcher, &old_bytes);
    let old_sha = sha256_file(&launcher).unwrap();
    let staging = updater::staging_dir(&install);
    fs::create_dir_all(&staging).unwrap();
    let staged = staging.join("launcher.new");
    write_exec(&staged, &new_bytes);
    let result = updater::result_path(&install);

    let output = run_helper_direct(
        &launcher,
        &staged,
        &staging,
        &result,
        "0.1.0",
        "0.1.1",
        &sha256_bytes(&new_bytes),
        &["--crash-at", "after-backup"],
    );
    assert_eq!(output.status.code(), Some(70));
    assert_eq!(sha256_file(&launcher).unwrap(), old_sha);
    assert_eq!(fs::read(&launcher).unwrap(), old_bytes);
    assert!(!result.exists());
    assert!(Command::new(&launcher).status().unwrap().success());
    wait_for_marker(&marker, &["OLD"]);
    // Next startup clears the leftover staging directory.
    assert!(updater::take_update_result(&install).unwrap().is_none());
    assert!(!staging.exists());
    assert_eq!(sha256_file(&launcher).unwrap(), old_sha);
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn simulated_windows_locked_file_rolls_back_and_cleans_up() {
    let root = temp_root("locked");
    let install = root.join("install");
    fs::create_dir_all(&install).unwrap();
    let marker = root.join("launch.log");
    let old_bytes = old_script(&marker);
    let new_bytes = new_script(&marker);
    let launcher = install.join("comi-hd-launcher");
    write_exec(&launcher, &old_bytes);
    let old_sha = sha256_file(&launcher).unwrap();
    let staging = updater::staging_dir(&install);
    fs::create_dir_all(&staging).unwrap();
    let staged = staging.join("launcher.new");
    write_exec(&staged, &new_bytes);
    let result = updater::result_path(&install);

    let output = run_helper_direct(
        &launcher,
        &staged,
        &staging,
        &result,
        "0.1.0",
        "0.1.1",
        &sha256_bytes(&new_bytes),
        &["--simulate-locked", launcher.to_str().unwrap()],
    );
    assert!(!output.status.success());
    assert_eq!(sha256_file(&launcher).unwrap(), old_sha);
    assert_eq!(fs::read(&launcher).unwrap(), old_bytes);
    wait_for_marker(&marker, &["OLD"]);
    assert!(!marker.exists() || !fs::read_to_string(&marker).unwrap().contains("NEW"));
    let parsed = updater::read_update_result(&result).unwrap().expect("rollback result");
    assert_eq!(parsed.status, UpdateResultStatus::RolledBack);
    assert_eq!(parsed.restored_version, "0.1.0");
    assert!(parsed.notice().contains("0.1.0"), "{}", parsed.notice());

    let second = updater::take_update_result(&install)
        .unwrap()
        .expect("second start reads rollback result");
    assert_eq!(second.status, UpdateResultStatus::RolledBack);
    assert!(second.notice().contains("Launcher 0.1.0"), "{}", second.notice());
    assert!(!result.exists());
    assert!(!staging.exists());
    assert_eq!(sha256_file(&launcher).unwrap(), old_sha);
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn rollback_after_swap_restores_byte_identity_and_cleans_up() {
    let root = temp_root("rollback-spawn");
    let install = root.join("install");
    fs::create_dir_all(&install).unwrap();
    let marker = root.join("launch.log");
    let old_bytes = old_script(&marker);
    let new_bytes = b"#!/nonexistent/interpreter-comi-test\necho NEW\n".to_vec();
    let launcher = install.join("comi-hd-launcher");
    write_exec(&launcher, &old_bytes);
    let old_sha = sha256_file(&launcher).unwrap();
    let staging = updater::staging_dir(&install);
    fs::create_dir_all(&staging).unwrap();
    let staged = staging.join("launcher.new");
    write_exec(&staged, &new_bytes);
    let result = updater::result_path(&install);

    let output = run_helper_direct(
        &launcher,
        &staged,
        &staging,
        &result,
        "0.1.0",
        "0.1.1",
        &sha256_bytes(&new_bytes),
        &[],
    );
    assert!(!output.status.success());
    // The new binary was swapped in, failed to start, and the backup restored old bytes.
    assert_eq!(fs::read(&launcher).unwrap(), old_bytes);
    assert_eq!(sha256_file(&launcher).unwrap(), old_sha);
    wait_for_marker(&marker, &["OLD"]);
    let parsed = updater::read_update_result(&result).unwrap().expect("rollback result");
    assert_eq!(parsed.status, UpdateResultStatus::RolledBack);
    assert_eq!(parsed.restored_version, "0.1.0");
    assert!(parsed.notice().contains("0.1.0"), "{}", parsed.notice());

    let second = updater::take_update_result(&install)
        .unwrap()
        .expect("second start reads rollback result");
    assert_eq!(second.status, UpdateResultStatus::RolledBack);
    assert!(!result.exists());
    assert!(!staging.exists());
    assert_eq!(sha256_file(&launcher).unwrap(), old_sha);
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn second_start_reads_applied_or_restored_result_and_cleans_staging() {
    let root = temp_root("result-display");
    let install = root.join("install");
    fs::create_dir_all(&install).unwrap();
    let staging = updater::staging_dir(&install);
    let result = updater::result_path(&install);

    fs::create_dir_all(&staging).unwrap();
    fs::write(staging.join("leftover"), b"x").unwrap();
    fs::write(
        &result,
        r#"{"schema":1,"status":"applied","from_version":"0.1.0","to_version":"0.1.1","restored_version":"0.1.1","message":""}"#,
    )
    .unwrap();
    let applied = updater::take_update_result(&install)
        .unwrap()
        .expect("applied result");
    assert_eq!(applied.status, UpdateResultStatus::Applied);
    assert!(applied.notice().contains("Launcher auf 0.1.1 aktualisiert"), "{}", applied.notice());
    assert!(!result.exists());
    assert!(!staging.exists());
    assert!(updater::take_update_result(&install).unwrap().is_none());

    fs::create_dir_all(&staging).unwrap();
    fs::write(staging.join("leftover"), b"y").unwrap();
    fs::write(
        &result,
        r#"{"schema":1,"status":"rolled_back","from_version":"0.1.0","to_version":"0.1.1","restored_version":"0.1.0"}"#,
    )
    .unwrap();
    let rolled = updater::take_update_result(&install)
        .unwrap()
        .expect("rolled back result");
    assert_eq!(rolled.status, UpdateResultStatus::RolledBack);
    assert!(rolled.notice().contains("Launcher 0.1.0 wiederhergestellt"), "{}", rolled.notice());
    assert!(!result.exists());
    assert!(!staging.exists());
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn staging_lock_blocks_concurrent_update_and_releases_on_drop() {
    let root = temp_root("lock");
    let install = root.join("install");
    fs::create_dir_all(&install).unwrap();
    let marker = root.join("launch.log");
    let old_bytes = old_script(&marker);
    let launcher = install.join("comi-hd-launcher");
    write_exec(&launcher, &old_bytes);
    let old_sha = sha256_file(&launcher).unwrap();
    let staging = updater::staging_dir(&install);
    fs::create_dir_all(&staging).unwrap();
    let held = Lock::acquire(&staging.join("lock")).expect("hold staging lock");

    let new_bytes = new_script(&marker);
    let helper_bytes = fs::read(helper_bin()).unwrap();
    let mut calls = Vec::new();
    let mut fetch = |url: &str, _dest: &Path, _size: u64, _sha: &str| -> Result<(), String> {
        calls.push(url.to_owned());
        Err("should not download while locked".to_owned())
    };
    let req = StageRequest::new(
        &install,
        &launcher,
        "linux-x64",
        "0.1.0",
        "0.1.1",
        asset("https://example.invalid/launcher", &new_bytes),
        Some(asset("https://example.invalid/helper", &helper_bytes)),
    );
    let err = updater::stage_update_with(&req, &mut fetch).expect_err("lock blocks stage");
    assert_eq!(err.code(), "io");
    assert!(err.to_string().contains("held by another instance"), "{err}");
    assert!(calls.is_empty(), "locked stage fetched {calls:?}");
    assert_eq!(sha256_file(&launcher).unwrap(), old_sha);
    drop(held);
    assert!(!staging.join("lock").exists());
    assert_eq!(sha256_file(&launcher).unwrap(), old_sha);
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn release_manifest_carries_optional_update_helper_asset_per_platform() {
    let launcher_sha = sha256_bytes(b"launcher");
    let helper_sha = sha256_bytes(b"helper");
    let text = format!(
        r#"{{
            "schema": 1,
            "launcher": {{
                "version": "0.1.1",
                "assets": {{"linux-x64": {{"url":"https://example.invalid/launcher","size":8,"sha256":"{launcher_sha}"}}}},
                "helper_assets": {{"linux-x64": {{"url":"https://example.invalid/helper","size":6,"sha256":"{helper_sha}"}}}}
            }},
            "engines": []
        }}"#
    );
    let manifest = updater::load_release_metadata(&text).expect("release with helper asset");
    let helper = manifest
        .launcher
        .helper_assets
        .get("linux-x64")
        .expect("helper asset present");
    assert_eq!(helper.url, "https://example.invalid/helper");
    assert_eq!(helper.sha256, helper_sha);
    assert_eq!(helper.size, 6);

    let without = r#"{"schema":1,"launcher":{"version":"0.1.1","assets":{"linux-x64":{"url":"https://example.invalid/launcher","size":8,"sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}}},"engines":[]}"#;
    let old = updater::load_release_metadata(without).expect("old release without helper");
    assert!(old.launcher.helper_assets.is_empty());
}

const FIXTURE_HELPER_URL: &str = "https://example.invalid/update_helper";
const FIXTURE_LAUNCHER_URL: &str = "https://example.invalid/launcher-linux-x64";

fn fixture_stage_request(
    install: &Path,
    launcher: &Path,
    new_bytes: &[u8],
    helper_bytes: &[u8],
) -> StageRequest {
    StageRequest::new(
        install,
        launcher,
        "linux-x64",
        "0.1.0",
        "0.1.1",
        asset(FIXTURE_LAUNCHER_URL, new_bytes),
        Some(asset(FIXTURE_HELPER_URL, helper_bytes)),
    )
}

fn stage_fixture_with_fetch(
    req: &StageRequest,
    helper_bytes: &[u8],
    new_bytes: &[u8],
) -> Result<updater::StagedUpdate, ApplyError> {
    let mut routes: BTreeMap<String, Vec<u8>> = BTreeMap::new();
    routes.insert(FIXTURE_HELPER_URL.to_owned(), helper_bytes.to_vec());
    routes.insert(FIXTURE_LAUNCHER_URL.to_owned(), new_bytes.to_vec());
    let mut fetch = |url: &str, dest: &Path, _size: u64, _sha: &str| -> Result<(), String> {
        let bytes = routes
            .get(url)
            .ok_or_else(|| format!("fixture: no route {url}"))?;
        if let Some(parent) = dest.parent() {
            fs::create_dir_all(parent).map_err(|e| e.to_string())?;
        }
        fs::write(dest, bytes).map_err(|e| e.to_string())
    };
    updater::stage_update_with(req, &mut fetch)
}

#[test]
fn extra_regular_file_in_staging_is_rejected_with_name_and_reason() {
    let root = temp_root("staging-extra-file");
    let install = root.join("install");
    fs::create_dir_all(&install).unwrap();
    let marker = root.join("launch.log");
    let old_bytes = old_script(&marker);
    let launcher = install.join("comi-hd-launcher");
    write_exec(&launcher, &old_bytes);
    let old_sha = sha256_file(&launcher).unwrap();

    let helper_bytes = fs::read(helper_bin()).unwrap();
    let new_bytes = new_script(&marker);
    let staging = updater::staging_dir(&install);
    fs::create_dir_all(&staging).unwrap();
    fs::write(staging.join("smuggled.txt"), b"extra entry").unwrap();

    let req = fixture_stage_request(&install, &launcher, &new_bytes, &helper_bytes);
    let err = stage_fixture_with_fetch(&req, &helper_bytes, &new_bytes)
        .expect_err("extra regular staging file must be rejected");
    assert_eq!(err.code(), "io");
    let text = err.to_string();
    assert!(text.starts_with("update staging:"), "{text}");
    assert!(text.contains("smuggled.txt"), "{text}");
    assert!(
        text.contains("not an allowed staging entry"),
        "{text}"
    );
    assert_eq!(sha256_file(&launcher).unwrap(), old_sha);
    assert_eq!(fs::read(&launcher).unwrap(), old_bytes);
    assert!(!updater::result_path(&install).exists());
    let _ = fs::remove_dir_all(&root);
}

#[cfg(unix)]
#[test]
fn symlink_in_staging_is_rejected_with_name_and_reason() {
    let root = temp_root("staging-symlink");
    let install = root.join("install");
    fs::create_dir_all(&install).unwrap();
    let marker = root.join("launch.log");
    let old_bytes = old_script(&marker);
    let launcher = install.join("comi-hd-launcher");
    write_exec(&launcher, &old_bytes);
    let old_sha = sha256_file(&launcher).unwrap();

    let helper_bytes = fs::read(helper_bin()).unwrap();
    let new_bytes = new_script(&marker);
    let staging = updater::staging_dir(&install);
    fs::create_dir_all(&staging).unwrap();
    let outside = root.join("outside-launcher");
    fs::write(&outside, b"outside").unwrap();
    std::os::unix::fs::symlink(&outside, staging.join("linked-entry")).unwrap();

    let req = fixture_stage_request(&install, &launcher, &new_bytes, &helper_bytes);
    let err = stage_fixture_with_fetch(&req, &helper_bytes, &new_bytes)
        .expect_err("symlink in staging must be rejected");
    assert_eq!(err.code(), "io");
    let text = err.to_string();
    assert!(text.starts_with("update staging:"), "{text}");
    assert!(text.contains("linked-entry"), "{text}");
    assert!(text.contains("symlink not allowed"), "{text}");
    assert_eq!(sha256_file(&launcher).unwrap(), old_sha);
    assert_eq!(fs::read(&launcher).unwrap(), old_bytes);
    assert!(!updater::result_path(&install).exists());
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn clean_staging_is_accepted_and_unsafe_entries_are_rejected() {
    let root = temp_root("staging-validate");
    let staging = root.join(".comi-update");
    fs::create_dir_all(&staging).unwrap();
    fs::write(staging.join("lock"), b"1 2\n").unwrap();
    fs::write(staging.join(updater::staged_helper_name()), b"helper").unwrap();
    fs::write(staging.join("launcher.new"), b"launcher").unwrap();
    updater::validate_staging_dir(&staging).expect("clean staging is accepted");

    #[cfg(not(windows))]
    {
        for (bad, reason) in [
            ("CON", "reserved Windows name"),
            ("lpt1.txt", "reserved Windows name"),
            ("trailing.", "ends with dot or space"),
            ("trailing ", "ends with dot or space"),
            ("with:colon", "contains ':'"),
            ("with\\slash", "path separator"),
        ] {
            let path = staging.join(bad);
            fs::write(&path, b"x").unwrap();
            let err = updater::validate_staging_dir(&staging)
                .expect_err("unsafe staging name must be rejected");
            assert!(err.contains(reason), "entry {bad:?}: {err}");
            fs::remove_file(&path).unwrap();
        }

        fs::create_dir(staging.join("subdir")).unwrap();
        let err = updater::validate_staging_dir(&staging)
            .expect_err("directory in staging must be rejected");
        assert!(err.contains("subdir"), "{err}");
        assert!(err.contains("directory not allowed"), "{err}");
        fs::remove_dir(staging.join("subdir")).unwrap();
    }

    updater::validate_staging_dir(&staging).expect("clean staging still accepted");
    let _ = fs::remove_dir_all(&root);
}
