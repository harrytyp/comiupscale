use std::fs;
use std::path::PathBuf;

use comi_hd_launcher::services::download::{
    check_space, download_to, part_path, DownloadOptions,
};

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-download-space-{tag}-{}",
        std::process::id()
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).expect("temp dir");
    dir
}

#[test]
fn download_to_rejects_when_target_has_not_enough_space() {
    let dir = temp_dir("reject");
    let dest = dir.join("asset.zip");
    let sha = "0".repeat(64);

    let err = download_to(
        "https://example.invalid/x",
        &dest,
        u64::MAX / 2,
        &sha,
        &DownloadOptions::default(),
        &mut |_, _| true,
    )
    .expect_err("oversized download must fail before any network attempt");

    assert!(err.contains("not enough disk space"), "{err}");
    assert!(!dest.exists(), "target must not exist: {}", dest.display());
    assert!(
        !part_path(&dest).exists(),
        "part file must not exist: {}",
        part_path(&dest).display()
    );

    let _ = fs::remove_dir_all(&dir);
}

#[test]
fn check_space_accepts_when_enough_space_is_available() {
    let dir = temp_dir("accept");
    let dest = dir.join("asset.zip");

    check_space(&dest, 1).expect("one byte must fit into a temp dir");

    let _ = fs::remove_dir_all(&dir);
}
