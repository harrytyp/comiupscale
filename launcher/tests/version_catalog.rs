use std::collections::BTreeMap;
use std::fs;
use std::io::{BufRead, BufReader, Write};
use std::net::{TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::sync::mpsc;
use std::thread;

use comi_hd_launcher::services::catalog::{
    self, CacheMode, Catalog, SwitchRequest,
};
use comi_hd_launcher::services::download::sha256_file;
use comi_hd_launcher::services::patch;
use comi_hd_launcher::services::state;

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-version-catalog-{tag}-{}",
        std::process::id()
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).unwrap();
    dir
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

fn png_bytes(width: u32, height: u32) -> Vec<u8> {
    let mut out = Vec::new();
    out.extend_from_slice(&[0x89, b'P', b'N', b'G', 0x0d, 0x0a, 0x1a, 0x0a]);
    out.extend_from_slice(&13u32.to_be_bytes());
    out.extend_from_slice(b"IHDR");
    out.extend_from_slice(&width.to_be_bytes());
    out.extend_from_slice(&height.to_be_bytes());
    out.extend_from_slice(&[8, 6, 0, 0, 0]);
    out.extend_from_slice(&[0, 0, 0, 0]);
    out
}

fn patch_zip(files: &[(&str, &[u8])]) -> Vec<u8> {
    let mut entries: Vec<(&str, &[u8])> = files.to_vec();
    let sums = files
        .iter()
        .map(|(name, data)| format!("{}  {}\n", patch::sha256_hex(data), name))
        .collect::<String>();
    entries.push(("SHA256SUMS", sums.as_bytes()));
    build_zip(&entries)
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

fn recipe_entry_json(
    id: &str,
    kind: &str,
    patch_from: Option<&str>,
    filename: &str,
    url: &str,
    size: usize,
    sha256: &str,
) -> String {
    format!(
        r#"{{"id":"{id}","kind":"{kind}","patch_from":{},"filename":"{filename}","url":"{url}","size":{size},"sha256":"{sha256}"}}"#,
        patch_from
            .map(|s| format!("\"{s}\""))
            .unwrap_or_else(|| "null".to_owned())
    )
}

struct Fixture {
    root: PathBuf,
    target_dir: PathBuf,
    cache_dir: PathBuf,
    state_path: PathBuf,
    json: String,
    catalog: Catalog,
    requests: mpsc::Receiver<String>,
    _handle: thread::JoinHandle<()>,
}

impl Fixture {
    fn request(&self, version: &str, confirmed: bool) -> SwitchRequest {
        SwitchRequest {
            target_dir: self.target_dir.clone(),
            cache_dir: self.cache_dir.clone(),
            state_path: self.state_path.clone(),
            target_version: version.to_owned(),
            confirmed,
        }
    }

    fn switch(&self, version: &str, confirmed: bool) -> Result<catalog::SwitchReport, String> {
        let req = self.request(version, confirmed);
        catalog::switch_version(&req, &self.catalog, &mut |_, _, _| {})
    }
}

fn fixture(tag: &str) -> Fixture {
    let root = temp_dir(tag);
    let target_dir = root.join("install/hd");
    let cache_dir = root.join("cache");
    let state_path = root.join("install/comi-hd-state.json");

    let base_zip = build_zip(&[
        ("hd/backgrounds/0001_start.png", &png_bytes(1280, 960)),
        ("hd/objects/obj_1.png", &png_bytes(256, 192)),
        ("hd/note.txt", b"base-1.0.8\n"),
    ]);
    let patch9 = patch_zip(&[
        ("hd/backgrounds/0002_room.png", &png_bytes(1280, 960)),
        ("hd/note.txt", b"v1.0.9\n"),
    ]);
    let patch10 = patch_zip(&[
        ("hd/backgrounds/0003_room.png", &png_bytes(1280, 960)),
        ("hd/note.txt", b"v1.0.10\n"),
    ]);
    let patch11 = patch_zip(&[
        ("hd/backgrounds/0004_room.png", &png_bytes(1280, 960)),
        ("hd/note.txt", b"v1.0.11\n"),
    ]);
    let patch12 = patch_zip(&[
        ("hd/note.txt", b"v1.0.12\n"),
    ]);

    let mut routes = BTreeMap::new();
    routes.insert("/base-1.0.8.zip".to_owned(), base_zip.clone());
    routes.insert("/p9.zip".to_owned(), patch9.clone());
    routes.insert("/p10.zip".to_owned(), patch10.clone());
    routes.insert("/p11.zip".to_owned(), patch11.clone());
    routes.insert("/p12.zip".to_owned(), patch12.clone());
    let (base, requests, handle) = start_server(routes);

    let base_asset = recipe_entry_json(
        "base-1.0.8",
        "base",
        None,
        "base-1.0.8.zip",
        &format!("{base}/base-1.0.8.zip"),
        base_zip.len(),
        &patch::sha256_hex(&base_zip),
    );
    let p9_asset = recipe_entry_json(
        "patch-1.0.9",
        "patch",
        Some("1.0.8"),
        "p9.zip",
        &format!("{base}/p9.zip"),
        patch9.len(),
        &patch::sha256_hex(&patch9),
    );
    let p10_asset = recipe_entry_json(
        "patch-1.0.10",
        "patch",
        Some("1.0.9"),
        "p10.zip",
        &format!("{base}/p10.zip"),
        patch10.len(),
        &patch::sha256_hex(&patch10),
    );
    let p11_asset = recipe_entry_json(
        "patch-1.0.11",
        "patch",
        Some("1.0.10"),
        "p11.zip",
        &format!("{base}/p11.zip"),
        patch11.len(),
        &patch::sha256_hex(&patch11),
    );
    let p12_bad = recipe_entry_json(
        "patch-1.0.12",
        "patch",
        Some("1.0.11"),
        "p12.zip",
        &format!("{base}/p12.zip"),
        patch12.len(),
        &"0".repeat(64),
    );

    let version_json = |version: &str, date: &str, complete: bool, recipe: &[&str]| -> String {
        let tag = format!("hd_assets_v{version}");
        format!(
            r#"{{"version":"{version}","tag":"{tag}","date":"{date}","notes_url":"https://example.invalid/releases/{tag}","components":["backgrounds","objects","costumes"],"size":{},"complete":{complete},"recipe":[{}]}}"#,
            if complete { 1_000_000 } else { 500_000 },
            recipe.join(",")
        )
    };
    let versions = [
        version_json("1.0.8", "2026-10-07", true, &[&base_asset]),
        version_json("1.0.9", "2026-10-28", true, &[&base_asset, &p9_asset]),
        version_json(
            "1.0.10",
            "2026-11-18",
            true,
            &[&base_asset, &p9_asset, &p10_asset],
        ),
        version_json(
            "1.0.11",
            "2026-12-10",
            true,
            &[&base_asset, &p9_asset, &p10_asset, &p11_asset],
        ),
        version_json(
            "1.0.12",
            "2026-12-12",
            true,
            &[&base_asset, &p9_asset, &p10_asset, &p11_asset, &p12_bad],
        ),
        version_json("1.0.13", "2026-12-14", false, &[]),
    ];
    let json = format!(
        r#"{{"schema":1,"versions":[{}]}}"#,
        versions.join(",")
    );
    let catalog = catalog::parse_catalog(&json).expect("fixture catalog");

    Fixture {
        root,
        target_dir,
        cache_dir,
        state_path,
        json,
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

fn write_user_files(target: &Path) {
    fs::create_dir_all(target.join("audio")).unwrap();
    fs::create_dir_all(target.join("videos")).unwrap();
    fs::create_dir_all(target.join("custom")).unwrap();
    fs::write(target.join("audio/voice.wav"), b"user-audio-bytes").unwrap();
    fs::write(target.join("videos/intro.mp4"), b"user-video-bytes").unwrap();
    fs::write(target.join("custom/readme.txt"), b"unknown-file-bytes").unwrap();
}

#[test]
fn catalog_loads_all_versions_offline_cache_and_errors() {
    let fx = fixture("catalog");
    let cache_dir = fx.root.join("catalog-cache");
    let source = "https://example.invalid/hd_versions.json";
    let mut calls = 0usize;
    let loaded = catalog::load_catalog_cached(
        source,
        &cache_dir,
        &mut |_| {
            calls += 1;
            Ok(fx.json.clone())
        },
        CacheMode::PreferCache,
    )
    .expect("catalog fetch");
    assert_eq!(calls, 1);
    assert!(!loaded.from_cache);
    assert!(catalog::cache_file(&cache_dir).is_file());

    let hit = catalog::load_catalog_cached(
        source,
        &cache_dir,
        &mut |_| {
            calls += 1;
            Err("network unavailable".to_owned())
        },
        CacheMode::PreferCache,
    )
    .expect("cache hit");
    assert!(hit.from_cache);
    assert_eq!(calls, 1, "cache hit must avoid the fetch");

    let offline = catalog::load_catalog_cached(
        source,
        &cache_dir,
        &mut |_| panic!("offline must not fetch"),
        CacheMode::Offline,
    )
    .expect("offline catalog");
    assert_eq!(offline.catalog.versions.len(), 6);

    let rows = catalog::version_rows(&offline.catalog, Some("1.0.10"), Some("1.0.11"));
    assert_eq!(rows.len(), 6);
    for v in 8..=13 {
        let version = format!("1.0.{v}");
        let row = rows
            .iter()
            .find(|r| r.version.version == version)
            .unwrap_or_else(|| panic!("missing version {version}"));
        assert!(row.version.tag.starts_with("hd_assets_v"));
        assert!(!row.version.date.is_empty());
        assert!(row.version.notes_url.starts_with("https://"));
        assert!(!row.version.components.is_empty());
        assert!(row.version.size > 0);
        assert!(!row.version.recipe.is_empty() || !row.version.complete);
    }
    assert!(rows.iter().any(|r| r.installed && r.version.version == "1.0.10"));
    assert!(rows.iter().any(|r| r.selected && r.version.version == "1.0.11"));
    let incomplete = rows
        .iter()
        .find(|r| r.version.version == "1.0.13")
        .expect("1.0.13 visible");
    assert!(!incomplete.selectable);
    assert!(incomplete.status_labels().contains(&"nicht auswählbar"));
    assert!(fx.switch("1.0.13", false).unwrap_err().contains("not selectable"));

    let missing = fx.root.join("does-not-exist.json");
    assert!(catalog::load_catalog_file(&missing).is_err());
    let broken = fx.root.join("broken.json");
    fs::write(&broken, "{broken").unwrap();
    assert!(catalog::load_catalog_file(&broken).is_err());
    let _ = drain(&fx.requests);
    let _ = fs::remove_dir_all(&fx.root);
}

#[test]
fn update_1_0_10_to_1_0_11_downloads_only_new_patch_and_preserves_user_files() {
    let fx = fixture("update");
    let report = fx.switch("1.0.10", true).expect("fresh switch to 1.0.10");
    assert_eq!(report.kind, catalog::DeltaKind::Fresh);
    let first_requests = drain(&fx.requests);
    assert_eq!(first_requests.len(), 3, "requests: {first_requests:?}");
    assert!(first_requests.iter().any(|p| p == "/base-1.0.8.zip"));
    assert!(first_requests.iter().any(|p| p == "/p9.zip"));
    assert!(first_requests.iter().any(|p| p == "/p10.zip"));
    assert_eq!(fs::read(fx.target_dir.join("note.txt")).unwrap(), b"v1.0.10\n");
    assert_eq!(
        state::read_state(&fx.state_path).unwrap().unwrap().hd_version,
        "1.0.10"
    );

    write_user_files(&fx.target_dir);
    let audio_before = sha256_file(&fx.target_dir.join("audio/voice.wav")).unwrap();
    let video_before = sha256_file(&fx.target_dir.join("videos/intro.mp4")).unwrap();
    let unknown_before = sha256_file(&fx.target_dir.join("custom/readme.txt")).unwrap();
    let _ = drain(&fx.requests);

    let report = fx.switch("1.0.11", true).expect("update to 1.0.11");
    let requests = drain(&fx.requests);
    assert_eq!(requests, vec!["/p11.zip"], "update fetched {requests:?}");
    assert_eq!(report.kind, catalog::DeltaKind::Update);
    assert_eq!(report.downloaded_packages, vec!["patch-1.0.11"]);
    assert!(report.cached_packages.is_empty());
    assert_eq!(report.version, "1.0.11");
    assert_eq!(fs::read(fx.target_dir.join("note.txt")).unwrap(), b"v1.0.11\n");
    assert!(fx.target_dir.join("backgrounds/0004_room.png").is_file());
    assert_eq!(
        state::read_state(&fx.state_path).unwrap().unwrap().hd_version,
        "1.0.11"
    );
    let manifest = comi_hd_launcher::services::packcheck::read_hd_json(
        &fx.target_dir.join("hd.json"),
    )
    .unwrap();
    assert_eq!(manifest.version, "1.0.11");
    assert_eq!(
        sha256_file(&fx.target_dir.join("audio/voice.wav")).unwrap(),
        audio_before
    );
    assert_eq!(
        sha256_file(&fx.target_dir.join("videos/intro.mp4")).unwrap(),
        video_before
    );
    assert_eq!(
        sha256_file(&fx.target_dir.join("custom/readme.txt")).unwrap(),
        unknown_before
    );
    let _ = fs::remove_dir_all(&fx.root);
}

#[test]
fn downgrade_uses_cached_packages_and_downloads_only_missing_path() {
    let fx = fixture("downgrade");
    fx.switch("1.0.11", true).expect("fresh switch to 1.0.11");
    let _ = drain(&fx.requests);
    write_user_files(&fx.target_dir);
    let before_users = (
        sha256_file(&fx.target_dir.join("audio/voice.wav")).unwrap(),
        sha256_file(&fx.target_dir.join("videos/intro.mp4")).unwrap(),
        sha256_file(&fx.target_dir.join("custom/readme.txt")).unwrap(),
    );

    let target = fx.catalog.version("1.0.10").unwrap().clone();
    let patch10 = target
        .recipe
        .iter()
        .find(|p| p.filename == "p10.zip")
        .unwrap();
    let cached_patch10 = catalog::package_cache_path(&fx.cache_dir, patch10);
    assert!(cached_patch10.is_file());
    fs::remove_file(&cached_patch10).unwrap();

    let report = fx.switch("1.0.10", true).expect("downgrade to 1.0.10");
    let requests = drain(&fx.requests);
    assert_eq!(requests, vec!["/p10.zip"], "downgrade fetched {requests:?}");
    assert_eq!(report.kind, catalog::DeltaKind::Downgrade);
    assert_eq!(report.downloaded_packages, vec!["patch-1.0.10"]);
    assert_eq!(report.cached_packages, vec!["base-1.0.8", "patch-1.0.9"]);
    assert_eq!(fs::read(fx.target_dir.join("note.txt")).unwrap(), b"v1.0.10\n");
    assert_eq!(
        state::read_state(&fx.state_path).unwrap().unwrap().hd_version,
        "1.0.10"
    );
    let markers = catalog::read_patch_markers(&fx.target_dir).unwrap();
    assert_eq!(markers, vec!["p9.zip", "p10.zip"]);
    assert_eq!(
        sha256_file(&fx.target_dir.join("audio/voice.wav")).unwrap(),
        before_users.0
    );
    assert_eq!(
        sha256_file(&fx.target_dir.join("videos/intro.mp4")).unwrap(),
        before_users.1
    );
    assert_eq!(
        sha256_file(&fx.target_dir.join("custom/readme.txt")).unwrap(),
        before_users.2
    );
    let _ = fs::remove_dir_all(&fx.root);
}

#[test]
fn wrong_hash_cancel_and_missing_confirmation_restore_previous_state() {
    let fx = fixture("rollback");
    fx.switch("1.0.10", true).expect("fresh switch to 1.0.10");
    let _ = drain(&fx.requests);
    write_user_files(&fx.target_dir);
    let before_tree = tree_hashes(&fx.target_dir);
    let state_before = fs::read(&fx.state_path).unwrap();

    let err = fx.switch("1.0.12", true).unwrap_err();
    assert!(err.contains("sha256 mismatch"), "{err}");
    assert_eq!(tree_hashes(&fx.target_dir), before_tree);
    assert_eq!(fs::read(&fx.state_path).unwrap(), state_before);

    // Remove the newly cached p11 so the cancelled switch really has to fetch.
    let target11 = fx.catalog.version("1.0.11").unwrap().clone();
    let p11 = target11.recipe.iter().find(|p| p.filename == "p11.zip").unwrap();
    let _ = fs::remove_file(catalog::package_cache_path(&fx.cache_dir, p11));
    let req = fx.request("1.0.11", true);
    let mut fetch = |_: &str, _: &Path, _: u64, _: &str| -> Result<(), String> {
        Err("cancelled by user".to_owned())
    };
    let err = catalog::switch_version_with(&req, &fx.catalog, &mut fetch, &mut |_, _, _| {})
        .unwrap_err();
    assert!(err.contains("cancelled"), "{err}");
    assert_eq!(tree_hashes(&fx.target_dir), before_tree);
    assert_eq!(fs::read(&fx.state_path).unwrap(), state_before);

    let err = fx.switch("1.0.11", false).unwrap_err();
    assert!(err.contains("confirmation required"), "{err}");
    assert_eq!(tree_hashes(&fx.target_dir), before_tree);

    let err = fx.switch("1.0.13", true).unwrap_err();
    assert!(err.contains("not selectable"), "{err}");
    assert_eq!(tree_hashes(&fx.target_dir), before_tree);
    let _ = fs::remove_dir_all(&fx.root);
}

fn version_with_assets_json(recipe: &str, assets: Option<&str>) -> String {
    let assets_field = assets
        .map(|value| format!(r#","assets":{value}"#))
        .unwrap_or_default();
    format!(
        r#"{{"schema":1,"versions":[{{"version":"1.0.8","tag":"hd_assets_v1.0.8","date":"2026-10-07","notes_url":"https://example.invalid/releases/hd_assets_v1.0.8","components":["backgrounds","objects"],"size":100,"complete":true,"recipe":[{recipe}]{assets_field}}}]}}"#
    )
}

#[test]
fn version_assets_parse_and_default_to_empty_without_breaking_complete() {
    let sha_recipe = "a".repeat(64);
    let sha_optional = "b".repeat(64);
    let recipe = recipe_entry_json(
        "base-1.0.8",
        "base",
        None,
        "base.zip",
        "https://example.invalid/base.zip",
        100,
        &sha_recipe,
    );
    let assets = format!(
        r#"[{{"filename":"base.zip","url":"https://example.invalid/base.zip","size":100,"sha256":"{sha_recipe}","components":["backgrounds","objects"],"usage":"recipe","optional":false}},{{"filename":"comi-original-assets.zip","url":"https://example.invalid/comi-original-assets.zip","size":50,"sha256":"{sha_optional}","components":[],"usage":"optional","optional":true}}]"#
    );
    let with_assets = catalog::parse_catalog(&version_with_assets_json(&recipe, Some(&assets)))
        .expect("catalog with assets");
    let version = with_assets.version("1.0.8").expect("1.0.8");
    assert_eq!(version.assets.len(), 2);
    let recipe_asset = &version.assets[0];
    assert_eq!(recipe_asset.filename, "base.zip");
    assert_eq!(recipe_asset.url, "https://example.invalid/base.zip");
    assert_eq!(recipe_asset.size, 100);
    assert_eq!(recipe_asset.sha256, sha_recipe);
    assert_eq!(
        recipe_asset.components,
        vec!["backgrounds".to_owned(), "objects".to_owned()]
    );
    assert_eq!(recipe_asset.usage, "recipe");
    assert!(!recipe_asset.optional);
    let optional_asset = &version.assets[1];
    assert_eq!(optional_asset.filename, "comi-original-assets.zip");
    assert_eq!(
        optional_asset.url,
        "https://example.invalid/comi-original-assets.zip"
    );
    assert_eq!(optional_asset.size, 50);
    assert_eq!(optional_asset.sha256, sha_optional);
    assert!(optional_asset.components.is_empty());
    assert_eq!(optional_asset.usage, "optional");
    assert!(optional_asset.optional);
    assert!(version.complete, "optional assets must not flip complete");
    assert!(version.selectable());

    let old = catalog::parse_catalog(&version_with_assets_json(&recipe, None))
        .expect("old catalog without assets");
    let old_version = old.version("1.0.8").expect("1.0.8");
    assert!(old_version.assets.is_empty());
    assert!(old_version.complete);
    assert!(old_version.selectable());
}

#[test]
fn malformed_version_asset_entry_is_rejected_with_clear_message() {
    let sha = "a".repeat(64);
    let recipe = recipe_entry_json(
        "base-1.0.8",
        "base",
        None,
        "base.zip",
        "https://example.invalid/base.zip",
        100,
        &sha,
    );
    let missing_filename = format!(
        r#"[{{"url":"https://example.invalid/base.zip","size":100,"sha256":"{sha}","components":[],"usage":"recipe","optional":false}}]"#
    );
    let err = catalog::parse_catalog(&version_with_assets_json(
        &recipe,
        Some(&missing_filename),
    ))
    .unwrap_err();
    assert!(err.contains("assets[0]"), "{err}");
    assert!(err.contains("missing field `filename`"), "{err}");

    let wrong_optional_type = format!(
        r#"[{{"filename":"base.zip","url":"https://example.invalid/base.zip","size":100,"sha256":"{sha}","components":[],"usage":"recipe","optional":"no"}}]"#
    );
    let err = catalog::parse_catalog(&version_with_assets_json(
        &recipe,
        Some(&wrong_optional_type),
    ))
    .unwrap_err();
    assert!(err.contains("assets[0]"), "{err}");
    assert!(err.contains("optional"), "{err}");
    assert!(err.contains("boolean"), "{err}");

    let wrong_components_type = format!(
        r#"[{{"filename":"base.zip","url":"https://example.invalid/base.zip","size":100,"sha256":"{sha}","components":"backgrounds","usage":"recipe","optional":false}}]"#
    );
    let err = catalog::parse_catalog(&version_with_assets_json(
        &recipe,
        Some(&wrong_components_type),
    ))
    .unwrap_err();
    assert!(err.contains("components"), "{err}");
    assert!(err.contains("expected JSON array"), "{err}");

    let wrong_assets_type = catalog::parse_catalog(&version_with_assets_json(
        &recipe,
        Some(r#""not-a-list""#),
    ))
    .unwrap_err();
    assert!(err.contains("assets must be a JSON array"), "{err}");
}
