use std::collections::BTreeMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

use comi_hd_launcher::services::components::{
    self, Component, ComponentSpec, RepairReport,
};
use comi_hd_launcher::services::download;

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

static COUNTER: AtomicU64 = AtomicU64::new(0);

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-repair-button-{tag}-{}-{}",
        std::process::id(),
        COUNTER.fetch_add(1, Ordering::Relaxed)
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).expect("temp dir");
    dir
}

fn sha_for(data: &[u8]) -> String {
    let dir = temp_dir("sha");
    let path = dir.join("payload.bin");
    fs::write(&path, data).expect("write payload");
    let sha = download::sha256_file(&path).expect("sha256");
    let _ = fs::remove_dir_all(&dir);
    sha
}

fn complete_entry(
    id: &str,
    component: &str,
    target_dir: &str,
    file_name: &str,
    payload: &[u8],
) -> String {
    format!(
        r#"{{
            "id":"{id}",
            "component":"{component}",
            "version":"1.0.0",
            "url":{{"windows":null,"linux":"https://example.invalid/{file_name}","macos":null}},
            "bytes":{},
            "sha256":"{}",
            "license":"MIT",
            "license_required":true,
            "target_dir":"{target_dir}",
            "file_name":"{file_name}",
            "optional":false,
            "status":"vollstaendig"
        }}"#,
        payload.len(),
        sha_for(payload)
    )
}

fn fixture_specs() -> (Vec<ComponentSpec>, BTreeMap<Component, Vec<u8>>) {
    let data: [(Component, &str, &str, &str, &[u8]); 6] = [
        (
            Component::Engine,
            "engine",
            "engine",
            "engine-linux.tar.gz",
            &b"engine-fixture"[..],
        ),
        (
            Component::HdExpress,
            "hd-express",
            "hd-express",
            "hd-express-linux.tar.gz",
            &b"hd-express-fixture"[..],
        ),
        (
            Component::Pipeline,
            "pipeline",
            "pipeline",
            "pipeline-linux.tar.gz",
            &b"pipeline-fixture"[..],
        ),
        (
            Component::AlphaBleed,
            "alpha-bleed",
            "alpha-bleed",
            "alpha-bleed-linux.tar.gz",
            &b"alpha-bleed-fixture"[..],
        ),
        (
            Component::Ffmpeg,
            "ffmpeg",
            "ffmpeg",
            "ffmpeg-linux.tar.gz",
            &b"ffmpeg-fixture"[..],
        ),
        (
            Component::Videos,
            "videos",
            "videos",
            "videos-linux.tar.gz",
            &b"videos-fixture"[..],
        ),
    ];
    let mut entries = Vec::new();
    let mut payloads = BTreeMap::new();
    for (component, component_name, id, file_name, payload) in data {
        let payload = payload.to_vec();
        entries.push(complete_entry(
            id,
            component_name,
            id,
            file_name,
            &payload,
        ));
        payloads.insert(component, payload);
    }
    let manifest_json = format!(
        r#"{{"schema":1,"components":[{}]}}"#,
        entries.join(",")
    );
    let manifest = components::parse_pipeline_components(&manifest_json).expect("manifest");
    let specs = manifest.complete_specs("linux").expect("complete specs");
    assert_eq!(specs.len(), 6);
    (specs, payloads)
}

fn fetch_from<'a>(
    payloads: &'a BTreeMap<Component, Vec<u8>>,
    calls: &'a mut usize,
) -> impl FnMut(&ComponentSpec, &Path) -> Result<(), String> + 'a {
    move |spec: &ComponentSpec, target: &Path| {
        *calls += 1;
        let data = payloads
            .get(&spec.component)
            .ok_or_else(|| format!("no payload for {}", spec.component.id()))?;
        fs::write(target, data).map_err(|e| format!("write failed: {e}"))
    }
}

fn spec_for<'a>(specs: &'a [ComponentSpec], component: Component) -> &'a ComponentSpec {
    specs
        .iter()
        .find(|spec| spec.component == component)
        .expect("spec for component")
}

