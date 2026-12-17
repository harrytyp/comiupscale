use std::fs;
use std::path::PathBuf;
use std::process::Command;

fn binary() -> &'static str {
    env!("CARGO_BIN_EXE_comi-hd-launcher")
}

#[test]
fn smoke_selftest_tree_and_headless_png() {
    let selftest = Command::new(binary())
        .arg("--selftest")
        .output()
        .expect("run --selftest");
    assert!(
        selftest.status.success(),
        "selftest failed: {}",
        String::from_utf8_lossy(&selftest.stderr)
    );
    let stdout = String::from_utf8_lossy(&selftest.stdout);
    assert!(stdout.contains("selftest ok"), "unexpected selftest output: {stdout}");

    let tree = Command::new(binary())
        .arg("--dump-tree")
        .output()
        .expect("run --dump-tree");
    assert!(
        tree.status.success(),
        "dump-tree failed: {}",
        String::from_utf8_lossy(&tree.stderr)
    );
    let tree_stdout = String::from_utf8_lossy(&tree.stdout);
    assert!(tree_stdout.contains("play-button"), "tree missing play-button: {tree_stdout}");
    assert!(tree_stdout.lines().count() > 1, "tree output is empty");

    let out = std::env::temp_dir().join(format!(
        "comi-hd-launcher-smoke-{}.png",
        std::process::id()
    ));
    let _ = fs::remove_file(&out);
    let headless = Command::new(binary())
        .args([
            "--headless",
            "--page",
            "home",
            "--size",
            "640x400",
            "--out",
        ])
        .arg(&out)
        .output()
        .expect("run --headless");
    assert!(
        headless.status.success(),
        "headless failed: {}",
        String::from_utf8_lossy(&headless.stderr)
    );
    let bytes = fs::read(&out).expect("headless PNG exists");
    assert!(bytes.len() > 8, "PNG too small: {} bytes", bytes.len());
    assert_eq!(&bytes[..8], b"\x89PNG\r\n\x1a\n", "not a PNG signature");
    assert_eq!(
        (u32::from_be_bytes(bytes[16..20].try_into().unwrap()), u32::from_be_bytes(bytes[20..24].try_into().unwrap())),
        (640, 400),
        "unexpected PNG dimensions"
    );
    let _ = fs::remove_file(PathBuf::from(&out));
}


#[test]
fn logs_page_headless_png_and_tree_nodes() {
    let tree = Command::new(binary())
        .args(["--dump-tree", "--page", "logs", "--state", "success"])
        .output()
        .expect("run logs dump-tree");
    assert!(
        tree.status.success(),
        "logs dump-tree failed: {}",
        String::from_utf8_lossy(&tree.stderr)
    );
    let tree_stdout = String::from_utf8_lossy(&tree.stdout);
    for key in [
        "nav-logs",
        "report-save-button",
        "issue-open-button",
        "state-message",
        "log-entry-0",
        "log-entry-state",
    ] {
        assert!(tree_stdout.contains(key), "logs tree missing {key}: {tree_stdout}");
    }

    let out = std::env::temp_dir().join(format!(
        "comi-hd-launcher-logs-smoke-{}.png",
        std::process::id()
    ));
    let _ = fs::remove_file(&out);
    let headless = Command::new(binary())
        .args([
            "--headless",
            "--page",
            "logs",
            "--state",
            "success",
            "--out",
        ])
        .arg(&out)
        .output()
        .expect("run logs --headless");
    assert!(
        headless.status.success(),
        "logs headless failed: {}",
        String::from_utf8_lossy(&headless.stderr)
    );
    let bytes = fs::read(&out).expect("logs PNG exists");
    assert!(bytes.len() > 0, "logs PNG empty");
    assert_eq!(&bytes[..8], b"\x89PNG\r\n\x1a\n", "not a PNG signature");
    let _ = fs::remove_file(PathBuf::from(&out));
}


#[test]
fn versions_page_headless_png_and_tree_nodes() {
    let tree = Command::new(binary())
        .args(["--dump-tree", "--page", "versions", "--state", "success"])
        .output()
        .expect("run versions dump-tree");
    assert!(
        tree.status.success(),
        "versions dump-tree failed: {}",
        String::from_utf8_lossy(&tree.stderr)
    );
    let tree_stdout = String::from_utf8_lossy(&tree.stdout);
    for key in [
        "nav-versions",
        "version-switch-button",
        "state-message",
        "version-list-title",
        "version-scroll",
        "version-row-0",
        "version-installed",
        "version-selected",
        "version-unavailable",
    ] {
        assert!(tree_stdout.contains(key), "versions tree missing {key}: {tree_stdout}");
    }

    let out = std::env::temp_dir().join(format!(
        "comi-hd-launcher-versions-smoke-{}.png",
        std::process::id()
    ));
    let _ = fs::remove_file(&out);
    let headless = Command::new(binary())
        .args([
            "--headless",
            "--page",
            "versions",
            "--state",
            "success",
            "--out",
        ])
        .arg(&out)
        .output()
        .expect("run versions --headless");
    assert!(
        headless.status.success(),
        "versions headless failed: {}",
        String::from_utf8_lossy(&headless.stderr)
    );
    let bytes = fs::read(&out).expect("versions PNG exists");
    assert!(bytes.len() > 0, "versions PNG empty");
    assert_eq!(&bytes[..8], b"\x89PNG\r\n\x1a\n", "not a PNG signature");
    let _ = fs::remove_file(PathBuf::from(&out));
}


#[test]
fn engine_page_headless_png_and_tree_nodes() {
    let tree = Command::new(binary())
        .args(["--dump-tree", "--page", "engine", "--state", "success"])
        .output()
        .expect("run engine dump-tree");
    assert!(
        tree.status.success(),
        "engine dump-tree failed: {}",
        String::from_utf8_lossy(&tree.stderr)
    );
    let tree_stdout = String::from_utf8_lossy(&tree.stdout);
    for key in [
        "nav-engine",
        "engine-switch-button",
        "state-message",
        "engine-list-title",
        "engine-scroll",
        "engine-row-0",
        "engine-installed",
        "engine-selected",
        "engine-unavailable",
    ] {
        assert!(tree_stdout.contains(key), "engine tree missing {key}: {tree_stdout}");
    }

    let out = std::env::temp_dir().join(format!(
        "comi-hd-launcher-engine-smoke-{}.png",
        std::process::id()
    ));
    let _ = fs::remove_file(&out);
    let headless = Command::new(binary())
        .args([
            "--headless",
            "--page",
            "engine",
            "--state",
            "success",
            "--out",
        ])
        .arg(&out)
        .output()
        .expect("run engine --headless");
    assert!(
        headless.status.success(),
        "engine headless failed: {}",
        String::from_utf8_lossy(&headless.stderr)
    );
    let bytes = fs::read(&out).expect("engine PNG exists");
    assert!(bytes.len() > 8, "engine PNG too small: {} bytes", bytes.len());
    assert_eq!(&bytes[..8], b"\x89PNG\r\n\x1a\n", "not a PNG signature");
    let _ = fs::remove_file(PathBuf::from(&out));
}
