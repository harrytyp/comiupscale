use std::collections::BTreeMap;
use std::fs;
use std::io::{BufRead, BufReader, Write};
use std::net::{TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::thread;

mod services {
    pub use comi_hd_launcher::services::*;
}

mod platform {
    pub use comi_hd_launcher::platform::*;
}

#[path = "../src/theme.rs"]
mod theme;

#[path = "../src/screens.rs"]
mod screens;

#[path = "../src/app.rs"]
mod app;

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-express-setup-{tag}-{}",
        std::process::id()
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).expect("temp dir");
    dir
}

fn elements(state: app::State, size: (f32, f32)) -> Vec<rune::ElementInfo> {
    let text = rune::text::TextSystem::for_window(theme::FONT_BYTES, theme::FONT_FAMILIES);
    let mut rt: rune::Runtime<app::State> = rune::Runtime::with_text(
        state,
        app::view,
        size,
        rune::Env::new(true, 1.0),
        text,
    );
    rt.frame(0.0);
    rt.elements().to_vec()
}

fn has_key(elements: &[rune::ElementInfo], key: &str) -> bool {
    elements.iter().any(|el| el.key.as_deref() == Some(key))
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

fn patch_zip(files: &[(&str, &[u8])]) -> Vec<u8> {
    let mut entries: Vec<(&str, &[u8])> = files.to_vec();
    let sums = files
        .iter()
        .map(|(name, data)| format!("{}  {}\n", services::patch::sha256_hex(data), name))
        .collect::<String>();
    entries.push(("SHA256SUMS", sums.as_bytes()));
    build_zip(&entries)
}

fn tar_header(name: &str, size: usize) -> [u8; 512] {
    let mut header = [0u8; 512];
    header[..name.len()].copy_from_slice(name.as_bytes());
    header[100..108].copy_from_slice(b"0000644\0");
    header[108..116].copy_from_slice(b"0000000\0");
    header[116..124].copy_from_slice(b"0000000\0");
    let size_text = format!("{:011o}\0", size);
    header[124..136].copy_from_slice(size_text.as_bytes());
    header[136..148].copy_from_slice(b"00000000000\0");
    header[156] = b'0';
    header[257..263].copy_from_slice(b"ustar\0");
    header[263..265].copy_from_slice(b"00");
    let checksum: u32 = header.iter().map(|&byte| byte as u32).sum();
    let checksum_text = format!("{:06o}\0 ", checksum);
    header[148..156].copy_from_slice(checksum_text.as_bytes());
    header
}

fn build_tar_gz(files: &[(&str, &[u8])]) -> Vec<u8> {
    let mut tar = Vec::new();
    for (name, data) in files {
        tar.extend_from_slice(&tar_header(name, data.len()));
        tar.extend_from_slice(data);
        let pad = (512 - data.len() % 512) % 512;
        tar.extend(std::iter::repeat_n(0u8, pad));
    }
    tar.extend(std::iter::repeat_n(0u8, 1024));
    let mut encoder =
        flate2::write::GzEncoder::new(Vec::new(), flate2::Compression::default());
    encoder.write_all(&tar).unwrap();
    encoder.finish().unwrap()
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

fn start_server(routes: BTreeMap<String, Vec<u8>>) -> (String, thread::JoinHandle<()>) {
    let listener = TcpListener::bind("127.0.0.1:0").expect("bind");
    let base = format!("http://{}", listener.local_addr().unwrap());
    let handle = thread::spawn(move || {
        for _ in 0..64 {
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
    (base, handle)
}

struct Fixture {
    root: PathBuf,
    install_dir: PathBuf,
    game_dir: PathBuf,
    target_dir: PathBuf,
    engine_dir: PathBuf,
    state_path: PathBuf,
    ini_path: PathBuf,
    _server: thread::JoinHandle<()>,
}

fn fixture(tag: &str) -> Fixture {
    let root = temp_dir(tag);
    let install_dir = root.join("install");
    let game_dir = root.join("game");
    let target_dir = install_dir.join("hd");
    let engine_dir = install_dir.join("engine");
    let state_path = install_dir.join("comi-hd-state.json");
    let ini_path = install_dir.join("scummvm.ini");
    fs::create_dir_all(&game_dir).unwrap();
    fs::create_dir_all(&install_dir).unwrap();
    for name in services::game::REQUIRED_FILES {
        fs::write(game_dir.join(name), b"game").unwrap();
    }

    let background = png_bytes(1280, 960);
    let background2 = png_bytes(1280, 960);
    let object = png_bytes(256, 192);
    let object2 = png_bytes(256, 192);
    let base_zip = build_zip(&[
        ("hd/backgrounds/0001_start.png", background.as_slice()),
        ("hd/objects/obj_1.png", object.as_slice()),
    ]);
    let patch_bytes = patch_zip(&[
        ("hd/backgrounds/0002_room.png", background2.as_slice()),
        ("hd/objects/obj_2.png", object2.as_slice()),
        ("hd/note.txt", b"patched\n"),
    ]);
    let engine_bytes = build_tar_gz(&[("scummvm", b"#!/bin/sh\necho engine\n")]);

    let mut routes = BTreeMap::new();
    routes.insert("/engine-linux.tar.gz".to_owned(), engine_bytes.clone());
    routes.insert("/hd_base_v1.0.0.zip".to_owned(), base_zip.clone());
    routes.insert("/hd_patch_v1.0.1.zip".to_owned(), patch_bytes.clone());
    let (base, server) = start_server(routes);

    let platform = services::updater::Platform::host().id();
    let launcher_asset = format!(
        r#"{{"url":"{base}/launcher.bin","size":4,"sha256":"{}"}}"#,
        services::patch::sha256_hex(b"laun")
    );
    let engine_asset = format!(
        r#"{{"url":"{base}/engine-linux.tar.gz","size":{},"sha256":"{}"}}"#,
        engine_bytes.len(),
        services::patch::sha256_hex(&engine_bytes)
    );
    let release_json = format!(
        r#"{{"schema":1,"launcher":{{"version":"0.1.0","assets":{{"{platform}":{launcher_asset}}}}},"engines":[{{"version":"v0.0.75","assets":{{"{platform}":{engine_asset}}}}}]}}"#
    );

    let base_sha = services::patch::sha256_hex(&base_zip);
    let patch_sha = services::patch::sha256_hex(&patch_bytes);
    let base_asset = format!(
        r#"{{"url":"{base}/hd_base_v1.0.0.zip","size":{},"sha256":"{base_sha}"}}"#,
        base_zip.len()
    );
    let patch_asset = format!(
        r#"{{"url":"{base}/hd_patch_v1.0.1.zip","size":{},"sha256":"{patch_sha}"}}"#,
        patch_bytes.len()
    );
    let hd_packages_json = format!(
        r#"{{"schema":1,"packages":[{{"id":"base-1.0.0","kind":"base","asset":{base_asset},"components":["backgrounds","objects"]}},{{"id":"patch-1.0.1","kind":"patch","patch_from":"1.0.0","asset":{patch_asset},"components":["backgrounds"]}}]}}"#
    );
    fs::write(install_dir.join("release.json"), release_json).unwrap();
    fs::write(install_dir.join("hd_packages.json"), hd_packages_json).unwrap();

    Fixture {
        root,
        install_dir,
        game_dir,
        target_dir,
        engine_dir,
        state_path,
        ini_path,
        _server: server,
    }
}

#[test]
fn express_action_installs_fixture_and_writes_report_and_state() {
    let fx = fixture("success");
    let mut state = app::State::demo(app::Page::Setup, app::Stage::Empty);
    state.setup.install_dir = fx.install_dir.clone();
    state.setup.folder = rune::TextEdit::new(fx.game_dir.to_string_lossy().as_ref());

    app::setup_express_action(&mut state);
    assert_eq!(state.stage, app::Stage::Running);

    let result = app::setup_express_wait(&mut state);
    let report = result.expect("express installation succeeds");
    assert_eq!(report.engine_version, "v0.0.75");
    assert_eq!(report.hd_version, "1.0.1");
    assert_eq!(
        report.hd_path,
        services::game::normalize_display(&fx.target_dir)
    );
    assert_eq!(state.stage, app::Stage::Success);
    assert!(!state.setup.express_running);
    assert!(state.setup.error.is_none());
    match state.setup.express_result.as_ref().expect("express result") {
        Ok(ui_report) => assert_eq!(ui_report, &report),
        Err(err) => panic!("expected success, got error: {err}"),
    }

    let doc = services::state::read_state(&fx.state_path)
        .unwrap()
        .expect("state doc");
    assert_eq!(doc.hd_version, "1.0.1");
    assert_eq!(doc.engine_version, "v0.0.75");
    assert_eq!(doc.hd_path.as_deref(), Some(report.hd_path.as_str()));
    assert!(fx.engine_dir.join("scummvm").is_file());
    assert!(fx.target_dir.join("hd.json").is_file());
    assert!(fx.ini_path.is_file());

    let els = elements(state, (1280.0, 800.0));
    assert!(has_key(&els, "setup-express-button"));
    assert!(has_key(&els, "setup-express-status"));
    assert!(els.iter().any(|el| {
        el.key.as_deref() == Some("setup-express-status")
            && el.text.as_deref().unwrap_or("").contains("fertig")
    }));

    let _ = fs::remove_dir_all(&fx.root);
}

#[test]
fn missing_release_json_reports_error_and_leaves_state_and_engine_untouched() {
    let root = temp_dir("missing-release");
    let install_dir = root.join("install");
    let engine_dir = install_dir.join("engine");
    let game_dir = root.join("game");
    fs::create_dir_all(&engine_dir).unwrap();
    fs::create_dir_all(&game_dir).unwrap();
    for name in services::game::REQUIRED_FILES {
        fs::write(game_dir.join(name), b"game").unwrap();
    }
    let state_path = install_dir.join("comi-hd-state.json");
    let old = services::state::StateDoc {
        schema: services::state::SCHEMA,
        launcher_version: "0.1.0".to_owned(),
        engine_version: "v0.0.1".to_owned(),
        engine_file_hashes: BTreeMap::new(),
        hd_version: "0.9.0".to_owned(),
        hd_path: Some("/old/hd".to_owned()),
        components: vec!["engine".to_owned()],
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
    services::state::write_state_atomic(&state_path, &old).unwrap();
    fs::write(install_dir.join("hd_packages.json"), "{}").unwrap();
    fs::write(engine_dir.join("scummvm"), b"keep engine").unwrap();
    let state_before = fs::read(&state_path).unwrap();
    let engine_before = fs::read(engine_dir.join("scummvm")).unwrap();

    let mut state = app::State::demo(app::Page::Setup, app::Stage::Empty);
    state.setup.install_dir = install_dir.clone();
    state.setup.folder = rune::TextEdit::new(game_dir.to_string_lossy().as_ref());

    app::setup_express_action(&mut state);
    let result = app::setup_express_wait(&mut state);
    assert!(result.is_err());
    assert_eq!(state.stage, app::Stage::Error);
    assert!(!state.setup.express_running);
    let err = match state.setup.express_result.as_ref().expect("express result") {
        Err(err) => err.clone(),
        Ok(_) => panic!("missing release.json must fail"),
    };
    assert!(err.contains("release.json"), "{err}");
    assert_eq!(
        state.setup.error.as_deref().unwrap_or("").contains("release.json"),
        true
    );
    assert_eq!(fs::read(&state_path).unwrap(), state_before);
    assert_eq!(fs::read(engine_dir.join("scummvm")).unwrap(), engine_before);
    assert!(!install_dir.join("hd").exists());
    assert!(!install_dir.join("cache").exists());
    let doc = services::state::read_state(&state_path)
        .unwrap()
        .expect("state doc");
    assert_eq!(doc, old);

    let els = elements(state, (1280.0, 800.0));
    assert!(has_key(&els, "setup-express-button"));
    assert!(els.iter().any(|el| {
        el.key.as_deref() == Some("setup-express-status")
            && el.text.as_deref().unwrap_or("").contains("release.json")
    }));

    let _ = fs::remove_dir_all(&root);
}
