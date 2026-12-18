use std::fs;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

use comi_hd_launcher::services::components::{
    self, Component, ComponentSpec, EntryStatus, Feature,
};
use comi_hd_launcher::services::download;

static COUNTER: AtomicU64 = AtomicU64::new(0);

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "comi-hd-pipe-{tag}-{}-{}",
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
    file_name: Option<&str>,
    url: &str,
    payload: &[u8],
    license: Option<&str>,
) -> String {
    let file_field = match file_name {
        Some(name) => format!(r#","file_name":"{name}""#),
        None => String::new(),
    };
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
            "target_dir":"{target_dir}"{file_field},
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

fn engine_spec(payload: &[u8]) -> ComponentSpec {
    ComponentSpec {
        component: Component::Engine,
        version: "1.0.0".to_owned(),
        file_name: "engine-linux.tar.gz".to_owned(),
        url: "https://example.invalid/engine-linux.tar.gz".to_owned(),
        size: payload.len() as u64,
        sha256: sha_for(payload),
        entry_id: String::new(),
        target_dir: String::new(),
    }
}

#[test]
fn production_manifest_loads_and_marks_incomplete_entries() {
    let path = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("..")
        .join("setup_wizard")
        .join("pipeline_components.json");
    let manifest = components::load_pipeline_components_file(&path)
        .expect("pipeline_components.json must load");
    assert_eq!(manifest.schema, 1);
    for id in [
        "pipeline-python",
        "pipeline-code",
        "nutcracker",
        "realesrgan-ncnn-vulkan",
        "realesrgan-model-x4plus",
        "alpha-bleed-model",
        "torch",
        "ffmpeg",
        "kaggle-cli",
    ] {
        assert!(manifest.entry(id).is_some(), "missing manifest id {id}");
    }
    for entry in &manifest.entries {
        if entry.id == "alpha-bleed-model" {
            assert_eq!(entry.status, EntryStatus::Complete);
            assert!(entry.missing_fields().is_empty());
            let spec = entry.to_spec("linux").expect("verified model spec");
            assert_eq!(spec.size, 17938799);
            assert_eq!(spec.version, "0.2.2.4");
            assert_eq!(spec.file_name, "RealESRGAN_x4plus_anime_6B.pth");
            continue;
        }
        assert!(entry.is_incomplete(), "{} must be incomplete", entry.id);
        assert_eq!(entry.status, EntryStatus::Incomplete);
        assert!(
            !entry.missing_fields().is_empty(),
            "{} must list missing fields",
            entry.id
        );
        let err = entry.to_spec("linux").unwrap_err();
        assert!(err.contains("unvollstaendig"), "{err}");
    }
    let x4 = manifest.entry("realesrgan-model-x4plus").unwrap();
    assert_eq!(
        x4.sha256.as_deref(),
        Some("4fa0d38905f75ac06eb49a7951b426670021be3018265fd191d2125df9d682f1")
    );
    assert_eq!(x4.file_name.as_deref(), Some("RealESRGAN_x4plus.pth"));
    let anime = manifest.entry("alpha-bleed-model").unwrap();
    assert_eq!(
        anime.sha256.as_deref(),
        Some("f872d837d3c90ed2e05227bed711af5671a6fd1c9f7d7e91c911a61f155e99da")
    );
    assert_eq!(
        anime.file_name.as_deref(),
        Some("RealESRGAN_x4plus_anime_6B.pth")
    );
    assert_eq!(anime.bytes, Some(17938799));
    assert_eq!(anime.version.as_deref(), Some("0.2.2.4"));
    assert_eq!(anime.license.as_deref(), Some("BSD-3-Clause"));
    assert_eq!(
        anime.url_for("linux"),
        Some("https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.2.4/RealESRGAN_x4plus_anime_6B.pth")
    );
    assert_eq!(manifest.entry("kaggle-cli").unwrap().optional, true);
    assert_eq!(manifest.entry("ffmpeg").unwrap().component, Component::Ffmpeg);
    assert_eq!(anime.component, Component::AlphaBleed);
    assert_eq!(
        manifest.entry("pipeline-python").unwrap().component,
        Component::Pipeline
    );
}

#[test]
fn wrong_hash_fails_download() {
    let dir = temp_dir("badhash");
    let cache = dir.join("cache");
    let payload = b"ffmpeg-fixture-payload".to_vec();
    let actual_sha = sha_for(&payload);
    let wrong_sha = "0".repeat(64);
    let entry = complete_entry(
        "ffmpeg",
        "ffmpeg",
        "ffmpeg",
        Some("ffmpeg-linux.zip"),
        "https://example.invalid/ffmpeg-linux.zip",
        &payload,
        Some("LGPL-2.1-or-later"),
    )
    .replace(actual_sha.as_str(), wrong_sha.as_str());
    let manifest =
        components::parse_pipeline_components(&manifest_json(&[entry])).unwrap();
    let specs = components::feature_specs(&manifest, Feature::MusicFfmpeg, "linux", &[])
        .expect("complete manifest yields specs");
    let mut fetch = |_spec: &ComponentSpec, target: &Path| fs::write(target, &payload)
        .map_err(|e| format!("write failed: {e}"));
    let err = components::ensure_feature(&cache, Feature::MusicFfmpeg, &specs, &mut fetch)
        .unwrap_err();
    assert!(err.contains("sha256"), "{err}");
    assert!(err.contains("ffmpeg"), "{err}");
    assert!(!components::component_path(&cache, &specs[0]).exists());
    let _ = fs::remove_dir_all(&dir);
}

#[test]
fn license_required_component_missing_fails() {
    let payload = b"pipeline-fixture".to_vec();
    let no_license = complete_entry(
        "pipeline-code",
        "pipeline",
        "pipeline/code",
        None,
        "https://example.invalid/pipeline-code.zip",
        &payload,
        None,
    );
    let err = components::parse_pipeline_components(&manifest_json(&[no_license]))
        .unwrap_err();
    assert!(err.contains("license"), "{err}");

    let with_license = complete_entry(
        "pipeline-code",
        "pipeline",
        "pipeline/code",
        None,
        "https://example.invalid/pipeline-code.zip",
        &payload,
        Some("GPL-3.0-or-later"),
    );
    let manifest =
        components::parse_pipeline_components(&manifest_json(&[with_license])).unwrap();
    let specs = components::feature_specs(&manifest, Feature::AlphaBleed, "linux", &[])
        .expect("no alpha-bleed entry is skipped here");
    let dir = temp_dir("license");
    let cache = dir.join("cache");
    let mut fetch = |_spec: &ComponentSpec, _target: &Path| -> Result<(), String> {
        Err("should not be called".to_owned())
    };
    let err =
        components::ensure_feature(&cache, Feature::AlphaBleed, &specs, &mut fetch).unwrap_err();
    assert!(err.contains("alpha-bleed"), "{err}");
    let _ = fs::remove_dir_all(&dir);
}

#[test]
fn fixture_download_lands_in_expected_target_dir() {
    let dir = temp_dir("download");
    let cache = dir.join("cache");
    let engine_payload = b"engine-fixture".to_vec();
    let python_payload = b"python-runtime-fixture".to_vec();
    let model_payload = b"alpha-bleed-model-fixture".to_vec();
    let entries = [
        complete_entry(
            "pipeline-python",
            "pipeline",
            "pipeline/python",
            None,
            "https://example.invalid/python-runtime.tar.gz",
            &python_payload,
            Some("PSF-2.0"),
        ),
        complete_entry(
            "alpha-bleed-model",
            "alpha-bleed",
            "models",
            Some("RealESRGAN_x4plus_anime_6B.pth"),
            "https://example.invalid/RealESRGAN_x4plus_anime_6B.pth",
            &model_payload,
            Some("BSD-3-Clause"),
        ),
    ];
    let manifest =
        components::parse_pipeline_components(&manifest_json(&entries)).unwrap();
    let engine = engine_spec(&engine_payload);
    let specs = components::feature_specs(
        &manifest,
        Feature::FullPipeline,
        "linux",
        std::slice::from_ref(&engine),
    )
    .unwrap();
    assert_eq!(specs.len(), 3);
    let mut fetch = |spec: &ComponentSpec, target: &Path| -> Result<(), String> {
        let data = match spec.url.as_str() {
            "https://example.invalid/engine-linux.tar.gz" => &engine_payload,
            "https://example.invalid/python-runtime.tar.gz" => &python_payload,
            "https://example.invalid/RealESRGAN_x4plus_anime_6B.pth" => &model_payload,
            other => return Err(format!("unexpected url {other}")),
        };
        fs::write(target, data).map_err(|e| format!("write failed: {e}"))
    };
    let outcome =
        components::ensure_feature(&cache, Feature::FullPipeline, &specs, &mut fetch).unwrap();
    assert!(outcome.downloaded.contains(&Component::Engine));
    assert!(outcome.downloaded.contains(&Component::Pipeline));
    assert!(outcome.downloaded.contains(&Component::AlphaBleed));
    let python_path = cache
        .join("pipeline/python")
        .join("1.0.0")
        .join("python-runtime.tar.gz");
    assert!(python_path.is_file(), "{}", python_path.display());
    assert_eq!(fs::read(&python_path).unwrap(), python_payload);
    let model_path = cache
        .join("models")
        .join("1.0.0")
        .join("RealESRGAN_x4plus_anime_6B.pth");
    assert!(model_path.is_file(), "{}", model_path.display());
    assert_eq!(fs::read(&model_path).unwrap(), model_payload);
    let report = components::status_report(&cache, &specs);
    assert_eq!(report["pipeline-python"], "present");
    assert_eq!(report["alpha-bleed-model"], "present");
    assert_eq!(report["engine"], "present");
    let _ = fs::remove_dir_all(&dir);
}

#[test]
fn offline_state_reports_missing_components() {
    let dir = temp_dir("offline");
    let cache = dir.join("cache");
    let payload = b"ffmpeg-offline-fixture".to_vec();
    let entry = complete_entry(
        "ffmpeg",
        "ffmpeg",
        "ffmpeg",
        None,
        "https://example.invalid/ffmpeg-linux.zip",
        &payload,
        Some("LGPL-2.1-or-later"),
    );
    let manifest =
        components::parse_pipeline_components(&manifest_json(&[entry])).unwrap();
    let specs = components::feature_specs(&manifest, Feature::MusicFfmpeg, "linux", &[]).unwrap();
    let report = components::status_report(&cache, &specs);
    assert_eq!(report["ffmpeg"], "missing");
    let manifest_report = manifest.status_report(&cache, "linux");
    assert_eq!(manifest_report["ffmpeg"], "missing");
    let mut offline = |_spec: &ComponentSpec, _target: &Path| -> Result<(), String> {
        Err("offline".to_owned())
    };
    let err = components::ensure_feature(&cache, Feature::MusicFfmpeg, &specs, &mut offline)
        .unwrap_err();
    assert!(err.contains("ffmpeg"), "{err}");
    assert!(err.contains("music-ffmpeg"), "{err}");
    assert!(err.contains("offline"), "{err}");
    let _ = fs::remove_dir_all(&dir);
}

#[test]
fn incomplete_entry_is_not_silently_installable() {
    let path = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("..")
        .join("setup_wizard")
        .join("pipeline_components.json");
    let manifest = components::load_pipeline_components_file(&path).unwrap();
    let engine = engine_spec(b"engine");
    let err = components::feature_specs(
        &manifest,
        Feature::FullPipeline,
        "linux",
        std::slice::from_ref(&engine),
    )
    .unwrap_err();
    assert!(err.contains("unvollstaendig"), "{err}");
    assert!(err.contains("pipeline-python"), "{err}");

    let dir = temp_dir("incomplete-status");
    let report = manifest.status_report(&dir.join("cache"), "linux");
    for entry in &manifest.entries {
        if entry.id == "alpha-bleed-model" {
            assert_eq!(report[&entry.id], "missing");
            continue;
        }
        assert_eq!(report[&entry.id], "unvollstaendig");
    }
    let _ = fs::remove_dir_all(&dir);
}
