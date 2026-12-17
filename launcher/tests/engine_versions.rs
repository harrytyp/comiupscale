use std::collections::BTreeMap;
use std::fs;
use std::io::{BufRead, BufReader, Write};
use std::net::{TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::sync::mpsc;
use std::thread;

use comi_hd_launcher::services::download::sha256_file;
use comi_hd_launcher::services::engine_versions::{
    self, CacheMode, EngineCatalog, EngineSwitchRequest, FileSource,
};
use comi_hd_launcher::services::state::{self, StateDoc};

const V1_BIN: &[u8] = b"comi-hd-engine-v1\n";
const V2_BIN: &[u8] = b"comi-hd-engine-v2\n";
const DLL: &[u8] = b"SDL2.dll-unchanged\n";
const START: &[u8] = b"#!/bin/sh\nexec ./comi-hd \"$@\"\n";

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-engine-versions-it-{tag}-{}",
        std::process::id()
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).unwrap();
    dir
}

fn data_dir() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("..")
        .join("tests")
        .join("data")
}

fn fixture_text(name: &str, base: &str) -> String {
    fs::read_to_string(data_dir().join(name))
        .unwrap_or_else(|e| panic!("fixture {name}: {e}"))
        .replace("__BASE__", base)
}

fn routes() -> BTreeMap<String, Vec<u8>> {
    let mut routes = BTreeMap::new();
    routes.insert("/files/v1/comi-hd".to_owned(), V1_BIN.to_vec());
    routes.insert("/files/v1/SDL2.dll".to_owned(), DLL.to_vec());
    routes.insert("/files/v1/start.sh".to_owned(), START.to_vec());
    routes.insert("/files/v2/comi-hd".to_owned(), V2_BIN.to_vec());
    routes.insert("/files/v2/SDL2.dll".to_owned(), DLL.to_vec());
    routes.insert("/files/v2/start.sh".to_owned(), START.to_vec());
    routes.insert("/files/v3/comi-hd.exe".to_owned(), b"x".to_vec());
    routes
}

fn read_request(stream: &mut TcpStream) -> String {
    let mut reader = BufReader::new(stream.try_clone().expect("clone"));
    let mut text = String::new();
    let mut line = String::new();
    while reader.read_line(&mut line).unwrap_or(0) > 0 {
        text.push_str(&line);
        if line == "\r\n" {
            break;
        }
        line.clear();
    }
    text
}

fn start_server(
    routes: BTreeMap<String, Vec<u8>>,
) -> (String, mpsc::Receiver<String>, thread::JoinHandle<()>) {
    let listener = TcpListener::bind("127.0.0.1:0").expect("bind");
    let base = format!("http://{}", listener.local_addr().unwrap());
    let (tx, rx) = mpsc::channel();
    let handle = thread::spawn(move || {
        for _ in 0..128 {
            let Ok((mut stream, _)) = listener.accept() else {
                break;
            };
            let request = read_request(&mut stream);
            let path = request
                .lines()
                .next()
                .and_then(|line| line.split_whitespace().nth(1))
                .unwrap_or("/")
                .to_owned();
            let _ = tx.send(path.clone());
            let (status, reason, body) = match routes.get(&path) {
                Some(body) => (200u16, "OK", body.clone()),
                None => (404u16, "Not Found", b"not found".to_vec()),
            };
            let head = format!(
                "HTTP/1.1 {status} {reason}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
                body.len()
            );
            let _ = stream.write_all(head.as_bytes());
            let _ = stream.write_all(&body);
            let _ = stream.flush();
        }
    });
    (base, rx, handle)
}

fn drain(receiver: &mpsc::Receiver<String>) -> Vec<String> {
    let mut out = Vec::new();
    while let Ok(path) = receiver.try_recv() {
        out.push(path);
    }
    out
}

struct Fixture {
    root: PathBuf,
    engine_dir: PathBuf,
    cache_dir: PathBuf,
    state_path: PathBuf,
    catalog: EngineCatalog,
    requests: mpsc::Receiver<String>,
    _handle: thread::JoinHandle<()>,
}

