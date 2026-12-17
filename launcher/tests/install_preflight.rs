use std::cell::Cell;
use std::fs;
use std::path::{Path, PathBuf};

use comi_hd_launcher::services::download::DownloadOptions;
use comi_hd_launcher::services::game;
use comi_hd_launcher::services::install::{self, InstallRequest};

fn temp_root(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-install-preflight-{tag}-{}",
        std::process::id()
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).expect("temp dir");
    dir
}

fn request(root: &Path) -> InstallRequest {
    InstallRequest {
        game_dir: root.join("game"),
        target_dir: root.join("install/hd"),
        engine_dir: root.join("install/engine"),
        cache_dir: root.join("cache"),
        state_path: root.join("install/comi-hd-state.json"),
        scummvm_ini: root.join("scummvm.ini"),
        platform: "linux".to_owned(),
        release_json: String::new(),
        hd_packages_json: String::new(),
        download: DownloadOptions::default(),
    }
}

fn write_game_files(dir: &Path) {
    fs::create_dir_all(dir).expect("game dir");
    for name in game::REQUIRED_FILES {
        fs::write(dir.join(name), b"game").expect("game file");
    }
}

fn probe_files(root: &Path) -> Vec<PathBuf> {
    fn walk(dir: &Path, out: &mut Vec<PathBuf>) {
        let Ok(entries) = fs::read_dir(dir) else {
            return;
        };
        for entry in entries.flatten() {
            let path = entry.path();
            let name = entry.file_name();
            if name.to_string_lossy().starts_with(".comi-hd-write-test-") {
                out.push(path.clone());
            }
            if path.is_dir() {
                walk(&path, out);
            }
        }
    }
    let mut out = Vec::new();
    walk(root, &mut out);
    out
}

#[test]
fn preflight_succeeds_and_leaves_no_probe_files() {
    let root = temp_root("success");
    let req = request(&root);
    fs::create_dir_all(&req.target_dir).expect("target dir");
    fs::create_dir_all(&req.cache_dir).expect("cache dir");

    install::preflight_write_check(&req).expect("preflight");

    assert!(
        probe_files(&req.target_dir).is_empty(),
        "probe left in target: {:?}",
        probe_files(&req.target_dir)
    );
    assert!(
        probe_files(&req.cache_dir).is_empty(),
        "probe left in cache: {:?}",
        probe_files(&req.cache_dir)
    );
    assert!(
        probe_files(&root).is_empty(),
        "probe left in temp root: {:?}",
        probe_files(&root)
    );
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn preflight_fails_when_checked_path_is_regular_file() {
    let root = temp_root("file");
    let req = request(&root);
    fs::write(&req.cache_dir, b"not a directory").expect("cache file");

    let err = install::preflight_write_check(&req).expect_err("file must fail");
    assert!(
        err.contains(&req.cache_dir.display().to_string()),
        "path missing in error: {err}"
    );
    assert!(
        probe_files(&root).is_empty(),
        "probe left behind: {:?}",
        probe_files(&root)
    );
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn install_express_with_aborts_before_fetch_when_target_is_file() {
    let root = temp_root("no-fetch");
    let req = request(&root);
    write_game_files(&req.game_dir);
    fs::create_dir_all(req.target_dir.parent().expect("target parent")).expect("target parent");
    fs::write(&req.target_dir, b"not a directory").expect("target file");

    let calls = Cell::new(0u32);
    let mut fetch = |_: &str, _: &Path, _: u64, _: &str| -> Result<(), String> {
        calls.set(calls.get() + 1);
        Err("download must not be called".to_owned())
    };
    let err = install::install_express_with(&req, &mut fetch, &mut |_, _, _| {})
        .expect_err("preflight must fail");
    assert!(
        err.contains(&req.target_dir.display().to_string()),
        "path missing in error: {err}"
    );
    assert_eq!(calls.get(), 0, "fetch called before write test");
    assert!(!req.state_path.with_extension("lock").exists());
    let _ = fs::remove_dir_all(&root);
}
