use std::collections::BTreeMap;
use std::fs;
use std::path::{Path, PathBuf};

use comi_hd_launcher::services::updater::{
    self, HttpRequest, HttpResponse, Platform, Transport, UpdateState,
};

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

const REDIRECT_URL: &str = "https://github.com/harrytyp/comiupscale/releases/latest";
const API_URL: &str = "https://api.github.com/repos/harrytyp/comiupscale/releases?per_page=100";

#[derive(Clone)]
struct FakeReply {
    status: u16,
    headers: BTreeMap<String, String>,
    body: Vec<u8>,
}

impl FakeReply {
    fn redirect(location: &str) -> Self {
        let mut headers = BTreeMap::new();
        headers.insert("location".to_owned(), location.to_owned());
        Self {
            status: 302,
            headers,
            body: Vec::new(),
        }
    }

    fn ok(body: impl Into<Vec<u8>>) -> Self {
        Self {
            status: 200,
            headers: BTreeMap::new(),
            body: body.into(),
        }
    }

    fn status(status: u16, headers: &[(&str, &str)], body: &str) -> Self {
        let mut map = BTreeMap::new();
        for (name, value) in headers {
            map.insert((*name).to_owned(), (*value).to_owned());
        }
        Self {
            status,
            headers: map,
            body: body.as_bytes().to_vec(),
        }
    }
}

#[derive(Clone, Default)]
struct FakeTransport {
    routes: BTreeMap<String, Result<FakeReply, String>>,
    requests: Vec<HttpRequest>,
}

impl FakeTransport {
    fn route(mut self, url: &str, reply: FakeReply) -> Self {
        self.routes.insert(url.to_owned(), Ok(reply));
        self
    }

    fn offline(mut self, url: &str, message: &str) -> Self {
        self.routes.insert(url.to_owned(), Err(message.to_owned()));
        self
    }
}

impl Transport for FakeTransport {
    fn get(&mut self, request: &HttpRequest) -> Result<HttpResponse, String> {
        self.requests.push(request.clone());
        match self.routes.get(&request.url) {
            Some(Ok(reply)) => Ok(HttpResponse {
                status: reply.status,
                headers: reply.headers.clone(),
                body: reply.body.clone(),
            }),
            Some(Err(message)) => Err(message.clone()),
            None => Err(format!("offline fixture: unexpected request {}", request.url)),
        }
    }
}

fn sha(seed: char) -> String {
    seed.to_string().repeat(64)
}

fn asset_json(name: &str, seed: char, size: u64) -> String {
    format!(
        "{{\"url\":\"https://example.invalid/{name}\",\"size\":{size},\"sha256\":\"{}\"}}",
        sha(seed)
    )
}

fn release_json(launcher_version: &str, engine_version: &str) -> String {
    let platform = Platform::host().id();
    let launcher_assets = format!(
        "\"{platform}\":{}",
        asset_json("launcher-host", 'a', 4096)
    );
    let engine_assets = format!("\"{platform}\":{}", asset_json("engine-host", 'b', 8192));
    format!(
        r#"{{
            "schema": 1,
            "build": {{"official_build": true, "commit": "abc123", "ref": "v0.1.1", "built_at": "2026-12-17"}},
            "launcher": {{
                "version": "{launcher_version}",
                "assets": {{ {launcher_assets} }}
            }},
            "engines": [
                {{
                    "version": "{engine_version}",
                    "assets": {{ {engine_assets} }}
                }}
            ]
        }}"#
    )
}

fn release_json_url(tag: &str) -> String {
    format!(
        "{}/{}/releases/download/{tag}/release.json",
        updater::DEFAULT_GITHUB_BASE, updater::DEFAULT_REPO
    )
}

fn notes_url(tag: &str) -> String {
    format!(
        "{}/{}/releases/tag/{tag}",
        updater::DEFAULT_GITHUB_BASE, updater::DEFAULT_REPO
    )
}

fn stable_transport(release: &str, tag: &str) -> FakeTransport {
    FakeTransport::default()
        .route(
            REDIRECT_URL,
            FakeReply::redirect(&notes_url(tag)),
        )
        .route(&release_json_url(tag), FakeReply::ok(release.as_bytes().to_vec()))
}

