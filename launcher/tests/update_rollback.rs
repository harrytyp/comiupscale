use std::collections::BTreeMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command;

use comi_hd_launcher::services::download::sha256_file;
use comi_hd_launcher::services::patch;
use comi_hd_launcher::services::state::{self, StateDoc};
use comi_hd_launcher::services::updater::{
    self, CheckOptions, HttpRequest, HttpResponse, Platform, RollbackError, RollbackRequest,
    Transport,
};

const API_URL: &str = "https://api.github.example/repos/example/repo/releases?per_page=100";
const LAUNCHER_URL_V1: &str = "https://example.invalid/launcher-linux-0.1.0";
const ENGINE_URL_V1: &str = "https://example.invalid/engine-linux-v0.0.74.zip";

struct FakeResponse {
    status: u16,
    body: Vec<u8>,
}

impl FakeResponse {
    fn ok(body: impl Into<Vec<u8>>) -> Self {
        Self {
            status: 200,
            body: body.into(),
        }
    }
}

#[derive(Default)]
struct FakeTransport {
    routes: BTreeMap<String, FakeResponse>,
    requests: Vec<String>,
}

impl FakeTransport {
    fn route(mut self, url: &str, body: impl Into<Vec<u8>>) -> Self {
        self.routes.insert(
            url.to_owned(),
            FakeResponse::ok(body),
        );
        self
    }
}

impl Transport for FakeTransport {
    fn get(&mut self, request: &HttpRequest) -> Result<HttpResponse, String> {
        self.requests.push(request.url.clone());
        let Some(reply) = self.routes.get(&request.url) else {
            return Err(format!("unexpected fixture request {}", request.url));
        };
        Ok(HttpResponse {
            status: reply.status,
            headers: BTreeMap::new(),
            body: reply.body.clone(),
        })
    }
}

fn temp_root(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-update-rollback-it-{tag}-{}",
        std::process::id()
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).unwrap();
    dir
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

fn crc32(data: &[u8]) -> u32 {
    let mut crc = 0xffff_ffffu32;
    for &byte in data {
        crc ^= byte as u32;
        for _ in 0..8 {
            crc = if crc & 1 != 0 {
                (crc >> 1) ^ 0xedb8_8320
            } else {
                crc >> 1
            };
        }
    }
    !crc
}

fn build_zip(entries: &[(&str, &[u8])]) -> Vec<u8> {
    let mut out = Vec::new();
    let mut central = Vec::new();
    for (name, data) in entries {
        let offset = out.len() as u32;
        let name_bytes = name.as_bytes();
        out.extend_from_slice(&0x0403_4b50u32.to_le_bytes());
        out.extend_from_slice(&20u16.to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out.extend_from_slice(&crc32(data).to_le_bytes());
        out.extend_from_slice(&(data.len() as u32).to_le_bytes());
        out.extend_from_slice(&(data.len() as u32).to_le_bytes());
        out.extend_from_slice(&(name_bytes.len() as u16).to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out.extend_from_slice(name_bytes);
        out.extend_from_slice(data);

        central.extend_from_slice(&0x0201_4b50u32.to_le_bytes());
        central.extend_from_slice(&((3u16 << 8) | 20).to_le_bytes());
        central.extend_from_slice(&20u16.to_le_bytes());
        central.extend_from_slice(&0u16.to_le_bytes());
        central.extend_from_slice(&0u16.to_le_bytes());
        central.extend_from_slice(&0u32.to_le_bytes());
        central.extend_from_slice(&crc32(data).to_le_bytes());
        central.extend_from_slice(&(data.len() as u32).to_le_bytes());
        central.extend_from_slice(&(data.len() as u32).to_le_bytes());
        central.extend_from_slice(&(name_bytes.len() as u16).to_le_bytes());
        central.extend_from_slice(&0u16.to_le_bytes());
        central.extend_from_slice(&0u16.to_le_bytes());
        central.extend_from_slice(&0u16.to_le_bytes());
        central.extend_from_slice(&0u16.to_le_bytes());
        central.extend_from_slice(&(0o100644u32 << 16).to_le_bytes());
        central.extend_from_slice(&offset.to_le_bytes());
        central.extend_from_slice(name_bytes);
    }
    let cd_offset = out.len() as u32;
    let count = entries.len() as u16;
    out.extend_from_slice(&central);
    out.extend_from_slice(&0x0605_4b50u32.to_le_bytes());
    out.extend_from_slice(&0u16.to_le_bytes());
    out.extend_from_slice(&0u16.to_le_bytes());
    out.extend_from_slice(&count.to_le_bytes());
    out.extend_from_slice(&count.to_le_bytes());
    out.extend_from_slice(&(central.len() as u32).to_le_bytes());
    out.extend_from_slice(&cd_offset.to_le_bytes());
    out.extend_from_slice(&0u16.to_le_bytes());
    out
}

fn asset_json(url: &str, bytes: &[u8]) -> String {
    format!(
        r#"{{"url":"{url}","size":{},"sha256":"{}"}}"#,
        bytes.len(),
        patch::sha256_hex(bytes)
    )
}

fn release_json(
    launcher_version: &str,
    engine_version: &str,
    launcher_url: &str,
    launcher_bytes: &[u8],
    engine_url: &str,
    engine_bytes: &[u8],
) -> String {
    format!(
        r#"{{
            "schema": 1,
            "build": {{
                "official_build": true,
                "commit": "abc123",
                "ref": "v{launcher_version}",
                "built_at": "2026-12-01"
            }},
            "launcher": {{
                "version": "{launcher_version}",
                "assets": {{ "linux-x64": {} }}
            }},
            "engines": [
                {{
                    "version": "{engine_version}",
                    "assets": {{ "linux-x64": {} }}
                }}
            ]
        }}"#,
        asset_json(launcher_url, launcher_bytes),
        asset_json(engine_url, engine_bytes)
    )
}

