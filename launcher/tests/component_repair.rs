use std::collections::BTreeMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

use comi_hd_launcher::services::components::{self, Component, ComponentSpec, Status};
use comi_hd_launcher::services::download;

static COUNTER: AtomicU64 = AtomicU64::new(0);

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-repair-{tag}-{}-{}",
        std::process::id(),
        COUNTER.fetch_add(1, Ordering::Relaxed)
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).unwrap();
    dir
}

fn sha_for(data: &[u8]) -> String {
    let dir = temp_dir("sha");
    let path = dir.join("payload.bin");
    fs::write(&path, data).unwrap();
    let sha = download::sha256_file(&path).unwrap();
    let _ = fs::remove_dir_all(&dir);
    sha
}

fn complete_entry(
    id: &str,
    component: &str,
    target_dir: &str,
    file_name: &str,
    url: &str,
    payload: &[u8],
    license: Option<&str>,
) -> String {
    let license_field = match license {
        Some(text) => format!(r#""license":"{text}""#),
        None => r#""license":null"#.to_owned(),
    };
    format!(
        r#"{{
            "id":"{id}",
            "component":"{component}",
            "version":"1.0.0",
            "url":{{"windows":null,"linux":"{url}","macos":null}},
            "bytes":{},
            "sha256":"{}",
            {license_field},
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

fn manifest_json(entries: &[String]) -> String {
    format!(
        r#"{{"schema":1,"components":[{}]}}"#,
        entries.join(",")
    )
}

fn fixture_specs() -> (Vec<ComponentSpec>, BTreeMap<Component, Vec<u8>>) {
    let data: [(Component, &str, &str, &str, &str, &[u8]); 6] = [
        (
            Component::Engine,
            "engine",
            "engine",
            "engine",
            "engine-linux.tar.gz",
            &b"engine-fixture"[..],
        ),
        (
            Component::HdExpress,
            "hd-express",
            "hd-express",
            "hd-express",
            "hd-express-linux.tar.gz",
            &b"hd-express-fixture"[..],
        ),
        (
            Component::Pipeline,
            "pipeline",
            "pipeline",
            "pipeline",
            "pipeline-linux.tar.gz",
            &b"pipeline-fixture"[..],
        ),
        (
            Component::AlphaBleed,
            "alpha-bleed",
            "alpha-bleed",
            "alpha-bleed",
            "alpha-bleed-linux.tar.gz",
            &b"alpha-bleed-fixture"[..],
        ),
        (
            Component::Ffmpeg,
            "ffmpeg",
            "ffmpeg",
            "ffmpeg",
            "ffmpeg-linux.tar.gz",
            &b"ffmpeg-fixture"[..],
        ),
        (
            Component::Videos,
            "videos",
            "videos",
            "videos",
            "videos-linux.tar.gz",
            &b"videos-fixture"[..],
        ),
    ];
    let mut entries = Vec::new();
    let mut payloads = BTreeMap::new();
    for (component, component_name, id, target_dir, file_name, payload) in data {
        let payload = payload.to_vec();
        entries.push(complete_entry(
            id,
            component_name,
            target_dir,
            file_name,
            &format!("https://example.invalid/{file_name}"),
            &payload,
            Some("MIT"),
        ));
        payloads.insert(component, payload);
    }
    let manifest = components::parse_pipeline_components(&manifest_json(&entries)).unwrap();
    let specs = manifest.complete_specs("linux").unwrap();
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

#[test]
fn corrupt_component_is_repaired_and_second_run_loads_nothing() {
    let dir = temp_dir("corrupt");
    let cache = dir.join("cache");
    let (specs, payloads) = fixture_specs();
    let bytes = total_bytes(&payloads);

    let mut calls = 0;
    {
        let mut fetch = fetch_from(&payloads, &mut calls);
        let report = components::repair_all(&cache, &specs, &mut fetch).unwrap();
        assert_eq!(report.repaired.len(), 6);
        assert!(report.skipped.is_empty());
        assert_eq!(report.bytes_on_disk, bytes);
    }
    assert_eq!(calls, 6);

    let ffmpeg = spec_for(&specs, Component::Ffmpeg);
    let ffmpeg_path = components::component_path(&cache, ffmpeg);
    let healthy = fs::read(&ffmpeg_path).unwrap();
    let mut bad = healthy.clone();
    bad[0] ^= 0xff;
    fs::write(&ffmpeg_path, &bad).unwrap();
    assert!(matches!(
        components::status(&cache, ffmpeg),
        Status::Corrupt(_)
    ));

    calls = 0;
    {
        let mut fetch = fetch_from(&payloads, &mut calls);
        let report = components::repair_all(&cache, &specs, &mut fetch).unwrap();
        assert_eq!(report.repaired, vec![Component::Ffmpeg]);
        assert_eq!(report.skipped.len(), 5);
        assert!(!report.skipped.contains(&Component::Ffmpeg));
        assert_eq!(report.bytes_on_disk, bytes);
    }
    assert_eq!(calls, 1);
    assert_eq!(fs::read(&ffmpeg_path).unwrap(), healthy);
    assert_eq!(components::status(&cache, ffmpeg), Status::Present);

    calls = 0;
    {
        let mut fetch = fetch_from(&payloads, &mut calls);
        let report = components::repair_all(&cache, &specs, &mut fetch).unwrap();
        assert!(report.repaired.is_empty());
        assert_eq!(report.skipped.len(), 6);
        assert_eq!(report.bytes_on_disk, bytes);
    }
    assert_eq!(calls, 0);

    let _ = fs::remove_dir_all(&dir);
}

#[test]
fn missing_component_is_fetched() {
    let dir = temp_dir("missing");
    let cache = dir.join("cache");
    let (specs, payloads) = fixture_specs();
    let bytes = total_bytes(&payloads);

    let mut calls = 0;
    {
        let mut fetch = fetch_from(&payloads, &mut calls);
        components::repair_all(&cache, &specs, &mut fetch).unwrap();
    }
    let express = spec_for(&specs, Component::HdExpress);
    let express_path = components::component_path(&cache, express);
    fs::remove_file(&express_path).unwrap();
    assert_eq!(components::status(&cache, express), Status::Missing);

    calls = 0;
    {
        let mut fetch = fetch_from(&payloads, &mut calls);
        let report = components::repair_all(&cache, &specs, &mut fetch).unwrap();
        assert_eq!(report.repaired, vec![Component::HdExpress]);
        assert_eq!(report.skipped.len(), 5);
        assert_eq!(report.bytes_on_disk, bytes);
    }
    assert_eq!(calls, 1);
    assert_eq!(fs::read(&express_path).unwrap(), payloads[&Component::HdExpress]);
    assert_eq!(components::status(&cache, express), Status::Present);

    let _ = fs::remove_dir_all(&dir);
}

#[test]
fn fetch_failure_leaves_corrupt_file_untouched_and_returns_err() {
    let dir = temp_dir("fetch-fail");
    let cache = dir.join("cache");
    let (specs, payloads) = fixture_specs();

    let mut calls = 0;
    {
        let mut fetch = fetch_from(&payloads, &mut calls);
        components::repair_all(&cache, &specs, &mut fetch).unwrap();
    }

    let engine = spec_for(&specs, Component::Engine);
    let path = components::component_path(&cache, engine);
    let healthy = fs::read(&path).unwrap();
    let mut bad = healthy.clone();
    bad[0] ^= 0xff;
    fs::write(&path, &bad).unwrap();
    assert!(matches!(
        components::status(&cache, engine),
        Status::Corrupt(_)
    ));

    let mut calls = 0;
    {
        let mut failing = |_spec: &ComponentSpec, _target: &Path| -> Result<(), String> {
            calls += 1;
            Err("offline".to_owned())
        };
        let err = components::repair_all(&cache, &specs, &mut failing).unwrap_err();
        assert!(err.contains("offline"), "{err}");
        assert!(err.contains("engine"), "{err}");
    }
    assert_eq!(calls, 1);
    assert_eq!(fs::read(&path).unwrap(), bad);
    assert!(matches!(
        components::status(&cache, engine),
        Status::Corrupt(_)
    ));
    let tmp = path.with_file_name("engine-linux.tar.gz.download");
    assert!(!tmp.exists());

    let _ = fs::remove_dir_all(&dir);
}