fn fixture_state() -> app::State {
    let mut state = app::State::demo(app::Page::Update, app::Stage::Empty);
    state.update.installed_launcher = "0.1.0".to_owned();
    state.update.installed_engine = Some("v0.0.75".to_owned());
    state.update.official_build = true;
    state
}

fn update_elements(state: app::State) -> Vec<rune::ElementInfo> {
    let text = rune::text::TextSystem::for_window(theme::FONT_BYTES, theme::FONT_FAMILIES);
    let mut rt: rune::Runtime<app::State> = rune::Runtime::with_text(
        state,
        app::view,
        (1280.0, 800.0),
        rune::Env::new(true, 1.0),
        text,
    );
    rt.frame(0.0);
    rt.elements().to_vec()
}

fn element_text(elements: &[rune::ElementInfo], key: &str) -> String {
    let values: Vec<String> = elements
        .iter()
        .filter(|el| el.key.as_deref() == Some(key))
        .map(|el| el.text.clone().unwrap_or_default())
        .collect();
    assert!(!values.is_empty(), "missing element with key {key}");
    values.join("\n")
}

// Expected numbers: 2 service requests (redirect + release.json), 1 handler call,
// stage Success, UpdateAvailable and both available versions in the status line.
#[test]
fn newer_launcher_and_engine_show_available_versions_and_notes_url() {
    let release = release_json("0.1.1", "v0.0.76");
    let mut transport = stable_transport(&release, "v0.1.1");
    let mut state = fixture_state();

    app::update_check_with_transport(&mut state, &mut transport);

    assert_eq!(state.stage, app::Stage::Success);
    assert_eq!(state.update.result, Some(UpdateState::UpdateAvailable));
    assert_eq!(state.update.tag.as_deref(), Some("v0.1.1"));
    assert_eq!(
        state.update.notes_url.as_deref(),
        Some(notes_url("v0.1.1").as_str())
    );
    assert_eq!(state.update.error, None);
    assert_eq!(transport.requests.len(), 2, "{:?}", transport.requests);
    assert_eq!(transport.requests[0].url, REDIRECT_URL);
    assert_eq!(transport.requests[1].url, release_json_url("v0.1.1"));

    let elements = update_elements(state);
    let status = element_text(&elements, "update-status-line");
    assert!(status.contains("0.1.1"), "status missing launcher version: {status}");
    assert!(status.contains("v0.0.76"), "status missing engine version: {status}");
    let notes = element_text(&elements, "update-notes-link");
    assert_eq!(notes, notes_url("v0.1.1"));
    assert!(elements
        .iter()
        .any(|el| el.key.as_deref() == Some("action-button")));
    assert!(elements
        .iter()
        .any(|el| el.key.as_deref() == Some("rollback-button")));
}

// Expected numbers: offline transport -> stage Error, UpdateState none, 1 readable error line.
#[test]
fn offline_check_reports_error_without_panic() {
    let mut transport = FakeTransport::default()
        .offline(REDIRECT_URL, "dns failure")
        .offline(API_URL, "dns failure");
    let mut state = fixture_state();

    app::update_check_with_transport(&mut state, &mut transport);

    assert_eq!(state.stage, app::Stage::Error);
    assert_eq!(state.update.result, None);
    let err = state.update.error.as_deref().expect("readable error in UpdateUi");
    assert!(err.to_ascii_lowercase().contains("offline"), "{err}");
    assert!(err.contains("dns failure"), "{err}");

    let elements = update_elements(state);
    let status = element_text(&elements, "update-status-line");
    assert!(
        status.contains("fehlgeschlagen") || status.contains("offline"),
        "error status line missing: {status}"
    );
}

// Expected numbers: HTTP 500 on both discovery routes -> stage Error and status code in error.
#[test]
fn http_error_check_reports_status_without_panic() {
    let mut transport = FakeTransport::default()
        .route(REDIRECT_URL, FakeReply::status(500, &[], "boom"))
        .route(API_URL, FakeReply::status(500, &[], "boom"));
    let mut state = fixture_state();

    app::update_check_with_transport(&mut state, &mut transport);

    assert_eq!(state.stage, app::Stage::Error);
    assert_eq!(state.update.result, None);
    let err = state.update.error.as_deref().expect("HTTP error in UpdateUi");
    assert!(err.contains("500"), "{err}");
}

