use std::collections::BTreeMap;
use std::fs;
use std::io::{BufRead, BufReader, Write};
use std::net::{TcpListener, TcpStream};
use std::path::PathBuf;
use std::process::Command;
use std::sync::mpsc;
use std::thread;
use std::time::Duration;

use comi_hd_launcher::services::download::{part_path, DownloadOptions};
use comi_hd_launcher::services::state::{self, StateDoc};
use comi_hd_launcher::services::videos;

const BBSAN_BYTES: &[u8] = b"0123456789";
const FG_BYTES: &[u8] = b"abcdef";

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-videos-{tag}-{}",
        std::process::id()
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).unwrap();
    dir
}

fn fixture_metadata() -> String {
    format!(
        r#"{{
          "files": [
            {{"name":"BBSAN.mp4","source":"original","size":"10","length":"1.5","width":"2880","height":"2160","md5":"781e5e245d69b566979b86e28d23f2c7"}},
            {{"name":"FG010GP.mp4","source":"original","size":"6","width":2880,"height":2160,"md5":"e80b5017098950fc58aad83c8c14978e"}},
            {{"name":"BBSAN_h.264.mp4","source":"derivative","size":"10","width":"640","height":"480"}},
            {{"name":"COMI_4k.thumbs/BBSAN.jpg","source":"derivative","size":"1234"}}
          ]
        }}"#
    )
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

fn range_start(request: &str) -> Option<usize> {
    for line in request.lines() {
        let lower = line.to_ascii_lowercase();
        if let Some(rest) = lower.strip_prefix("range: bytes=") {
            let value = rest.trim().trim_end_matches('-');
            return value.parse::<usize>().ok();
        }
    }
    None
}

fn start_server(
    routes: BTreeMap<String, Vec<u8>>,
) -> (String, mpsc::Receiver<(String, Option<String>)>, thread::JoinHandle<()>) {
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
            let range_header = range_start(&request).map(|start| format!("bytes={start}-"));
            let _ = tx.send((path.clone(), range_header.clone()));
            let Some(data) = routes.get(&path) else {
                let body = b"not found";
                let head = format!(
                    "HTTP/1.1 404 Not Found\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
                    body.len()
                );
                let _ = stream.write_all(head.as_bytes());
                let _ = stream.write_all(body);
                let _ = stream.flush();
                continue;
            };
            let (status, reason, body, extra) = match range_start(&request) {
                Some(start) if start < data.len() => {
                    let body = &data[start..];
                    let extra = format!(
                        "Content-Range: bytes {}-{}/{}\r\n",
                        start,
                        data.len() - 1,
                        data.len()
                    );
                    (206u16, "Partial Content", body.to_vec(), extra)
                }
                _ => (200u16, "OK", data.clone(), String::new()),
            };
            let head = format!(
                "HTTP/1.1 {status} {reason}\r\nContent-Length: {}\r\nAccept-Ranges: bytes\r\n{extra}Connection: close\r\n\r\n",
                body.len()
            );
            let _ = stream.write_all(head.as_bytes());
            let _ = stream.write_all(&body);
            let _ = stream.flush();
        }
    });
    (base, rx, handle)
}

fn drain_requests(receiver: &mpsc::Receiver<(String, Option<String>)>) -> Vec<(String, Option<String>)> {
    let mut out = Vec::new();
    while let Ok(item) = receiver.try_recv() {
        out.push(item);
    }
    out
}

fn fixtures() -> BTreeMap<String, Vec<u8>> {
    let mut routes = BTreeMap::new();
    routes.insert("/metadata/COMI_4k".to_owned(), fixture_metadata().into_bytes());
    routes.insert(
        "/download/COMI_4k/BBSAN.mp4".to_owned(),
        BBSAN_BYTES.to_vec(),
    );
    routes.insert(
        "/download/COMI_4k/FG010GP.mp4".to_owned(),
        FG_BYTES.to_vec(),
    );
    routes
}

#[test]
fn fixture_list_keeps_exactly_two_original_mp4_entries() {
    let (base, _requests, _handle) = start_server(fixtures());
    let download_base = format!("{base}/download/COMI_4k");
    let opts = DownloadOptions::default();
    let entries = videos::fetch_metadata(
        &format!("{base}/metadata/COMI_4k"),
        &download_base,
        &opts,
    )
    .expect("metadata fetch");
    assert_eq!(entries.len(), 2, "entries: {entries:?}");
    assert_eq!(entries[0].name, "BBSAN.mp4");
    assert_eq!(entries[0].size, 10);
    assert_eq!(entries[0].width, Some(2880));
    assert_eq!(entries[0].height, Some(2160));
    assert_eq!(entries[0].url, format!("{download_base}/BBSAN.mp4"));
    assert_eq!(
        entries[0].md5.as_deref(),
        Some("781e5e245d69b566979b86e28d23f2c7")
    );
    assert_eq!(entries[1].name, "FG010GP.mp4");
    assert_eq!(entries[1].size, 6);

    let parsed = videos::parse_metadata(&fixture_metadata(), &download_base).unwrap();
    assert_eq!(parsed.len(), 2);
    assert!(parsed.iter().all(|entry| entry.name != "BBSAN_h.264.mp4"));
    assert!(parsed
        .iter()
        .all(|entry| !entry.name.contains("thumbs")));
}

