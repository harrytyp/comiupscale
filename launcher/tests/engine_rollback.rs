use std::collections::BTreeMap;
use std::fs;
use std::io::{BufRead, BufReader, Write};
use std::net::{TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::sync::mpsc;
use std::thread;

use comi_hd_launcher::services::download::sha256_file;
use comi_hd_launcher::services::engine_versions::{
    self, EngineCatalog, EngineFile, EngineSwitchReport, EngineSwitchRequest,
};
use comi_hd_launcher::services::manifest::Asset;
use comi_hd_launcher::services::patch::sha256_hex;
use comi_hd_launcher::services::state::{self, StateDoc};

const V1_BIN: &[u8] = b"comi-hd-engine-v1\n";
const V2_BIN: &[u8] = b"comi-hd-engine-v2\n";
const DLL: &[u8] = b"SDL2.dll-unchanged\n";
const START: &[u8] = b"#!/bin/sh\nexec ./comi-hd \"$@\"\n";
const LOCKED_EXTRA: &[u8] = b"locked-extra-v2\n";

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-engine-rollback-it-{tag}-{}",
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
    routes.insert("/files/v2/locked-extra".to_owned(), LOCKED_EXTRA.to_vec());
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
    base: String,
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

    fn switch_with(
        &self,
        catalog: &EngineCatalog,
        version: &str,
    ) -> Result<EngineSwitchReport, String> {
        let req = self.request(version);
        engine_versions::switch_engine(&req, catalog, &mut |_, _, _| {})
    }

    fn switch(&self, version: &str) -> Result<EngineSwitchReport, String> {
        self.switch_with(&self.catalog, version)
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
        base,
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
fn roundtrip_reuses_cache_and_downloads_only_missing_files() {
    let fx = fixture("roundtrip");
    let report = fx.switch("v0.0.1").expect("install v1");
    assert_eq!(report.downloaded_files.len(), 3);
    assert_eq!(report.download_bytes, (V1_BIN.len() + DLL.len() + START.len()) as u64);
    let first_requests = drain(&fx.requests);
    assert_eq!(first_requests.len(), 3);

    let report = fx.switch("v0.0.2").expect("switch to v2");
    let requests = drain(&fx.requests);
    assert_eq!(requests, vec!["/files/v2/comi-hd"], "v1->v2 fetched {requests:?}");
    assert_eq!(report.downloaded_files, vec!["comi-hd"]);
    assert_eq!(report.download_bytes, V2_BIN.len() as u64);
    assert_eq!(report.total_bytes, (V2_BIN.len() + DLL.len() + START.len()) as u64);
    assert!(!report.downloaded_files.contains(&"SDL2.dll".to_owned()));
    assert!(!report.downloaded_files.contains(&"start.sh".to_owned()));
    assert!(report.installed_files.contains(&"SDL2.dll".to_owned()));
    assert!(report.installed_files.contains(&"start.sh".to_owned()));
    assert!(report.cached_files.is_empty());

    let report = fx.switch("v0.0.1").expect("rollback to v1 from cache");
    let requests = drain(&fx.requests);
    assert!(requests.is_empty(), "v2->v1 fetched {requests:?}");
    assert!(report.downloaded_files.is_empty());
    assert_eq!(report.download_bytes, 0);
    assert_eq!(report.cached_files, vec!["comi-hd"]);
    assert!(report.installed_files.contains(&"SDL2.dll".to_owned()));
    assert!(report.installed_files.contains(&"start.sh".to_owned()));
    assert_eq!(fs::read(fx.engine_dir.join("comi-hd")).unwrap(), V1_BIN);

    let report = fx.switch("v0.0.2").expect("second switch to v2");
    let requests = drain(&fx.requests);
    assert!(requests.is_empty(), "second v1->v2 fetched {requests:?}");
    assert!(report.downloaded_files.is_empty());
    assert_eq!(report.download_bytes, 0);
    assert_eq!(report.cached_files, vec!["comi-hd"]);
    assert_eq!(fs::read(fx.engine_dir.join("comi-hd")).unwrap(), V2_BIN);
    assert_eq!(report.downloaded_files.len(), 0, "unchanged files need 0 downloads");
    let _ = fs::remove_dir_all(&fx.root);
}

#[test]
fn hd_files_stay_byte_identical_and_never_requested() {
    let fx = fixture("hd");
    fx.switch("v0.0.1").expect("install v1");
    let _ = drain(&fx.requests);
    write_preserved(&fx.engine_dir);
    let before = preserved_hashes(&fx.engine_dir);

    let _ = fx.switch("v0.0.2").expect("switch v2");
    let requests = drain(&fx.requests);
    assert_no_hd_requests(&requests);
    assert_eq!(preserved_hashes(&fx.engine_dir), before);

    let _ = fx.switch("v0.0.1").expect("rollback v1");
    let requests = drain(&fx.requests);
    assert_no_hd_requests(&requests);
    assert_eq!(preserved_hashes(&fx.engine_dir), before);

    let _ = fx.switch("v0.0.2").expect("switch v2 again");
    let requests = drain(&fx.requests);
    assert_no_hd_requests(&requests);
    assert_eq!(preserved_hashes(&fx.engine_dir), before);

    assert_eq!(fs::read(fx.engine_dir.join("hd/hd.json")).unwrap(), b"{\"version\":\"1.0.11\"}");
    assert_eq!(fs::read(fx.engine_dir.join("hd/audio/voice.wav")).unwrap(), b"audio-bytes");
    assert_eq!(fs::read(fx.engine_dir.join("hd/videos/intro.mp4")).unwrap(), b"video-bytes");
    assert_eq!(fs::read(fx.engine_dir.join("saves/slot1.sav")).unwrap(), b"savegame-bytes");
    assert_eq!(fs::read(fx.engine_dir.join("scummvm.ini")).unwrap(), b"[comi]\npath=/games/comi\nhd_enabled=true\n");
    assert_eq!(fs::read(fx.engine_dir.join("custom/notes.txt")).unwrap(), b"unknown-file-bytes");
    let _ = fs::remove_dir_all(&fx.root);
}

#[cfg(unix)]
fn set_dir_mode(path: &Path, mode: u32) {
    use std::os::unix::fs::PermissionsExt;
    fs::set_permissions(path, fs::Permissions::from_mode(mode)).unwrap();
}

#[test]
fn locked_file_fails_and_restores_previous_files_byte_identical() {
    let fx = fixture("locked");
    fx.switch("v0.0.1").expect("install v1");
    let _ = drain(&fx.requests);
    write_preserved(&fx.engine_dir);
    let before_preserved = preserved_hashes(&fx.engine_dir);
    let before_tree = tree_hashes(&fx.engine_dir);
    let state_before = fs::read(&fx.state_path).unwrap();

    let mut catalog = fx.catalog.clone();
    let v2 = catalog
        .releases
        .iter_mut()
        .find(|r| r.version == "v0.0.2")
        .expect("v2");
    let url = format!("{}/files/v2/locked-extra", fx.base);
    let extra = EngineFile {
        path: "locked/extra.bin".to_owned(),
        asset: Asset {
            url,
            size: LOCKED_EXTRA.len() as u64,
            sha256: sha256_hex(LOCKED_EXTRA),
        },
    };
    v2.assets.get_mut("linux").unwrap().files.push(extra);

    let locked_dir = fx.engine_dir.join("locked");
    fs::create_dir_all(&locked_dir).unwrap();
    set_dir_mode(&locked_dir, 0o555);

    let err = fx
        .switch_with(&catalog, "v0.0.2")
        .expect_err("locked target must fail");
    assert!(
        err.contains("cannot write") || err.contains("Permission denied") || err.contains("engine file"),
        "{err}"
    );
    set_dir_mode(&locked_dir, 0o755);
    let _ = fs::remove_dir_all(&locked_dir);

    assert_eq!(fs::read(fx.engine_dir.join("comi-hd")).unwrap(), V1_BIN);
    assert_eq!(tree_hashes(&fx.engine_dir), before_tree);
    assert_eq!(preserved_hashes(&fx.engine_dir), before_preserved);
    assert_eq!(fs::read(&fx.state_path).unwrap(), state_before);
    let doc = state::read_state(&fx.state_path).unwrap().unwrap();
    assert_eq!(doc.engine_version, "v0.0.1");
    assert_eq!(doc.engine_file_hashes.get("comi-hd").map(String::as_str), Some(sha256_hex(V1_BIN).as_str()));

    let requests = drain(&fx.requests);
    assert!(requests.iter().any(|p| p == "/files/v2/comi-hd"), "requests: {requests:?}");
    assert!(requests.iter().any(|p| p == "/files/v2/locked-extra"), "requests: {requests:?}");
    assert_no_hd_requests(&requests);
    let _ = fs::remove_dir_all(&fx.root);
}

#[test]
fn state_records_engine_version_and_installed_file_hashes() {
    let fx = fixture("state");
    fx.switch("v0.0.1").expect("install v1");
    let doc = state::read_state(&fx.state_path).unwrap().unwrap();
    assert_eq!(doc.engine_version, "v0.0.1");
    assert_eq!(doc.engine_file_hashes.len(), 3);
    assert_eq!(
        doc.engine_file_hashes.get("comi-hd").map(String::as_str),
        Some(sha256_hex(V1_BIN).as_str())
    );
    assert_eq!(
        doc.engine_file_hashes.get("SDL2.dll").map(String::as_str),
        Some(sha256_hex(DLL).as_str())
    );
    assert_eq!(
        doc.engine_file_hashes.get("start.sh").map(String::as_str),
        Some(sha256_hex(START).as_str())
    );
    for (path, hash) in &doc.engine_file_hashes {
        assert_eq!(
            sha256_file(&fx.engine_dir.join(path)).unwrap(),
            *hash,
            "state hash for {path} differs from installed file"
        );
    }
    let raw = fs::read_to_string(&fx.state_path).unwrap();
    assert!(raw.contains("\"engine_file_hashes\""), "{raw}");

    fx.switch("v0.0.2").expect("switch v2");
    let doc = state::read_state(&fx.state_path).unwrap().unwrap();
    assert_eq!(doc.engine_version, "v0.0.2");
    assert_eq!(doc.engine_file_hashes.len(), 3);
    assert_eq!(
        doc.engine_file_hashes.get("comi-hd").map(String::as_str),
        Some(sha256_hex(V2_BIN).as_str())
    );
    assert_eq!(
        doc.engine_file_hashes.get("SDL2.dll").map(String::as_str),
        Some(sha256_hex(DLL).as_str())
    );
    assert_eq!(
        doc.engine_file_hashes.get("start.sh").map(String::as_str),
        Some(sha256_hex(START).as_str())
    );
    for (path, hash) in &doc.engine_file_hashes {
        assert_eq!(sha256_file(&fx.engine_dir.join(path)).unwrap(), *hash);
    }
    let _ = fs::remove_dir_all(&fx.root);
}