// Expected numbers: same installed and released versions -> 1 UpToDate result and Success.
#[test]
fn current_version_is_up_to_date() {
    let release = release_json("0.1.1", "v0.0.76");
    let mut transport = stable_transport(&release, "v0.1.1");
    let mut state = fixture_state();
    state.update.installed_launcher = "0.1.1".to_owned();
    state.update.installed_engine = Some("v0.0.76".to_owned());

    app::update_check_with_transport(&mut state, &mut transport);

    assert_eq!(state.stage, app::Stage::Success);
    assert_eq!(state.update.result, Some(UpdateState::UpToDate));
    assert_eq!(state.update.error, None);
    assert_eq!(state.update.tag.as_deref(), Some("v0.1.1"));
    if let Some(url) = state.update.notes_url.as_deref() {
        assert_eq!(url, notes_url("v0.1.1"));
    }

    let elements = update_elements(state);
    let status = element_text(&elements, "update-status-line");
    assert!(status.contains("Alles aktuell") || status.contains("aktuell"), "{status}");
}

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-update-button-{tag}-{}",
        std::process::id()
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).expect("temp dir");
    dir
}

fn sha256_hex(bytes: &[u8]) -> String {
    services::patch::sha256_hex(bytes)
}

fn asset_json_for(url: &str, bytes: &[u8]) -> String {
    format!(
        "{{\"url\":\"{url}\",\"size\":{},\"sha256\":\"{}\"}}",
        bytes.len(),
        sha256_hex(bytes)
    )
}

fn rollback_release_json(
    launcher_version: &str,
    engine_version: &str,
    launcher_url: &str,
    launcher_bytes: &[u8],
    engine_url: &str,
    engine_bytes: &[u8],
) -> String {
    let platform = Platform::host().id();
    format!(
        r#"{{
            "schema": 1,
            "build": {{"official_build": true, "commit": "abc123", "ref": "v{launcher_version}", "built_at": "2026-12-17"}},
            "launcher": {{ "version": "{launcher_version}", "assets": {{ "{platform}": {} }} }},
            "engines": [ {{ "version": "{engine_version}", "assets": {{ "{platform}": {} }} }} ]
        }}"#,
        asset_json_for(launcher_url, launcher_bytes),
        asset_json_for(engine_url, engine_bytes),
    )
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

fn write_rollback_install(root: &Path) -> (PathBuf, PathBuf, PathBuf, PathBuf) {
    let install = root.join("install");
    let engine_dir = install.join("engine");
    let launcher = install.join("comi-hd-launcher");
    let state_path = install.join("comi-hd-state.json");
    fs::create_dir_all(&engine_dir).expect("engine dir");
    fs::write(&launcher, b"#!/bin/sh\necho CURRENT\n").expect("write launcher");
    fs::write(
        engine_dir.join("scummvm"),
        b"#!/bin/sh\necho CURRENT-ENGINE\n",
    )
    .expect("write engine");
    let mut doc = services::state::StateDoc::fresh();
    doc.launcher_version = "0.1.1".to_owned();
    doc.engine_version = "v0.0.75".to_owned();
    doc.hd_version = "1.0.11".to_owned();
    services::state::write_state_atomic(&state_path, &doc).expect("write state");
    (install, engine_dir, launcher, state_path)
}

