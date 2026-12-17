use std::collections::BTreeMap;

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