fn old_release_json() -> String {
    let launcher = old_launcher_bytes();
    let engine = old_engine_zip();
    release_json(
        "0.1.0",
        "v0.0.74",
        LAUNCHER_URL_V1,
        &launcher,
        ENGINE_URL_V1,
        &engine,
    )
}

fn old_launcher_bytes() -> Vec<u8> {
    b"#!/bin/sh\necho OLD-LAUNCHER\n".to_vec()
}

fn current_launcher_bytes() -> Vec<u8> {
    b"#!/bin/sh\necho CURRENT-LAUNCHER\n".to_vec()
}

fn old_engine_script() -> Vec<u8> {
    b"#!/bin/sh\necho OLD-ENGINE\n".to_vec()
}

fn old_engine_zip() -> Vec<u8> {
    build_zip(&[
        ("scummvm", old_engine_script().as_slice()),
        ("engine.txt", b"old-engine-package"),
        ("saves/slot1.sav", b"package-must-not-overwrite-save"),
        ("hd/audio/voice.wav", b"package-must-not-overwrite-audio"),
    ])
}

fn write_current_install(root: &Path) -> (PathBuf, PathBuf, PathBuf, PathBuf) {
    let install = root.join("install");
    let engine_dir = install.join("engine");
    let launcher = install.join("comi-hd-launcher");
    let state_path = install.join("comi-hd-state.json");
    fs::create_dir_all(&engine_dir).unwrap();
    write_exec(&launcher, &current_launcher_bytes());
    write_exec(&engine_dir.join("scummvm"), b"#!/bin/sh\necho CURRENT-ENGINE\n");
    fs::write(engine_dir.join("engine.txt"), b"current-engine-package").unwrap();
    fs::create_dir_all(engine_dir.join("saves")).unwrap();
    fs::write(engine_dir.join("saves/slot1.sav"), b"user-save-bytes").unwrap();
    fs::create_dir_all(engine_dir.join("hd/audio")).unwrap();
    fs::write(engine_dir.join("hd/audio/voice.wav"), b"own-audio-bytes").unwrap();
    fs::create_dir_all(engine_dir.join("hd/videos")).unwrap();
    fs::write(engine_dir.join("hd/videos/intro.mp4"), b"own-video-bytes").unwrap();
    fs::create_dir_all(engine_dir.join("custom")).unwrap();
    fs::write(engine_dir.join("custom/notes.txt"), b"unknown-user-file").unwrap();
    fs::write(engine_dir.join("scummvm.ini"), b"[comi]\nhd_path=/games/hd\n").unwrap();
    let doc = StateDoc {
        schema: state::SCHEMA,
        launcher_version: "0.1.1".to_owned(),
        engine_version: "v0.0.75".to_owned(),
        engine_file_hashes: BTreeMap::new(),
        hd_version: "1.0.11".to_owned(),
        hd_path: Some("/games/comi/hd".to_owned()),
        components: vec!["engine".to_owned(), "hd-express".to_owned()],
        patches: vec!["1.0.11".to_owned()],
        official_build: true,
        engine_channel: None,
        language: None,
        install_dir: None,
        game_dir: None,
        hd_base_version: None,
        package_cache: None,
        last_check: None,
    };
    state::write_state_atomic(&state_path, &doc).unwrap();
    (install, engine_dir, launcher, state_path)
}