fn total_bytes(payloads: &BTreeMap<Component, Vec<u8>>) -> u64 {
    payloads.values().map(|data| data.len() as u64).sum()
}

fn packs_elements(state: app::State) -> Vec<rune::ElementInfo> {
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

fn text_for(elements: &[rune::ElementInfo], key: &str) -> String {
    let values: Vec<String> = elements
        .iter()
        .filter(|el| el.key.as_deref() == Some(key))
        .map(|el| el.text.clone().unwrap_or_default())
        .collect();
    assert!(!values.is_empty(), "missing element key {key}");
    values.join("\n")
}

// Expected numbers: 1 focusable enabled repair-button in the Packs tree; one
// click calls app::repair_action and stores 1 status/error pair in PacksUi.
#[test]
fn packs_tree_has_focusable_wired_repair_button() {
    let state = app::State::demo(app::Page::Packs, app::Stage::Empty);
    let elements = packs_elements(state.clone());
    let button = elements
        .iter()
        .find(|el| el.key.as_deref() == Some("repair-button"))
        .expect("repair-button element");
    assert_eq!(button.role, "button");
    assert!(button.focusable, "repair-button must be focusable");
    assert!(!button.disabled, "repair-button must be enabled");
    assert_eq!(text_for(&elements, "repair-button"), "Reparieren");

    let text = rune::text::TextSystem::for_window(theme::FONT_BYTES, theme::FONT_FAMILIES);
    let mut rt: rune::Runtime<app::State> = rune::Runtime::with_text(
        state,
        app::view,
        (1280.0, 800.0),
        rune::Env::new(true, 1.0),
        text,
    );
    rt.frame(0.0);
    rt.click("repair-button");
    assert!(
        rt.state.packs.repair_message.is_some(),
        "repair_action must write a status message"
    );
    assert!(
        rt.state.packs.repair_error.is_some(),
        "production manifest is incomplete, so the click must store an error"
    );
    let elements = packs_elements(rt.state.clone());
    let status = text_for(&elements, "repair-status");
    assert!(status.contains("unvollstaendig") || status.contains("Reparatur fehlgeschlagen"), "{status}");
}

// Expected numbers: 1 corrupt and 5 healthy cached files -> exactly 1 fetch
// call and 1 repaired component in the status including bytes; second run 0
// fetch calls and 0 repaired components.
#[test]
fn corrupt_file_is_repaired_once_and_status_reports_bytes() {
    let dir = temp_dir("corrupt");
    let cache = dir.join("cache");
    let (specs, payloads) = fixture_specs();
    let bytes = total_bytes(&payloads);
    for (component, spec) in specs.iter().map(|spec| (spec.component, spec)) {
        let path = components::component_path(&cache, spec);
        if let Some(parent) = path.parent() {
            fs::create_dir_all(parent).expect("cache dir");
        }
        fs::write(&path, &payloads[&component]).expect("write healthy payload");
    }
    let ffmpeg = spec_for(&specs, Component::Ffmpeg);
    let ffmpeg_path = components::component_path(&cache, ffmpeg);
    let mut bad = fs::read(&ffmpeg_path).expect("read ffmpeg");
    bad[0] ^= 0xff;
    fs::write(&ffmpeg_path, &bad).expect("write corrupt ffmpeg");

    let mut state = app::State::demo(app::Page::Packs, app::Stage::Empty);
    let mut calls = 0;
    {
        let mut fetch = fetch_from(&payloads, &mut calls);
        app::repair_action_with(&mut state, &cache, &specs, &mut fetch);
    }
    assert_eq!(calls, 1, "only the corrupt component may be fetched");
    assert_eq!(state.packs.repair_error, None, "{:?}", state.packs.repair_error);
    let report: &RepairReport = state
        .packs
        .repair_report
        .as_ref()
        .expect("repair report in PacksUi");
    assert_eq!(report.repaired, vec![Component::Ffmpeg]);
    assert_eq!(report.skipped.len(), 5);
    assert_eq!(report.bytes_on_disk, bytes);
    let status = state
        .packs
        .repair_message
        .as_deref()
        .expect("repair status in PacksUi");
    assert!(status.contains("1 repariert"), "{status}");
    assert!(status.contains("ffmpeg"), "{status}");
    assert!(status.contains(&bytes.to_string()), "{status}");

    let elements = packs_elements(state.clone());
    let rendered = text_for(&elements, "repair-status");
    assert_eq!(rendered, status);

    let mut calls = 0;
    {
        let mut fetch = fetch_from(&payloads, &mut calls);
        app::repair_action_with(&mut state, &cache, &specs, &mut fetch);
    }
    assert_eq!(calls, 0, "second run must not fetch");
    let report = state
        .packs
        .repair_report
        .as_ref()
        .expect("repair report after second run");
    assert!(report.repaired.is_empty());
    assert_eq!(report.skipped.len(), 6);
    assert_eq!(report.bytes_on_disk, bytes);
    let status = state
        .packs
        .repair_message
        .as_deref()
        .expect("second status");
    assert!(status.contains("0 repariert"), "{status}");
    assert!(status.contains(&bytes.to_string()), "{status}");

    let _ = fs::remove_dir_all(&dir);
}

// Expected numbers: missing specs and an incomplete production manifest each
// store 1 error status and make 0 fetch calls.
#[test]
fn missing_specs_or_incomplete_manifest_report_error_without_fetch() {
    let dir = temp_dir("errors");
    let cache = dir.join("cache");
    let empty_payloads = BTreeMap::new();
    let mut state = app::State::demo(app::Page::Packs, app::Stage::Empty);
    let mut calls = 0;
    {
        let mut fetch = fetch_from(&empty_payloads, &mut calls);
        app::repair_action_with(&mut state, &cache, &[], &mut fetch);
    }
    assert_eq!(calls, 0, "missing specs must not fetch");
    let err = state.packs.repair_error.as_deref().expect("missing spec error");
    assert!(err.contains("engine"), "{err}");
    assert!(
        state
            .packs
            .repair_message
            .as_deref()
            .unwrap_or("")
            .contains("fehlgeschlagen"),
        "{:?}",
        state.packs.repair_message
    );

    let (specs, _payloads) = fixture_specs();
    let engine = spec_for(&specs, Component::Engine).clone();
    let manifest_path = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("..")
        .join("setup_wizard")
        .join("pipeline_components.json");
    let specs_result = app::repair_specs_from_manifest(&manifest_path, "linux", &engine);
    let err = specs_result
        .clone()
        .expect_err("production manifest entries are incomplete");
    assert!(err.contains("unvollstaendig"), "{err}");
    assert!(err.contains("pipeline-python"), "{err}");

    let mut state = app::State::demo(app::Page::Packs, app::Stage::Empty);
    let mut calls = 0;
    {
        let mut fetch = fetch_from(&empty_payloads, &mut calls);
        app::repair_action_with_spec_result(&mut state, &cache, specs_result, &mut fetch);
    }
    assert_eq!(calls, 0, "manifest error must not fetch");
    let err = state.packs.repair_error.as_deref().expect("manifest error in PacksUi");
    assert!(err.contains("unvollstaendig"), "{err}");
    assert!(err.contains("pipeline-python"), "{err}");
    let status = state.packs.repair_message.as_deref().expect("status line");
    assert!(status.contains("unvollstaendig"), "{status}");
    let elements = packs_elements(state);
    let rendered = text_for(&elements, "repair-status");
    assert!(rendered.contains("unvollstaendig"), "{rendered}");

    let missing = dir.join("missing.json");
    let err = app::repair_specs_from_manifest(&missing, "linux", &engine)
        .expect_err("missing manifest must fail");
    assert!(err.contains("pipeline_components.json"), "{err}");
    let _ = fs::remove_dir_all(&dir);
}
