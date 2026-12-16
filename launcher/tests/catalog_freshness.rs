use std::fs;
use std::path::PathBuf;

use comi_hd_launcher::services::catalog;
use comi_hd_launcher::services::engine_versions;
use comi_hd_launcher::services::json::{self, Json};
use comi_hd_launcher::services::manifest::parse_release;

fn repo_path(rel: &str) -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("..")
        .join(rel)
}

fn read_fixture(rel: &str) -> String {
    fs::read_to_string(repo_path(rel)).unwrap_or_else(|e| panic!("fixture {rel}: {e}"))
}

struct RecipeEntry {
    tag: String,
    url: String,
    size: u64,
    sha256: String,
}

fn parse_recipe(text: &str) -> Vec<RecipeEntry> {
    let mut out = Vec::new();
    for raw in text.lines() {
        let line = raw.trim();
        if line.is_empty() || line.starts_with('#') {
            continue;
        }
        let parts: Vec<&str> = line.split('|').map(str::trim).collect();
        assert_eq!(parts.len(), 5, "recipe line must have 5 fields: {line}");
        out.push(RecipeEntry {
            tag: parts[0].to_owned(),
            url: parts[2].to_owned(),
            size: parts[3].parse().expect("recipe size"),
            sha256: parts[4].to_owned(),
        });
    }
    out
}

fn engine_tag(tag: &str) -> bool {
    tag.starts_with('v')
        && tag[1..].split('.').all(|part| !part.is_empty() && part.chars().all(|c| c.is_ascii_digit()))
}

fn asset_sha256(asset: &Json) -> Option<String> {
    if let Some(digest) = asset.str_field("digest") {
        if let Some((kind, value)) = digest.split_once(':') {
            if kind.eq_ignore_ascii_case("sha256") {
                return Some(value.to_ascii_lowercase());
            }
        }
    }
    asset.str_field("sha256").map(str::to_ascii_lowercase)
}

fn check_freshness(
    releases: &[Json],
    catalog_text: &str,
    recipe_text: &str,
    engine_catalog_text: &str,
) -> Result<(), String> {
    let hd_catalog = catalog::parse_catalog(catalog_text)?;
    let engine_catalog = engine_versions::parse_catalog(engine_catalog_text)?;
    let recipe = parse_recipe(recipe_text);
    let mut errors = Vec::new();

    for release in releases {
        let Some(tag) = release.str_field("tag_name") else {
            errors.push("release fixture entry without tag_name".to_owned());
            continue;
        };
        if let Some(version) = tag.strip_prefix("hd_assets_v") {
            if hd_catalog.version(version).is_none() {
                errors.push(format!(
                    "HD release {tag} is missing from hd_versions.json catalog"
                ));
            }
        } else if engine_tag(tag) && engine_catalog.release(tag).is_none() {
            errors.push(format!(
                "Engine release {tag} is missing from engine_versions.json catalog"
            ));
        }
    }

    for entry in &recipe {
        let Some(release) = releases.iter().find(|rel| {
            rel.str_field("tag_name") == Some(entry.tag.as_str())
        }) else {
            errors.push(format!(
                "recipe {} points to missing release/asset {}",
                entry.tag, entry.url
            ));
            continue;
        };
        let assets = release
            .get("assets")
            .and_then(|value| value.arr().ok())
            .unwrap_or(&[]);
        let Some(asset) = assets.iter().find(|asset| {
            asset.str_field("browser_download_url") == Some(entry.url.as_str())
                || asset.str_field("url") == Some(entry.url.as_str())
        }) else {
            errors.push(format!(
                "recipe {} points to missing asset {}",
                entry.tag, entry.url
            ));
            continue;
        };
        if asset.num_field("size") != Some(entry.size as f64) {
            errors.push(format!(
                "recipe {} asset size mismatch: recipe={} github={:?}",
                entry.tag,
                entry.size,
                asset.num_field("size")
            ));
        }
        match asset_sha256(asset) {
            Some(sha) if sha == entry.sha256 => {}
            Some(sha) => errors.push(format!(
                "recipe {} asset sha256 mismatch: recipe={} github={sha}",
                entry.tag, entry.sha256
            )),
            None => errors.push(format!(
                "recipe {} asset {} has no sha256 metadata",
                entry.tag, entry.url
            )),
        }
    }

    if errors.is_empty() {
        Ok(())
    } else {
        Err(errors.join("\n"))
    }
}