// Expected: notes key is a focusable button with the URL as text, handler copies
// the URL into UpdateUi::notes_link and status without starting a browser.
#[test]
fn notes_button_is_focusable_and_handler_exposes_url() {
    let url = notes_url("v0.1.1");
    let mut state = fixture_state();
    state.update.notes_url = Some(url.clone());

    let elements = update_elements(state.clone());
    let notes = elements
        .iter()
        .find(|el| el.key.as_deref() == Some("update-notes-link"))
        .expect("notes button element");
    assert_eq!(notes.role, "button");
    assert!(notes.focusable, "notes link must be focusable");
    assert!(!notes.disabled, "notes link must be enabled");
    assert_eq!(element_text(&elements, "update-notes-link"), url);

    app::update_notes_action(&mut state);
    assert_eq!(state.update.notes_link.as_deref(), Some(url.as_str()));
    assert_eq!(state.update.notes_url.as_deref(), Some(url.as_str()));
    assert_eq!(state.update.error, None);
    assert!(
        state
            .update
            .message
            .as_deref()
            .unwrap_or("")
            .contains(&url),
        "status line must carry the notes URL: {:?}",
        state.update.message
    );
}

// Expected: fake fetch writes fixture assets -> stage Success, report in state,
// state file rolls back to 0.1.0/v0.0.74, status line carries the result.
#[test]
fn rollback_handler_with_fake_fetch_success_updates_state() {
    let root = temp_dir("rollback-ok");
    let (install, engine_dir, launcher, state_path) = write_rollback_install(&root);
    let launcher_url = "https://example.invalid/launcher-0.1.0";
    let engine_url = "https://example.invalid/engine-v0.0.74.zip";
    let old_launcher = b"#!/bin/sh\necho OLD-LAUNCHER\n".to_vec();
    let old_engine = build_zip(&[(
        "scummvm",
        b"#!/bin/sh\necho OLD-ENGINE\n".as_slice(),
    )]);
    let release = rollback_release_json(
        "0.1.0",
        "v0.0.74",
        launcher_url,
        &old_launcher,
        engine_url,
        &old_engine,
    );
    let mut transport = FakeTransport::default()
        .route(REDIRECT_URL, FakeReply::redirect(&notes_url("v0.1.0")))
        .route(
            &release_json_url("v0.1.0"),
            FakeReply::ok(release.as_bytes().to_vec()),
        );
    let mut state = fixture_state();
    state.update.installed_launcher = "0.1.1".to_owned();
    state.update.installed_engine = Some("v0.0.75".to_owned());
    state.update.install_dir = install.clone();
    state.update.launcher_path = launcher.clone();
    state.update.engine_dir = engine_dir.clone();
    state.update.state_path = state_path.clone();

    app::update_check_with_transport(&mut state, &mut transport);
    assert_eq!(state.update.tag.as_deref(), Some("v0.1.0"));
    assert!(state.update.manifest.is_some(), "check must retain manifest");

    let mut routes: BTreeMap<String, Vec<u8>> = BTreeMap::new();
    routes.insert(launcher_url.to_owned(), old_launcher.clone());
    routes.insert(engine_url.to_owned(), old_engine.clone());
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
    app::update_rollback_with_fetch(&mut state, &mut fetch);

    assert_eq!(state.stage, app::Stage::Success);
    assert_eq!(state.update.error, None);
    assert_eq!(state.update.rollback_error, None);
    assert_eq!(calls, vec![launcher_url, engine_url]);
    let report = state
        .update
        .rollback_result
        .as_ref()
        .expect("rollback report in state");
    assert_eq!(report.tag, "v0.1.0");
    assert_eq!(report.launcher_version, "0.1.0");
    assert_eq!(report.engine_version, "v0.0.74");
    assert_eq!(state.update.installed_launcher, "0.1.0");
    assert_eq!(state.update.installed_engine.as_deref(), Some("v0.0.74"));
    let status_message = state.update.rollback_message.clone().expect("rollback message");
    assert!(status_message.contains("Rollback erfolgreich"), "{status_message}");
    assert!(status_message.contains("v0.1.0"), "{status_message}");

    let elements = update_elements(state.clone());
    let status = element_text(&elements, "update-status-line");
    assert!(status.contains("Rollback erfolgreich"), "{status}");

    let doc = services::state::read_state(&state_path)
        .expect("read state")
        .expect("state document");
    assert_eq!(doc.launcher_version, "0.1.0");
    assert_eq!(doc.engine_version, "v0.0.74");
    assert_eq!(fs::read(&launcher).expect("launcher"), old_launcher);
    assert!(engine_dir.join("scummvm").is_file());
    let _ = fs::remove_dir_all(&root);
}

