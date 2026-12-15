//! On-Demand-Komponenten: Bedarf je Funktion, versionierter Cache, SHA-256-Pruefung,
//! Reparatur, Belegungsanzeige. Keine Komponente liegt im Launcher-Binary oder Release.

use std::collections::BTreeMap;
use std::path::{Path, PathBuf};

use super::download::sha256_file;

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Component {
    Engine,
    HdExpress,
    Pipeline,
    AlphaBleed,
    Ffmpeg,
    Videos,
}

impl Component {
    pub const ALL: [Component; 6] = [
        Component::Engine,
        Component::HdExpress,
        Component::Pipeline,
        Component::AlphaBleed,
        Component::Ffmpeg,
        Component::Videos,
    ];

    pub fn id(self) -> &'static str {
        match self {
            Component::Engine => "engine",
            Component::HdExpress => "hd-express",
            Component::Pipeline => "full-pipeline",
            Component::AlphaBleed => "alpha-bleed",
            Component::Ffmpeg => "ffmpeg",
            Component::Videos => "videos",
        }
    }

    pub fn parse(id: &str) -> Option<Component> {
        Component::ALL.into_iter().find(|c| c.id() == id)
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Feature {
    BaseEngine,
    ExpressHd,
    FullPipeline,
    AlphaBleed,
    MusicFfmpeg,
    Videos,
}

impl Feature {
    pub const ALL: [Feature; 6] = [
        Feature::BaseEngine,
        Feature::ExpressHd,
        Feature::FullPipeline,
        Feature::AlphaBleed,
        Feature::MusicFfmpeg,
        Feature::Videos,
    ];

    pub fn id(self) -> &'static str {
        match self {
            Feature::BaseEngine => "base-engine",
            Feature::ExpressHd => "express-hd",
            Feature::FullPipeline => "full-pipeline",
            Feature::AlphaBleed => "alpha-bleed",
            Feature::MusicFfmpeg => "music-ffmpeg",
            Feature::Videos => "videos",
        }
    }

    pub fn needs(self) -> &'static [Component] {
        match self {
            Feature::BaseEngine => &[Component::Engine],
            Feature::ExpressHd => &[Component::Engine, Component::HdExpress],
            Feature::FullPipeline => &[
                Component::Engine,
                Component::Pipeline,
                Component::AlphaBleed,
            ],
            Feature::AlphaBleed => &[Component::AlphaBleed],
            Feature::MusicFfmpeg => &[Component::Ffmpeg],
            Feature::Videos => &[Component::Videos],
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ComponentSpec {
    pub component: Component,
    pub version: String,
    pub file_name: String,
    pub url: String,
    pub size: u64,
    pub sha256: String,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Status {
    Present,
    Missing,
    Corrupt(String),
    Outdated { have: String },
}

impl Status {
    pub fn id(&self) -> &'static str {
        match self {
            Status::Present => "present",
            Status::Missing => "missing",
            Status::Corrupt(_) => "corrupt",
            Status::Outdated { .. } => "outdated",
        }
    }
}

pub fn default_cache_dir() -> Option<PathBuf> {
    if cfg!(target_os = "windows") {
        std::env::var_os("LOCALAPPDATA")
            .map(|d| PathBuf::from(d).join("comi-hd-launcher").join("cache"))
    } else if cfg!(target_os = "macos") {
        std::env::var_os("HOME")
            .map(|h| PathBuf::from(h).join("Library").join("Caches").join("comi-hd-launcher"))
    } else {
        if let Some(dir) = std::env::var_os("XDG_CACHE_HOME") {
            if !dir.is_empty() {
                return Some(PathBuf::from(dir).join("comi-hd-launcher"));
            }
        }
        std::env::var_os("HOME").map(|h| PathBuf::from(h).join(".cache").join("comi-hd-launcher"))
    }
}

/// Versioned cache path: `<cache>/<component>/<version>/<file>`.
pub fn component_path(cache_dir: &Path, spec: &ComponentSpec) -> PathBuf {
    cache_dir
        .join(spec.component.id())
        .join(&spec.version)
        .join(&spec.file_name)
}

pub fn status(cache_dir: &Path, spec: &ComponentSpec) -> Status {
    let path = component_path(cache_dir, spec);
    let Ok(meta) = std::fs::metadata(&path) else {
        // another version present?
        let base = cache_dir.join(spec.component.id());
        if let Ok(entries) = std::fs::read_dir(&base) {
            for entry in entries.flatten() {
                if entry.path().is_dir() && entry.file_name() != spec.version.as_str() {
                    return Status::Outdated {
                        have: entry.file_name().to_string_lossy().into_owned(),
                    };
                }
            }
        }
        return Status::Missing;
    };
    if meta.len() != spec.size {
        return Status::Corrupt(format!(
            "size {} instead of {}",
            meta.len(),
            spec.size
        ));
    }
    match sha256_file(&path) {
        Ok(actual) if actual == spec.sha256 => Status::Present,
        Ok(actual) => Status::Corrupt(format!("sha256 {actual} instead of {}", spec.sha256)),
        Err(e) => Status::Corrupt(e),
    }
}

pub fn usage_bytes(cache_dir: &Path, specs: &[ComponentSpec]) -> u64 {
    specs
        .iter()
        .filter_map(|spec| std::fs::metadata(component_path(cache_dir, spec)).ok())
        .map(|m| m.len())
        .sum()
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EnsureOutcome {
    pub downloaded: Vec<Component>,
    pub skipped: Vec<Component>,
    pub bytes_on_disk: u64,
}

fn spec_for<'a>(specs: &'a [ComponentSpec], component: Component) -> Result<&'a ComponentSpec, String> {
    specs
        .iter()
        .find(|s| s.component == component)
        .ok_or_else(|| format!("no spec for component {}", component.id()))
}

/// Makes sure every component the feature needs is present and intact.
/// `fetch(spec, target)` downloads into `target`; it is only called for missing,
/// corrupt or outdated components.
pub fn ensure_feature(
    cache_dir: &Path,
    feature: Feature,
    specs: &[ComponentSpec],
    fetch: &mut dyn FnMut(&ComponentSpec, &Path) -> Result<(), String>,
) -> Result<EnsureOutcome, String> {
    let mut needed: Vec<Component> = feature.needs().to_vec();
    needed.sort();
    needed.dedup();
    let mut downloaded = Vec::new();
    let mut skipped = Vec::new();
    for component in needed {
        let spec = spec_for(specs, component)?;
        let status = status(cache_dir, spec);
        match status {
            Status::Present => {
                skipped.push(component);
                continue;
            }
            Status::Missing | Status::Corrupt(_) | Status::Outdated { .. } => {}
        }
        let target = component_path(cache_dir, spec);
        if let Some(parent) = target.parent() {
            std::fs::create_dir_all(parent)
                .map_err(|e| format!("cannot create {}: {e}", parent.display()))?;
        }
        let tmp = target.with_file_name(format!("{}.download", spec.file_name));
        let _ = std::fs::remove_file(&tmp);
        fetch(spec, &tmp).map_err(|err| {
            format!(
                "component {} for feature {}: {err}",
                component.id(),
                feature.id()
            )
        })?;
        let meta = std::fs::metadata(&tmp).map_err(|e| {
            format!("component {}: download missing: {e}", component.id())
        })?;
        if meta.len() != spec.size {
            let _ = std::fs::remove_file(&tmp);
            return Err(format!(
                "component {}: size {} instead of {}",
                component.id(),
                meta.len(),
                spec.size
            ));
        }
        let actual = sha256_file(&tmp).map_err(|e| {
            let _ = std::fs::remove_file(&tmp);
            format!("component {}: {e}", component.id())
        })?;
        if actual != spec.sha256 {
            let _ = std::fs::remove_file(&tmp);
            return Err(format!(
                "component {}: sha256 {actual} instead of {}",
                component.id(),
                spec.sha256
            ));
        }
        std::fs::rename(&tmp, &target).map_err(|e| {
            format!("component {}: cannot move into cache: {e}", component.id())
        })?;
        downloaded.push(component);
    }
    Ok(EnsureOutcome {
        downloaded,
        skipped,
        bytes_on_disk: usage_bytes(cache_dir, specs),
    })
}

pub fn status_report(cache_dir: &Path, specs: &[ComponentSpec]) -> BTreeMap<String, String> {
    specs
        .iter()
        .map(|spec| {
            let st = status(cache_dir, spec);
            let text = match &st {
                Status::Corrupt(reason) => format!("corrupt ({reason})"),
                _ => st.id().to_owned(),
            };
            (spec.component.id().to_owned(), text)
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn temp_dir(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("comi-hd-comp-{tag}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        dir
    }

    fn sha(data: &[u8]) -> String {
        let path = std::env::temp_dir().join(format!(
            "comi-hd-comp-sha-{}-{}",
            std::process::id(),
            data.len()
        ));
        std::fs::write(&path, data).unwrap();
        let out = sha256_file(&path).unwrap();
        let _ = std::fs::remove_file(&path);
        out
    }

    fn spec(component: Component, payload: &[u8]) -> ComponentSpec {
        ComponentSpec {
            component,
            version: "1.0".to_owned(),
            file_name: format!("{}.bin", component.id()),
            url: format!("https://example.invalid/{}.bin", component.id()),
            size: payload.len() as u64,
            sha256: sha(payload),
        }
    }

    fn fetch_payloads(payloads: &BTreeMap<Component, Vec<u8>>) -> impl FnMut(&ComponentSpec, &Path) -> Result<(), String> + '_ {
        let mut calls = 0;
        move |spec: &ComponentSpec, target: &Path| {
            calls += 1;
            let _ = calls;
            let data = payloads
                .get(&spec.component)
                .ok_or_else(|| format!("no payload for {}", spec.component.id()))?;
            std::fs::write(target, data).map_err(|e| format!("write failed: {e}"))
        }
    }

    #[test]
    fn only_needed_component_is_fetched_and_second_call_fetches_nothing() {
        let dir = temp_dir("need");
        let cache = dir.join("cache");
        let engine = vec![1u8; 16];
        let ffmpeg = vec![2u8; 24];
        let hd = vec![3u8; 12];
        let specs = vec![
            spec(Component::Engine, &engine),
            spec(Component::Ffmpeg, &ffmpeg),
            spec(Component::HdExpress, &hd),
        ];
        let payloads: BTreeMap<Component, Vec<u8>> = [
            (Component::Engine, engine.clone()),
            (Component::Ffmpeg, ffmpeg.clone()),
            (Component::HdExpress, hd.clone()),
        ]
        .into_iter()
        .collect();

        let mut fetcher = fetch_payloads(&payloads);
        let first = ensure_feature(&cache, Feature::MusicFfmpeg, &specs, &mut fetcher).unwrap();
        assert_eq!(first.downloaded, vec![Component::Ffmpeg]);
        assert!(first.skipped.is_empty());
        assert_eq!(first.bytes_on_disk, ffmpeg.len() as u64);
        assert!(component_path(&cache, &specs[1]).is_file());
        assert!(!component_path(&cache, &specs[0]).exists());
        assert!(!component_path(&cache, &specs[2]).exists());

        let second = ensure_feature(&cache, Feature::MusicFfmpeg, &specs, &mut fetcher).unwrap();
        assert!(second.downloaded.is_empty());
        assert_eq!(second.skipped, vec![Component::Ffmpeg]);

        let express = ensure_feature(&cache, Feature::ExpressHd, &specs, &mut fetcher).unwrap();
        assert_eq!(
            express.downloaded,
            vec![Component::Engine, Component::HdExpress]
        );
        assert!(express.skipped.is_empty());
        let report = status_report(&cache, &specs);
        assert_eq!(report["engine"], "present");
        assert_eq!(report["hd-express"], "present");
        assert_eq!(report["ffmpeg"], "present");
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn manipulated_file_is_corrupt_and_reloaded() {
        let dir = temp_dir("corrupt");
        let cache = dir.join("cache");
        let payload = vec![9u8; 32];
        let specs = vec![spec(Component::Ffmpeg, &payload)];
        let payloads: BTreeMap<Component, Vec<u8>> =
            [(Component::Ffmpeg, payload.clone())].into_iter().collect();
        let mut fetcher = fetch_payloads(&payloads);
        ensure_feature(&cache, Feature::MusicFfmpeg, &specs, &mut fetcher).unwrap();

        // tamper with same length
        let path = component_path(&cache, &specs[0]);
        let mut bad = payload.clone();
        bad[0] ^= 0xff;
        std::fs::write(&path, bad).unwrap();
        assert!(matches!(status(&cache, &specs[0]), Status::Corrupt(_)));

        let outcome = ensure_feature(&cache, Feature::MusicFfmpeg, &specs, &mut fetcher).unwrap();
        assert_eq!(outcome.downloaded, vec![Component::Ffmpeg]);
        assert_eq!(std::fs::read(&path).unwrap(), payload);
        assert_eq!(status(&cache, &specs[0]), Status::Present);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn offline_works_with_cache_and_reports_need_without() {
        let dir = temp_dir("offline");
        let cache = dir.join("cache");
        let payload = vec![5u8; 20];
        let specs = vec![spec(Component::Ffmpeg, &payload)];
        let payloads: BTreeMap<Component, Vec<u8>> =
            [(Component::Ffmpeg, payload.clone())].into_iter().collect();
        let mut online = fetch_payloads(&payloads);

        // no component, no network -> clear message with component and feature
        let mut offline = |_spec: &ComponentSpec, _target: &Path| -> Result<(), String> {
            Err("offline".to_owned())
        };
        let err = ensure_feature(&cache, Feature::MusicFfmpeg, &specs, &mut offline).unwrap_err();
        assert!(err.contains("ffmpeg"), "{err}");
        assert!(err.contains("music-ffmpeg"), "{err}");
        assert!(err.contains("offline"), "{err}");

        // fill cache, then go offline -> works
        ensure_feature(&cache, Feature::MusicFfmpeg, &specs, &mut online).unwrap();
        let ok = ensure_feature(&cache, Feature::MusicFfmpeg, &specs, &mut offline).unwrap();
        assert!(ok.downloaded.is_empty());
        assert_eq!(ok.skipped, vec![Component::Ffmpeg]);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn outdated_version_is_detected_and_replaced() {
        let dir = temp_dir("outdated");
        let cache = dir.join("cache");
        let old = vec![1u8; 10];
        let new = vec![2u8; 10];
        let old_spec = spec(Component::Ffmpeg, &old);
        let mut new_spec = spec(Component::Ffmpeg, &new);
        new_spec.version = "2.0".to_owned();
        let payloads_old: BTreeMap<Component, Vec<u8>> =
            [(Component::Ffmpeg, old.clone())].into_iter().collect();
        let mut fetcher_old = fetch_payloads(&payloads_old);
        ensure_feature(&cache, Feature::MusicFfmpeg, &[old_spec.clone()], &mut fetcher_old).unwrap();
        let payloads: BTreeMap<Component, Vec<u8>> =
            [(Component::Ffmpeg, new.clone())].into_iter().collect();
        let mut fetcher = fetch_payloads(&payloads);
        assert_eq!(
            status(&cache, &new_spec),
            Status::Outdated { have: "1.0".to_owned() }
        );
        let outcome = ensure_feature(&cache, Feature::MusicFfmpeg, &[new_spec.clone()], &mut fetcher).unwrap();
        assert_eq!(outcome.downloaded, vec![Component::Ffmpeg]);
        assert_eq!(status(&cache, &new_spec), Status::Present);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn launcher_folder_ships_no_python_tools_models_or_ffmpeg() {
        let root = PathBuf::from(env!("CARGO_MANIFEST_DIR"));
        let forbidden_ext = ["py", "pth", "pt", "onnx", "gguf", "exe"];
        let mut stack = vec![root.clone()];
        while let Some(dir) = stack.pop() {
            for entry in std::fs::read_dir(&dir).unwrap().flatten() {
                let path = entry.path();
                if path.file_name().and_then(|n| n.to_str()) == Some("target") {
                    continue;
                }
                if path.is_dir() {
                    stack.push(path);
                    continue;
                }
                let name = path
                    .file_name()
                    .and_then(|n| n.to_str())
                    .unwrap_or("")
                    .to_lowercase();
                let ext = path
                    .extension()
                    .and_then(|e| e.to_str())
                    .unwrap_or("")
                    .to_lowercase();
                assert!(
                    !forbidden_ext.contains(&ext.as_str()),
                    "forbidden file in launcher package: {}",
                    path.display()
                );
                assert!(
                    !name.contains("ffmpeg") && !name.contains("esrgan") && !name.contains("ncnn"),
                    "tool binary in launcher package: {}",
                    path.display()
                );
            }
        }
    }
}