#[test]
fn video_name_rule_rejects_path_traversal_and_mov_extension() {
    assert!(!videos::valid_video_name("../x.mp4"));
    assert!(!videos::valid_video_name("BBSAN.MOV"));
    assert!(!videos::valid_video_name("BBSAN.mp4.part"));
    assert!(videos::valid_video_name("BBSAN.mp4"));
    assert!(videos::valid_video_name("FG010GP.mp4"));
    let bad = r#"{"files":[
        {"name":"../x.mp4","source":"original","size":"10"},
        {"name":"BBSAN.MOV","source":"original","size":"10"}
    ]}"#;
    let entries = videos::parse_metadata(bad, "http://127.0.0.1/download").unwrap();
    assert!(entries.is_empty(), "invalid names must be filtered: {entries:?}");
}

#[test]
fn download_resumes_part_and_second_run_downloads_zero_bytes() {
    let (base, requests, _handle) = start_server(fixtures());
    let opts = DownloadOptions::default();
    let entries = videos::parse_metadata(&fixture_metadata(), &format!("{base}/download/COMI_4k"))
        .expect("fixture entries");
    let entry = entries
        .iter()
        .find(|entry| entry.name == "BBSAN.mp4")
        .expect("BBSAN entry");
    let root = temp_dir("resume");
    let videos_dir = root.join("hd").join("videos");
    fs::create_dir_all(&videos_dir).unwrap();
    let dest = videos_dir.join("BBSAN.mp4");
    let part = part_path(&dest);
    fs::write(&part, &BBSAN_BYTES[..3]).unwrap();

    let mut progress = Vec::new();
    let outcome = videos::ensure_video(entry, &root, &opts, &mut |done, total| {
        progress.push((done, total));
        true
    })
    .expect("resume download");
    assert!(!outcome.skipped);
    assert_eq!(outcome.downloaded_bytes, 7, "only the missing bytes are fetched");
    assert_eq!(outcome.path, dest);
    assert_eq!(fs::read(&dest).unwrap(), BBSAN_BYTES);
    assert!(!part.exists(), "part file must move into place");
    assert_eq!(progress.last().copied(), Some((10u64, 10u64)));

    let seen = drain_requests(&requests);
    assert_eq!(seen.len(), 1, "requests: {seen:?}");
    assert_eq!(seen[0].0, "/download/COMI_4k/BBSAN.mp4");
    assert_eq!(seen[0].1.as_deref(), Some("bytes=3-"));

    let second = videos::ensure_video(entry, &root, &opts, &mut |_, _| true).expect("second run");
    assert!(second.skipped);
    assert_eq!(second.downloaded_bytes, 0);
    assert_eq!(fs::read(&dest).unwrap(), BBSAN_BYTES);
    assert!(drain_requests(&requests).is_empty(), "second run must not hit the server");
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn download_fresh_file_is_placed_under_hd_videos_and_bad_md5_is_rejected() {
    let (base, _requests, _handle) = start_server(fixtures());
    let opts = DownloadOptions::default();
    let download_base = format!("{base}/download/COMI_4k");
    let entries = videos::parse_metadata(&fixture_metadata(), &download_base).unwrap();
    let entry = entries
        .iter()
        .find(|entry| entry.name == "FG010GP.mp4")
        .unwrap();
    let root = temp_dir("fresh");
    let outcome = videos::ensure_video(entry, &root, &opts, &mut |_, _| true).unwrap();
    assert_eq!(outcome.path, root.join("hd").join("videos").join("FG010GP.mp4"));
    assert_eq!(fs::read(&outcome.path).unwrap(), FG_BYTES);
    assert_eq!(outcome.downloaded_bytes, FG_BYTES.len() as u64);
    assert!(!outcome.skipped);

    let mut bad = entry.clone();
    bad.name = "ZAP010.mp4".to_owned();
    bad.url = format!("{base}/download/COMI_4k/BBSAN.mp4");
    bad.size = BBSAN_BYTES.len() as u64;
    bad.md5 = Some("0".repeat(32));
    let err = videos::ensure_video(&bad, &root, &opts, &mut |_, _| true).unwrap_err();
    assert!(err.contains("md5 mismatch"), "{err}");
    assert!(!root.join("hd").join("videos").join("ZAP010.mp4").exists());
    assert!(!part_path(&root.join("hd").join("videos").join("ZAP010.mp4")).exists());
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn existing_file_with_wrong_size_is_left_untouched_and_network_error_is_clear() {
    let (base, _requests, _handle) = start_server(fixtures());
    let opts = DownloadOptions::default();
    let download_base = format!("{base}/download/COMI_4k");
    let entries = videos::parse_metadata(&fixture_metadata(), &download_base).unwrap();
    let entry = entries
        .iter()
        .find(|entry| entry.name == "BBSAN.mp4")
        .unwrap();
    let root = temp_dir("existing");
    let dest = root.join("hd").join("videos").join("BBSAN.mp4");
    fs::create_dir_all(dest.parent().unwrap()).unwrap();
    fs::write(&dest, b"CUSTOM-USER-VIDEO").unwrap();
    let err = videos::ensure_video(entry, &root, &opts, &mut |_, _| true).unwrap_err();
    assert!(err.contains("leaving it untouched"), "{err}");
    assert_eq!(fs::read(&dest).unwrap(), b"CUSTOM-USER-VIDEO");
    let _ = fs::remove_dir_all(&root);

    let listener = TcpListener::bind("127.0.0.1:0").unwrap();
    let addr = listener.local_addr().unwrap();
    drop(listener);
    let mut short = DownloadOptions::default();
    short.timeout = Duration::from_millis(500);
    let err = videos::fetch_metadata(
        &format!("http://{addr}/metadata/COMI_4k"),
        "http://127.0.0.1/download/COMI_4k",
        &short,
    )
    .unwrap_err();
    assert!(err.contains("video list"), "{err}");

    let (base404, _requests404, _handle404) = start_server(BTreeMap::new());
    let err = videos::fetch_metadata(
        &format!("{base404}/metadata/COMI_4k"),
        "http://127.0.0.1/download/COMI_4k",
        &opts,
    )
    .unwrap_err();
    assert!(err.contains("server answered 404"), "{err}");
}

#[test]
fn state_video_status_roundtrips_without_schema_break() {
    let root = temp_dir("state");
    let path = root.join("comi-hd-state.json");
    let mut doc = StateDoc::fresh();
    doc.launcher_version = "0.1.0".to_owned();
    doc.engine_version = "v0.0.75".to_owned();
    doc.hd_version = "1.0.11".to_owned();
    doc.hd_path = Some("/games/COMI/hd".to_owned());
    state::write_state_atomic(&path, &doc).unwrap();

    let old = fs::read_to_string(&path).unwrap();
    assert!(state::parse_state(&old).is_ok());
    assert!(state::parse_video_status(&old).unwrap().is_empty());

    let mut statuses = BTreeMap::new();
    statuses.insert("BBSAN.mp4".to_owned(), "geladen".to_owned());
    statuses.insert("FG010GP.mp4".to_owned(), "vorhanden".to_owned());
    state::write_video_status(&path, &statuses).unwrap();

    let updated = fs::read_to_string(&path).unwrap();
    assert!(updated.contains("\"videos\""));
    let parsed = state::parse_state(&updated).unwrap();
    assert_eq!(parsed, doc, "state schema and existing fields stay intact");
    assert_eq!(state::read_video_status(&path).unwrap(), statuses);
    assert!(!root.join("comi-hd-state.json.tmp").exists());
    let _ = fs::remove_dir_all(&root);
}

#[test]
fn extras_screen_dump_tree_shows_list_and_all_five_stages() {
    let binary = env!("CARGO_BIN_EXE_comi-hd-launcher");
    for stage in ["empty", "running", "error", "success", "disabled"] {
        let output = Command::new(binary)
            .args(["--dump-tree", "--page", "extras", "--state", stage, "--size", "1280x800"])
            .output()
            .expect("run extras dump-tree");
        assert!(
            output.status.success(),
            "extras dump-tree {stage} failed: {}",
            String::from_utf8_lossy(&output.stderr)
        );
        let tree = String::from_utf8_lossy(&output.stdout);
        for key in [
            "nav-extras",
            "page-title",
            "state-message",
            "status-badge",
            "video-list-title",
            "video-scroll",
            "video-row-0",
            "video-row-1",
            "video-row-2",
            "video-size",
            "video-progress",
            "extras-download-button",
            "extras-refresh-button",
        ] {
            if key == "video-size" {
                assert!(
                    tree.contains("Bytes"),
                    "extras {stage} missing sizes: {tree}"
                );
            } else {
                assert!(tree.contains(key), "extras {stage} missing {key}: {tree}");
            }
        }
        assert!(
            tree.contains("OPENING.mp4") && tree.contains("2880x2160"),
            "extras {stage} missing list entries: {tree}"
        );
        if stage == "empty" {
            assert!(tree.contains("SD"), "empty extras must hint at SD: {tree}");
        }
    }
}