// Expected: failing fake fetch -> stage Error, readable error in UpdateUi and
// status line, no report, state file stays on the installed version.
#[test]
fn rollback_handler_with_fake_fetch_error_reports_plain_text() {
    let root = temp_dir("rollback-err");
    let (install, engine_dir, launcher, state_path) = write_rollback_install(&root);
    let launcher_url = "https://example.invalid/launcher-0.1.0";
    let engine_url = "https://example.invalid/engine-v0.0.74.zip";
    let old_launcher = b"#!/bin/sh\necho OLD-LAUNCHER\n".to_vec();
    let old_engine = build_zip(&[(
        "scummvm",
        b"#!/bin/sh\necho OLD-ENGINE\n".as_slice(),
    )]);
    let release = rollback_release_json(
        "0.1.0",
        "v0.0.74",
        launcher_url,
        &old_launcher,
        engine_url,
        &old_engine,
    );
    let mut transport = FakeTransport::default()
        .route(REDIRECT_URL, FakeReply::redirect(&notes_url("v0.1.0")))
        .route(
            &release_json_url("v0.1.0"),
            FakeReply::ok(release.as_bytes().to_vec()),
        );
    let mut state = fixture_state();
    state.update.installed_launcher = "0.1.1".to_owned();
    state.update.installed_engine = Some("v0.0.75".to_owned());
    state.update.install_dir = install.clone();
    state.update.launcher_path = launcher.clone();
    state.update.engine_dir = engine_dir.clone();
    state.update.state_path = state_path.clone();

    app::update_check_with_transport(&mut state, &mut transport);
    let launcher_before = fs::read(&launcher).expect("launcher before");
    let mut calls = 0usize;
    let mut fetch = |_url: &str, _dest: &Path, _size: u64, _sha: &str| -> Result<(), String> {
        calls += 1;
        Err("fixture offline".to_owned())
    };
    app::update_rollback_with_fetch(&mut state, &mut fetch);

    assert_eq!(state.stage, app::Stage::Error);
    assert_eq!(calls, 1, "one launcher fetch attempt before abort");
    assert!(state.update.rollback_result.is_none());
    let err = state
        .update
        .rollback_error
        .as_deref()
        .expect("rollback error in state");
    assert!(err.contains("fixture offline"), "{err}");
    assert_eq!(state.update.error.as_deref(), Some(err));
    let status_message = state.update.rollback_message.clone().expect("rollback message");
    assert!(status_message.contains("Rollback fehlgeschlagen"), "{status_message}");
    assert!(status_message.contains("fixture offline"), "{status_message}");

    let elements = update_elements(state.clone());
    let status = element_text(&elements, "update-status-line");
    assert!(status.contains("Rollback fehlgeschlagen"), "{status}");
    assert!(status.contains("fixture offline"), "{status}");

    let doc = services::state::read_state(&state_path)
        .expect("read state")
        .expect("state document");
    assert_eq!(doc.launcher_version, "0.1.1");
    assert_eq!(doc.engine_version, "v0.0.75");
    assert_eq!(fs::read(&launcher).expect("launcher"), launcher_before);
    let _ = fs::remove_dir_all(&root);
}

// Expected: without tag/available versions the handler sets a clear message and
// never calls the fetch path.
#[test]
fn rollback_handler_without_check_does_not_fetch() {
    let mut state = fixture_state();
    let mut calls = 0usize;
    let mut fetch = |_url: &str, _dest: &Path, _size: u64, _sha: &str| -> Result<(), String> {
        calls += 1;
        Err("must not fetch".to_owned())
    };
    app::update_rollback_with_fetch(&mut state, &mut fetch);

    assert_eq!(calls, 0);
    assert_eq!(state.stage, app::Stage::Error);
    assert!(state.update.rollback_result.is_none());
    let err = state
        .update
        .rollback_error
        .as_deref()
        .expect("missing prerequisite error");
    assert!(err.contains("Rollback nicht"), "{err}");
    assert!(err.contains("Update-Tag"), "{err}");
    let status_message = state.update.rollback_message.clone().expect("rollback message");
    assert!(status_message.contains("Rollback nicht gestartet"), "{status_message}");
}