fn preserved_hashes(engine_dir: &Path) -> BTreeMap<String, String> {
    let paths = [
        "saves/slot1.sav",
        "hd/audio/voice.wav",
        "hd/videos/intro.mp4",
        "custom/notes.txt",
        "scummvm.ini",
    ];
    paths
        .into_iter()
        .map(|rel| {
            (
                rel.to_owned(),
                sha256_file(&engine_dir.join(rel)).unwrap(),
            )
        })
        .collect()
}

fn request(
    install: &Path,
    launcher: &Path,
    engine_dir: &Path,
    state_path: &Path,
    manifest_json: &str,
) -> RollbackRequest {
    RollbackRequest::new(
        install,
        launcher,
        engine_dir,
        state_path,
        Platform::parse("linux-x64").unwrap(),
        "v0.1.0",
        updater::load_release_metadata(manifest_json).expect("fixture manifest"),
    )
}

#[test]
fn rollback_to_fixture_release_sets_state_and_preserves_user_files() {
    let root = temp_root("success");
    let (install, engine_dir, launcher, state_path) = write_current_install(&root);
    let before = preserved_hashes(&engine_dir);
    let state_before = fs::read(&state_path).unwrap();

    let manifest_json = old_release_json();
    let req = request(&install, &launcher, &engine_dir, &state_path, &manifest_json);
    let launcher_bytes = old_launcher_bytes();
    let engine_bytes = old_engine_zip();
    let mut routes: BTreeMap<String, Vec<u8>> = BTreeMap::new();
    routes.insert(LAUNCHER_URL_V1.to_owned(), launcher_bytes.clone());
    routes.insert(ENGINE_URL_V1.to_owned(), engine_bytes.clone());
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
    let mut events = Vec::new();
    let report = updater::rollback_with(
        &req,
        &mut fetch,
        &mut |phase, done, total| events.push((phase.to_owned(), done, total)),
    )
    .expect("rollback succeeds");

    assert_eq!(calls, vec![LAUNCHER_URL_V1, ENGINE_URL_V1]);
    assert_eq!(report.from_launcher_version.as_deref(), Some("0.1.1"));
    assert_eq!(report.from_engine_version.as_deref(), Some("v0.0.75"));
    assert_eq!(report.launcher_version, "0.1.0");
    assert_eq!(report.engine_version, "v0.0.74");
    assert!(report.launcher_downloaded);
    assert!(report.engine_downloaded);
    assert!(report.engine_files.contains(&"scummvm".to_owned()));
    assert!(report
        .engine_files
        .iter()
        .all(|rel| !rel.starts_with("saves/") && !rel.starts_with("hd/")));
    assert!(events.iter().any(|(phase, _, _)| phase == "download"));
    assert!(events.iter().any(|(phase, _, _)| phase == "done"));

    let doc = state::read_state(&state_path).unwrap().expect("state");
    assert_eq!(doc.launcher_version, "0.1.0");
    assert_eq!(doc.engine_version, "v0.0.74");
    assert_eq!(doc.hd_version, "1.0.11");
    assert_eq!(doc.hd_path.as_deref(), Some("/games/comi/hd"));
    assert_eq!(doc.components, vec!["engine", "hd-express"]);
    assert_eq!(doc.patches, vec!["1.0.11"]);
    assert_ne!(fs::read(&state_path).unwrap(), state_before);

    assert_eq!(fs::read(&launcher).unwrap(), launcher_bytes);
    assert_eq!(fs::read(engine_dir.join("scummvm")).unwrap(), old_engine_script());
    assert_eq!(
        fs::read(engine_dir.join("engine.txt")).unwrap(),
        b"old-engine-package"
    );
    assert_eq!(preserved_hashes(&engine_dir), before);
    assert!(!updater::rollback_staging_dir(&install).exists());

    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let mode = fs::metadata(&launcher).unwrap().permissions().mode();
        assert!(mode & 0o111 != 0, "rolled back launcher must be executable");
        let output = Command::new(&launcher).output().expect("run old launcher");
        assert!(output.status.success());
        assert!(String::from_utf8_lossy(&output.stdout).contains("OLD-LAUNCHER"));
        let engine_mode = fs::metadata(engine_dir.join("scummvm"))
            .unwrap()
            .permissions()
            .mode();
        assert!(engine_mode & 0o111 != 0, "rolled back engine must be executable");
        let output = Command::new(engine_dir.join("scummvm"))
            .output()
            .expect("run old engine");
        assert!(output.status.success());
        assert!(String::from_utf8_lossy(&output.stdout).contains("OLD-ENGINE"));
    }
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn already_current_version_is_not_downloaded() {
    let root = temp_root("current");
    let (install, engine_dir, launcher, state_path) = write_current_install(&root);
    let launcher_bytes = current_launcher_bytes();
    let engine_bytes = build_zip(&[("scummvm", b"#!/bin/sh\necho current\n")]);
    let manifest_json = release_json(
        "0.1.1",
        "v0.0.75",
        "https://example.invalid/launcher-current",
        &launcher_bytes,
        "https://example.invalid/engine-current.zip",
        &engine_bytes,
    );
    let mut req = request(&install, &launcher, &engine_dir, &state_path, &manifest_json);
    req.target_tag = "v0.1.1".to_owned();
    let state_before = fs::read(&state_path).unwrap();
    let launcher_before = fs::read(&launcher).unwrap();
    let engine_before = fs::read(engine_dir.join("scummvm")).unwrap();
    let mut calls = 0usize;
    let mut fetch = |_: &str, _: &Path, _: u64, _: &str| -> Result<(), String> {
        calls += 1;
        Err("already current must not download".to_owned())
    };
    let err = updater::rollback_with(&req, &mut fetch, &mut |_, _, _| {})
        .expect_err("already current must fail");
    assert!(matches!(err, RollbackError::AlreadyCurrent { .. }), "{err}");
    assert_eq!(err.code(), "already_current");
    assert_eq!(calls, 0, "no asset may be loaded for the current version");
    assert_eq!(fs::read(&state_path).unwrap(), state_before);
    assert_eq!(fs::read(&launcher).unwrap(), launcher_before);
    assert_eq!(fs::read(engine_dir.join("scummvm")).unwrap(), engine_before);
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn missing_hash_rejects_before_download_and_keeps_state() {
    let root = temp_root("missing-hash");
    let (install, engine_dir, launcher, state_path) = write_current_install(&root);
    let before = preserved_hashes(&engine_dir);
    let state_before = fs::read(&state_path).unwrap();
    let launcher_before = fs::read(&launcher).unwrap();
    let engine_before = fs::read(engine_dir.join("scummvm")).unwrap();
    let manifest_json = old_release_json();
    let mut req = request(&install, &launcher, &engine_dir, &state_path, &manifest_json);
    req.manifest.launcher.assets.get_mut("linux-x64").unwrap().sha256.clear();
    let mut calls = 0usize;
    let mut fetch = |_: &str, _: &Path, _: u64, _: &str| -> Result<(), String> {
        calls += 1;
        Err("missing hash must not download".to_owned())
    };
    let err = updater::rollback_with(&req, &mut fetch, &mut |_, _, _| {})
        .expect_err("missing hash must fail");
    assert!(matches!(err, RollbackError::InvalidAsset { .. }), "{err}");
    assert_eq!(err.code(), "invalid_asset");
    assert_eq!(calls, 0);
    assert_eq!(fs::read(&state_path).unwrap(), state_before);
    assert_eq!(fs::read(&launcher).unwrap(), launcher_before);
    assert_eq!(fs::read(engine_dir.join("scummvm")).unwrap(), engine_before);
    assert_eq!(preserved_hashes(&engine_dir), before);
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn broken_package_and_hash_mismatch_fail_without_state_change() {
    let root = temp_root("broken");
    let (install, engine_dir, launcher, state_path) = write_current_install(&root);
    let before = preserved_hashes(&engine_dir);
    let state_before = fs::read(&state_path).unwrap();
    let launcher_before = fs::read(&launcher).unwrap();
    let engine_before = fs::read(engine_dir.join("scummvm")).unwrap();
    let manifest_json = old_release_json();

    // SHA-256 mismatch: the download does not match the manifest.
    let req = request(&install, &launcher, &engine_dir, &state_path, &manifest_json);
    let launcher_bytes = old_launcher_bytes();
    let wrong_engine = vec![b'x'; old_engine_zip().len()];
    let mut fetch = |url: &str, dest: &Path, _size: u64, _sha: &str| -> Result<(), String> {
        let bytes: &[u8] = if url == LAUNCHER_URL_V1 {
            &launcher_bytes
        } else {
            &wrong_engine
        };
        if let Some(parent) = dest.parent() {
            fs::create_dir_all(parent).map_err(|e| e.to_string())?;
        }
        fs::write(dest, bytes).map_err(|e| e.to_string())
    };
    let err = updater::rollback_with(&req, &mut fetch, &mut |_, _, _| {})
        .expect_err("hash mismatch must fail");
    assert!(matches!(err, RollbackError::HashMismatch { .. }), "{err}");
    assert_eq!(err.code(), "hash_mismatch");
    assert_eq!(fs::read(&state_path).unwrap(), state_before);
    assert_eq!(fs::read(&launcher).unwrap(), launcher_before);
    assert_eq!(fs::read(engine_dir.join("scummvm")).unwrap(), engine_before);
    assert_eq!(preserved_hashes(&engine_dir), before);
    assert!(!updater::rollback_staging_dir(&install).exists());

    // Corrupt zip whose hash matches the manifest: extraction must fail
    // before any installed file or the state is touched.
    let corrupt_engine = b"not a zip archive at all".to_vec();
    let corrupt_manifest = release_json(
        "0.1.0",
        "v0.0.74",
        LAUNCHER_URL_V1,
        &launcher_bytes,
        ENGINE_URL_V1,
        &corrupt_engine,
    );
    let req = request(
        &install,
        &launcher,
        &engine_dir,
        &state_path,
        &corrupt_manifest,
    );
    let mut fetch = |url: &str, dest: &Path, _size: u64, _sha: &str| -> Result<(), String> {
        let bytes: &[u8] = if url == LAUNCHER_URL_V1 {
            &launcher_bytes
        } else {
            &corrupt_engine
        };
        if let Some(parent) = dest.parent() {
            fs::create_dir_all(parent).map_err(|e| e.to_string())?;
        }
        fs::write(dest, bytes).map_err(|e| e.to_string())
    };
    let err = updater::rollback_with(&req, &mut fetch, &mut |_, _, _| {})
        .expect_err("corrupt package must fail");
    assert!(matches!(err, RollbackError::InvalidPackage { .. }), "{err}");
    assert_eq!(err.code(), "invalid_package");
    assert_eq!(fs::read(&state_path).unwrap(), state_before);
    assert_eq!(fs::read(&launcher).unwrap(), launcher_before);
    assert_eq!(fs::read(engine_dir.join("scummvm")).unwrap(), engine_before);
    assert_eq!(preserved_hashes(&engine_dir), before);
    assert!(!updater::rollback_staging_dir(&install).exists());
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn earlier_stable_releases_are_listed_with_asset_states() {
    let launcher = old_launcher_bytes();
    let engine = old_engine_zip();
    let previous = old_release_json();
    let current = release_json(
        "0.1.1",
        "v0.0.75",
        "https://example.invalid/launcher-current",
        &launcher,
        "https://example.invalid/engine-current.zip",
        &engine,
    );
    let windows_only = r#"{
        "schema": 1,
        "build": {"official_build": true},
        "launcher": {"version": "0.0.9", "assets": {"windows-x64": {
            "url": "https://example.invalid/launcher-win",
            "size": 10,
            "sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        }}},
        "engines": [{"version": "v0.0.73", "assets": {"windows-x64": {
            "url": "https://example.invalid/engine-win.zip",
            "size": 10,
            "sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        }}}]
    }"#;
    let api = format!(
        r#"[
            {{"tag_name": "v0.1.1", "draft": false, "prerelease": false, "assets": [
                {{"name": "release.json", "browser_download_url": "https://github.example/example/repo/releases/download/v0.1.1/release.json"}}
            ]}},
            {{"tag_name": "v0.2.0-beta.1", "draft": false, "prerelease": true, "assets": []}},
            {{"tag_name": "v0.1.0", "draft": false, "prerelease": false, "assets": [
                {{"name": "release.json", "browser_download_url": "https://github.example/example/repo/releases/download/v0.1.0/release.json"}}
            ]}},
            {{"tag_name": "v0.0.9", "draft": false, "prerelease": false, "assets": [
                {{"name": "release.json", "browser_download_url": "https://github.example/example/repo/releases/download/v0.0.9/release.json"}}
            ]}}
        ]"#
    );
    let mut transport = FakeTransport::default()
        .route(API_URL, api.into_bytes())
        .route(
            "https://github.example/example/repo/releases/download/v0.1.1/release.json",
            current.into_bytes(),
        )
        .route(
            "https://github.example/example/repo/releases/download/v0.1.0/release.json",
            previous.into_bytes(),
        )
        .route(
            "https://github.example/example/repo/releases/download/v0.0.9/release.json",
            windows_only.as_bytes().to_vec(),
        );
    let mut options = CheckOptions::new(
        Platform::parse("linux-x64").unwrap(),
        updater::Channel::Stable,
        "0.1.1",
    );
    options.repo = "example/repo".to_owned();
    options.github_base = "https://github.example".to_owned();
    options.api_base = "https://api.github.example".to_owned();
    options.installed_engine = Some("v0.0.75".to_owned());
    let rows = updater::list_rollback_releases_with(&mut transport, &options)
        .expect("list rollback releases");
    assert_eq!(rows.len(), 3, "prerelease must be hidden: {rows:?}");
    assert_eq!(rows[0].tag, "v0.1.1");
    assert!(rows[0].installed);
    assert!(!rows[0].selectable());
    assert!(rows[0]
        .status_labels()
        .iter()
        .any(|label| label == "installiert"));

    let old = rows.iter().find(|row| row.tag == "v0.1.0").unwrap();
    assert!(!old.installed);
    assert!(old.older_than_installed);
    assert!(old.official_build);
    assert!(old.selectable());
    assert_eq!(old.launcher_version, "0.1.0");
    assert_eq!(old.engine_version.as_deref(), Some("v0.0.74"));
    assert!(old.launcher_asset.is_ok());
    assert!(old.engine_asset.is_ok());

    let missing = rows.iter().find(|row| row.tag == "v0.0.9").unwrap();
    assert!(!missing.selectable());
    assert!(matches!(
        missing.launcher_asset,
        Err(updater::UpdateError::MissingPlatformAsset { .. })
    ));
    assert!(missing
        .unavailable_reason()
        .unwrap()
        .contains("missing platform asset"));
    assert_eq!(
        transport.requests[0], API_URL,
        "requests: {:?}",
        transport.requests
    );
}

#[test]
fn update_page_exposes_rollback_states_in_tree() {
    let binary = env!("CARGO_BIN_EXE_comi-hd-launcher");
    let cases = [
        ("empty", "rollback-empty"),
        ("running", "rollback-running"),
        ("error", "rollback-error"),
        ("success", "rollback-result"),
        ("disabled", "rollback-disabled"),
    ];
    for (state_name, expected_key) in cases {
        let output = Command::new(binary)
            .args(["--dump-tree", "--page", "update", "--state", state_name])
            .output()
            .expect("run dump-tree update");
        assert!(
            output.status.success(),
            "update dump-tree {state_name} failed: {}",
            String::from_utf8_lossy(&output.stderr)
        );
        let tree = String::from_utf8_lossy(&output.stdout);
        for key in [
            "rollback-button",
            "rollback-card",
            "rollback-list-title",
            "rollback-row-0",
            "rollback-status-available",
            "rollback-status-missing-asset",
            "rollback-status-missing-hash",
            "rollback-status-installed",
            expected_key,
        ] {
            assert!(
                tree.contains(key),
                "update tree ({state_name}) missing {key}: {tree}"
            );
        }
    }
}