fn releases_fixture() -> Vec<Json> {
    let root = json::parse(&read_fixture("tests/data/github_releases_fixture.json"))
        .expect("release fixture json");
    root.arr().expect("release fixture array").to_vec()
}

fn append_release(releases: &mut Vec<Json>, object: &str) {
    releases.push(json::parse(object).expect("new fixture release"));
}

fn fixtures() -> (String, String, String) {
    (
        read_fixture("hd_versions.json"),
        read_fixture("scripts/patches_manifest.txt"),
        read_fixture("tests/data/engine_versions_fixture.json")
            .replace("__BASE__", "https://example.invalid"),
    )
}

#[test]
fn current_catalog_matches_releases_recipe_and_engine_catalog() {
    let (catalog_text, recipe_text, engine_text) = fixtures();
    let releases = releases_fixture();
    let parsed = catalog::parse_catalog(&catalog_text).expect("generated hd_versions.json");
    assert!(parsed.versions.len() >= 4);
    for expected in ["1.0.6", "1.0.8", "1.0.9", "1.0.10"] {
        assert!(parsed.version(expected).is_some(), "missing {expected}");
    }
    assert_eq!(parsed.versions.iter().filter(|v| v.complete).count(), 3);
    check_freshness(&releases, &catalog_text, &recipe_text, &engine_text)
        .expect("fixtures are in sync");
}

#[test]
fn new_hd_release_missing_from_catalog_is_stale() {
    let (catalog_text, recipe_text, engine_text) = fixtures();
    let mut releases = releases_fixture();
    append_release(&mut releases, r#"{"tag_name":"hd_assets_v1.0.12"}"#);
    let err = check_freshness(&releases, &catalog_text, &recipe_text, &engine_text)
        .expect_err("new HD release must fail freshness");
    assert!(err.contains("hd_assets_v1.0.12"), "{err}");
    assert!(err.contains("missing from hd_versions.json"), "{err}");
}

#[test]
fn new_engine_release_missing_from_engine_catalog_is_stale() {
    let (catalog_text, recipe_text, engine_text) = fixtures();
    let mut releases = releases_fixture();
    append_release(&mut releases, r#"{"tag_name":"v0.0.4"}"#);
    let err = check_freshness(&releases, &catalog_text, &recipe_text, &engine_text)
        .expect_err("new engine release must fail freshness");
    assert!(err.contains("v0.0.4"), "{err}");
    assert!(err.contains("missing from engine_versions.json"), "{err}");
}

#[test]
fn recipe_pointing_to_missing_asset_is_stale() {
    let (catalog_text, recipe_text, engine_text) = fixtures();
    let releases_text = read_fixture("tests/data/github_releases_fixture.json").replace(
        "https://github.com/harrytyp/comiupscale/releases/download/hd_assets_v1.0.10/hd_assets_v1.0.10.zip",
        "https://github.com/harrytyp/comiupscale/releases/download/hd_assets_v1.0.10/missing.zip",
    );
    let releases = json::parse(&releases_text)
        .expect("mutated releases")
        .arr()
        .expect("array")
        .to_vec();
    let err = check_freshness(&releases, &catalog_text, &recipe_text, &engine_text)
        .expect_err("missing recipe asset must fail freshness");
    assert!(err.contains("hd_assets_v1.0.10"), "{err}");
    assert!(err.contains("missing asset"), "{err}");
}

#[test]
fn generated_release_manifest_fixture_passes_parse_release() {
    let text = read_fixture("tests/data/release_manifest_fixture/release.json");
    let manifest = parse_release(&text).expect("release.json parses with parse_release");
    assert_eq!(manifest.launcher.version, "0.1.0");
    assert_eq!(manifest.launcher.assets.len(), 3);
    assert_eq!(manifest.launcher.helper_assets.len(), 3);
    assert!(manifest.official_build());
    assert_eq!(manifest.engines.len(), 1);
    assert_eq!(manifest.engines[0].version, "v0.0.75");
    assert_eq!(manifest.engines[0].assets.len(), 3);
    let sums = read_fixture("tests/data/release_manifest_fixture/SHA256SUMS.txt");
    assert_eq!(sums.lines().filter(|l| !l.trim().is_empty()).count(), 9);
}