impl Fixture {
    fn request(&self, version: &str) -> EngineSwitchRequest {
        EngineSwitchRequest {
            engine_dir: self.engine_dir.clone(),
            cache_dir: self.cache_dir.clone(),
            state_path: self.state_path.clone(),
            target_version: version.to_owned(),
            platform: "linux".to_owned(),
        }
    }

    fn switch(&self, version: &str) -> Result<engine_versions::EngineSwitchReport, String> {
        let req = self.request(version);
        engine_versions::switch_engine(&req, &self.catalog, &mut |_, _, _| {})
    }
}

fn fixture(tag: &str) -> Fixture {
    let root = temp_dir(tag);
    let engine_dir = root.join("install");
    let cache_dir = root.join("cache");
    let state_path = engine_dir.join("comi-hd-state.json");
    let (base, requests, handle) = start_server(routes());
    let text = fixture_text("engine_versions_fixture.json", &base);
    let catalog = engine_versions::parse_catalog(&text).expect("fixture catalog");
    fs::create_dir_all(&engine_dir).unwrap();
    let doc = StateDoc {
        schema: state::SCHEMA,
        launcher_version: "0.1.0".to_owned(),
        engine_version: String::new(),
        engine_file_hashes: BTreeMap::new(),
        hd_version: "1.0.11".to_owned(),
        hd_path: Some(engine_dir.join("hd").to_string_lossy().into_owned()),
        components: vec!["backgrounds".to_owned()],
        patches: Vec::new(),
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
    Fixture {
        root,
        engine_dir,
        cache_dir,
        state_path,
        catalog,
        requests,
        _handle: handle,
    }
}

fn tree_hashes(root: &Path) -> BTreeMap<String, String> {
    fn walk(root: &Path, dir: &Path, out: &mut BTreeMap<String, String>) {
        let Ok(entries) = fs::read_dir(dir) else {
            return;
        };
        for entry in entries.flatten() {
            let path = entry.path();
            let meta = fs::symlink_metadata(&path).unwrap();
            if meta.is_dir() {
                walk(root, &path, out);
            } else if meta.is_file() {
                let rel = path
                    .strip_prefix(root)
                    .unwrap()
                    .to_string_lossy()
                    .replace('\\', "/");
                out.insert(rel, sha256_file(&path).unwrap());
            }
        }
    }
    let mut out = BTreeMap::new();
    walk(root, root, &mut out);
    out
}

fn write_preserved(engine_dir: &Path) {
    fs::create_dir_all(engine_dir.join("hd/audio")).unwrap();
    fs::create_dir_all(engine_dir.join("hd/videos")).unwrap();
    fs::create_dir_all(engine_dir.join("hd/backgrounds")).unwrap();
    fs::create_dir_all(engine_dir.join("saves")).unwrap();
    fs::create_dir_all(engine_dir.join("custom")).unwrap();
    fs::write(
        engine_dir.join("scummvm.ini"),
        b"[comi]\npath=/games/comi\nhd_enabled=true\n",
    )
    .unwrap();
    fs::write(engine_dir.join("saves/slot1.sav"), b"savegame-bytes").unwrap();
    fs::write(engine_dir.join("hd/audio/voice.wav"), b"audio-bytes").unwrap();
    fs::write(engine_dir.join("hd/videos/intro.mp4"), b"video-bytes").unwrap();
    fs::write(engine_dir.join("hd/backgrounds/room1.png"), b"hd-package-bytes").unwrap();
    fs::write(engine_dir.join("hd/hd.json"), b"{\"version\":\"1.0.11\"}").unwrap();
    fs::write(engine_dir.join("custom/notes.txt"), b"unknown-file-bytes").unwrap();
}

fn preserved_hashes(engine_dir: &Path) -> BTreeMap<String, String> {
    let names = [
        "scummvm.ini",
        "saves/slot1.sav",
        "hd/audio/voice.wav",
        "hd/videos/intro.mp4",
        "hd/backgrounds/room1.png",
        "hd/hd.json",
        "custom/notes.txt",
    ];
    names
        .iter()
        .map(|rel| {
            (
                (*rel).to_owned(),
                sha256_file(&engine_dir.join(rel)).unwrap(),
            )
        })
        .collect()
}

fn assert_no_hd_requests(requests: &[String]) {
    for path in requests {
        let lower = path.to_ascii_lowercase();
        assert!(
            !lower.contains("hd_assets_") && !lower.contains("/hd/") && !lower.contains("hd_patch"),
            "unexpected HD request: {path}"
        );
    }
}

#[test]
fn catalog_loads_all_versions_offline_cache_errors_and_marks() {
    let root = temp_dir("catalog");
    let (base, requests, _handle) = start_server(routes());
    let text = fixture_text("engine_versions_fixture.json", &base);
    let catalog = engine_versions::parse_catalog(&text).expect("catalog");
    assert_eq!(catalog.releases.len(), 3);
    let rows = engine_versions::release_rows(
        &catalog,
        "linux",
        Some("v0.0.1"),
        Some("v0.0.2"),
    );
    assert_eq!(rows.len(), 3);
    for version in ["v0.0.1", "v0.0.2", "v0.0.3"] {
        let row = rows
            .iter()
            .find(|r| r.release.version == version)
            .unwrap_or_else(|| panic!("missing {version}"));
        assert!(!row.release.date.is_empty());
        assert!(row.release.notes_url.starts_with("https://"));
    }
    assert!(rows.iter().any(|r| r.installed && r.release.version == "v0.0.1"));
    assert!(rows.iter().any(|r| r.selected && r.release.version == "v0.0.2"));
    let unavailable = rows
        .iter()
        .find(|r| r.release.version == "v0.0.3")
        .expect("v0.0.3 visible");
    assert!(!unavailable.selectable);
    assert!(unavailable.status_labels().contains(&"nicht auswählbar"));
    assert!(rows
        .iter()
        .find(|r| r.release.version == "v0.0.2")
        .unwrap()
        .selectable);

    let m1 = engine_versions::parse_file_manifest(&fixture_text(
        "engine_manifest_v1.json",
        &base,
    ))
    .expect("manifest v1");
    let m2 = engine_versions::parse_file_manifest(&fixture_text(
        "engine_manifest_v2.json",
        &base,
    ))
    .expect("manifest v2");
    assert_eq!(m1.files.len(), 3);
    assert_eq!(m2.files.len(), 3);
    assert!(m1.files.iter().any(|f| f.path == "comi-hd"));
    assert!(m1.files.iter().any(|f| f.path == "SDL2.dll"));
    assert!(m1.files.iter().any(|f| f.path == "start.sh"));
    for (version, manifest) in [("v0.0.1", &m1), ("v0.0.2", &m2)] {
        let release = catalog.release(version).unwrap();
        let asset = release.asset("linux").unwrap();
        assert_eq!(asset.files.len(), manifest.files.len());
        for (a, b) in asset.files.iter().zip(manifest.files.iter()) {
            assert_eq!(a.path, b.path);
            assert_eq!(a.asset.sha256, b.asset.sha256);
        }
    }

    let cache = root.join("cache");
    let source = "https://example.invalid/engine_versions.json";
    let mut calls = 0usize;
    let loaded = engine_versions::load_catalog_cached(
        source,
        &cache,
        &mut |_| {
            calls += 1;
            Ok(text.clone())
        },
        CacheMode::PreferCache,
    )
    .expect("fetch catalog");
    assert_eq!(calls, 1);
    assert!(!loaded.from_cache);
    assert!(engine_versions::cache_file(&cache).is_file());
    let hit = engine_versions::load_catalog_cached(
        source,
        &cache,
        &mut |_| {
            calls += 1;
            Err("network unavailable".to_owned())
        },
        CacheMode::PreferCache,
    )
    .expect("cache hit");
    assert!(hit.from_cache);
    assert_eq!(calls, 1, "cache hit must avoid fetch");
    let offline = engine_versions::load_catalog_cached(
        source,
        &cache,
        &mut |_| panic!("offline must not fetch"),
        CacheMode::Offline,
    )
    .expect("offline catalog");
    assert_eq!(offline.catalog.releases.len(), 3);

    let missing = root.join("missing.json");
    assert!(engine_versions::load_catalog_file(&missing)
        .unwrap_err()
        .contains("cannot read"));
    let broken = root.join("broken.json");
    fs::write(&broken, "{broken").unwrap();
    assert!(engine_versions::load_catalog_file(&broken)
        .unwrap_err()
        .contains("engine_versions.json"));
    let wrong_schema = root.join("schema.json");
    fs::write(&wrong_schema, r#"{"schema":2,"releases":[]}"#).unwrap();
    assert!(engine_versions::load_catalog_file(&wrong_schema)
        .unwrap_err()
        .contains("schema"));
    let err = engine_versions::plan_update(
        catalog.release("v0.0.3").unwrap(),
        "linux",
        &root,
        &cache,
    )
    .unwrap_err();
    assert!(err.contains("not selectable"), "{err}");
    let _ = drain(&requests);
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn update_v1_to_v2_downloads_only_changed_binary_and_never_hd() {
    let fx = fixture("update");
    let report = fx.switch("v0.0.1").expect("fresh v1");
    let requests = drain(&fx.requests);
    assert_eq!(
        requests,
        vec![
            "/files/v1/comi-hd",
            "/files/v1/SDL2.dll",
            "/files/v1/start.sh"
        ]
    );
    assert_eq!(report.downloaded_files.len(), 3);
    assert_eq!(report.version, "v0.0.1");
    assert_eq!(
        state::read_state(&fx.state_path).unwrap().unwrap().engine_version,
        "v0.0.1"
    );
    assert_eq!(fs::read(fx.engine_dir.join("comi-hd")).unwrap(), V1_BIN);

    write_preserved(&fx.engine_dir);
    let before = preserved_hashes(&fx.engine_dir);

    let target = fx.catalog.release("v0.0.2").unwrap();
    let plan = engine_versions::plan_update(
        target,
        "linux",
        &fx.engine_dir,
        &fx.cache_dir,
    )
    .expect("plan");
    assert_eq!(plan.downloads(), 1);
    assert_eq!(plan.download_bytes, V2_BIN.len() as u64);
    let comi = plan.files.iter().find(|f| f.path == "comi-hd").unwrap();
    assert_eq!(comi.source, FileSource::Download);
    let dll = plan.files.iter().find(|f| f.path == "SDL2.dll").unwrap();
    assert_eq!(dll.source, FileSource::Installed);
    let start = plan.files.iter().find(|f| f.path == "start.sh").unwrap();
    assert_eq!(start.source, FileSource::Installed);

    let report = fx.switch("v0.0.2").expect("update v2");
    let requests = drain(&fx.requests);
    assert_eq!(requests, vec!["/files/v2/comi-hd"], "update fetched {requests:?}");
    assert_no_hd_requests(&requests);
    assert_eq!(report.previous_version.as_deref(), Some("v0.0.1"));
    assert_eq!(report.version, "v0.0.2");
    assert_eq!(report.downloaded_files, vec!["comi-hd"]);
    assert!(report.installed_files.contains(&"SDL2.dll".to_owned()));
    assert!(report.installed_files.contains(&"start.sh".to_owned()));
    assert!(report.cached_files.is_empty());
    assert_eq!(fs::read(fx.engine_dir.join("comi-hd")).unwrap(), V2_BIN);
    assert_eq!(fs::read(fx.engine_dir.join("SDL2.dll")).unwrap(), DLL);
    assert_eq!(fs::read(fx.engine_dir.join("start.sh")).unwrap(), START);
    assert_eq!(
        state::read_state(&fx.state_path).unwrap().unwrap().engine_version,
        "v0.0.2"
    );
    assert_eq!(preserved_hashes(&fx.engine_dir), before);

    let report = fx.switch("v0.0.2").expect("second run v2");
    let requests = drain(&fx.requests);
    assert!(requests.is_empty(), "second run fetched {requests:?}");
    assert!(report.downloaded_files.is_empty());
    assert_eq!(report.download_bytes, 0);
    assert_eq!(preserved_hashes(&fx.engine_dir), before);
    let _ = fs::remove_dir_all(&fx.root);
}

#[test]
fn switch_and_rollback_preserve_files_and_errors_restore_previous_state() {
    let fx = fixture("rollback");
    fx.switch("v0.0.1").expect("fresh v1");
    let _ = drain(&fx.requests);
    write_preserved(&fx.engine_dir);
    let before = preserved_hashes(&fx.engine_dir);

    fx.switch("v0.0.2").expect("switch v2");
    let _ = drain(&fx.requests);
    assert_eq!(fs::read(fx.engine_dir.join("comi-hd")).unwrap(), V2_BIN);
    assert_eq!(preserved_hashes(&fx.engine_dir), before);

    let report = fx.switch("v0.0.1").expect("rollback v1");
    let requests = drain(&fx.requests);
    assert!(requests.is_empty(), "rollback fetched {requests:?}");
    assert_no_hd_requests(&requests);
    assert_eq!(report.cached_files, vec!["comi-hd"]);
    assert_eq!(fs::read(fx.engine_dir.join("comi-hd")).unwrap(), V1_BIN);
    assert_eq!(fs::read(fx.engine_dir.join("SDL2.dll")).unwrap(), DLL);
    assert_eq!(fs::read(fx.engine_dir.join("start.sh")).unwrap(), START);
    assert_eq!(
        state::read_state(&fx.state_path).unwrap().unwrap().engine_version,
        "v0.0.1"
    );
    assert_eq!(preserved_hashes(&fx.engine_dir), before);

    let before_tree = tree_hashes(&fx.engine_dir);
    let state_before = fs::read(&fx.state_path).unwrap();

    let mut bad = fx.catalog.clone();
    let bad_version = bad.releases.iter_mut().find(|r| r.version == "v0.0.2").unwrap();
    let bad_asset = bad_version.assets.get_mut("linux").unwrap();
    bad_asset.files[0].asset.sha256 = "0".repeat(64);
    let req = fx.request("v0.0.2");
    let err = engine_versions::switch_engine(&req, &bad, &mut |_, _, _| {})
        .expect_err("wrong hash must fail");
    assert!(err.contains("sha256 mismatch") || err.contains("mismatch"), "{err}");
    assert_eq!(tree_hashes(&fx.engine_dir), before_tree);
    assert_eq!(fs::read(&fx.state_path).unwrap(), state_before);
    let _ = drain(&fx.requests);

    let v2 = fx.catalog.release("v0.0.2").unwrap();
    let file = &v2.asset("linux").unwrap().files[0];
    let cached_v2 = engine_versions::file_cache_path(&fx.cache_dir, &file.path, &file.asset);
    let _ = fs::remove_file(&cached_v2);
    let req = fx.request("v0.0.2");
    let mut fetch = |_: &str, _: &Path, _: u64, _: &str| -> Result<(), String> {
        Err("cancelled by user".to_owned())
    };
    let err = engine_versions::switch_engine_with(
        &req,
        &fx.catalog,
        &mut fetch,
        &mut |_, _, _| {},
    )
    .expect_err("cancel must fail");
    assert!(err.contains("cancelled"), "{err}");
    assert_eq!(tree_hashes(&fx.engine_dir), before_tree);
    assert_eq!(fs::read(&fx.state_path).unwrap(), state_before);

    let err = fx.switch("v0.0.3").expect_err("unselectable must fail");
    assert!(err.contains("not selectable"), "{err}");
    assert_eq!(tree_hashes(&fx.engine_dir), before_tree);
    assert_eq!(fs::read(&fx.state_path).unwrap(), state_before);
    assert_eq!(preserved_hashes(&fx.engine_dir), before);
    let _ = fs::remove_dir_all(&fx.root);
}
