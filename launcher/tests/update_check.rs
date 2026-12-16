use std::cmp::Ordering;
use std::collections::BTreeMap;

use comi_hd_launcher::services::updater::{
    self, Arch, Channel, CheckOptions, HttpRequest, HttpResponse, Os, Platform, Transport,
    UpdateError, UpdateSource, UpdateState, VersionRelation,
};

const REDIRECT_URL: &str = "https://github.example/example/repo/releases/latest";
const API_URL: &str = "https://api.github.example/repos/example/repo/releases?per_page=100";
const RELEASE_URL: &str = "https://github.example/example/repo/releases/download/v0.1.1/release.json";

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
        self.routes
            .insert(url.to_owned(), Err(message.to_owned()));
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

fn asset_json(name: &str, sha_seed: char, size: u64) -> String {
    format!(
        "{{\"url\":\"https://example.invalid/{name}\",\"size\":{size},\"sha256\":\"{}\"}}",
        sha(sha_seed)
    )
}

fn release_json_with(
    launcher_version: &str,
    engine_version: &str,
    launcher_platforms: &[(&str, char)],
    engine_platforms: &[(&str, char)],
    build_json: &str,
    launcher_extra: &str,
    engine_extra: &str,
) -> String {
    let launcher_assets = launcher_platforms
        .iter()
        .map(|(platform, seed)| {
            format!(
                "\"{platform}\":{}",
                asset_json(&format!("launcher-{platform}"), *seed, 4096)
            )
        })
        .collect::<Vec<_>>()
        .join(",");
    let engine_assets = engine_platforms
        .iter()
        .map(|(platform, seed)| {
            format!(
                "\"{platform}\":{}",
                asset_json(&format!("engine-{platform}"), *seed, 8192)
            )
        })
        .collect::<Vec<_>>()
        .join(",");
    format!(
        r#"{{
            "schema": 1,
            {build_json}
            "launcher": {{
                "version": "{launcher_version}",
                {launcher_extra}
                "assets": {{ {launcher_assets} }}
            }},
            "engines": [
                {{
                    "version": "{engine_version}",
                    {engine_extra}
                    "assets": {{ {engine_assets} }}
                }}
            ]
        }}"#
    )
}

fn simple_release(launcher_version: &str, engine_version: &str) -> String {
    release_json_with(
        launcher_version,
        engine_version,
        &[("linux-x64", 'a')],
        &[("linux-x64", 'b')],
        "\"build\": {\"official_build\": true, \"commit\": \"abc123\", \"ref\": \"v0.1.1\", \"built_at\": \"2026-12-16\"},",
        "",
        "",
    )
}

fn options(channel: Channel, launcher: &str, engine: Option<&str>) -> CheckOptions {
    let mut opts = CheckOptions::new(Platform::parse("linux-x64").unwrap(), channel, launcher);
    opts.repo = "example/repo".to_owned();
    opts.github_base = "https://github.example".to_owned();
    opts.api_base = "https://api.github.example".to_owned();
    if let Some(engine) = engine {
        opts.installed_engine = Some(engine.to_owned());
    }
    opts
}

fn stable_transport(release: &str) -> FakeTransport {
    FakeTransport::default()
        .route(
            REDIRECT_URL,
            FakeReply::redirect("https://github.example/example/repo/releases/tag/v0.1.1"),
        )
        .route(RELEASE_URL, FakeReply::ok(release.as_bytes().to_vec()))
}

#[test]
fn new_patch_update_uses_redirect_first_and_reads_release_metadata() {
    let release = simple_release("0.1.1", "v0.0.76");
    let mut transport = stable_transport(&release);
    let opts = options(Channel::Stable, "0.1.0", Some("v0.0.75"));
    let check = updater::check_update_with(&mut transport, &opts).expect("update check");

    assert_eq!(check.source, UpdateSource::Redirect);
    assert_eq!(check.tag, "v0.1.1");
    assert_eq!(check.channel, Channel::Stable);
    assert_eq!(check.platform, Platform::new(Os::Linux, Arch::X64));
    assert!(!check.prerelease);
    assert!(check.build.official_build);
    assert_eq!(check.build.commit.as_deref(), Some("abc123"));
    assert_eq!(check.build.ref_name.as_deref(), Some("v0.1.1"));
    assert_eq!(check.build.built_at.as_deref(), Some("2026-12-16"));

    assert_eq!(check.launcher.relation, VersionRelation::Newer);
    assert_eq!(check.launcher.available, "0.1.1");
    assert_eq!(check.launcher_asset.platform_key, "linux-x64");
    assert_eq!(check.launcher_asset.asset.size, 4096);
    assert_eq!(check.launcher_asset.asset.sha256, sha('a'));
    assert_eq!(
        check.launcher_asset.asset.url,
        "https://example.invalid/launcher-linux-x64"
    );
    assert!(check.launcher_asset.official_build);

    assert_eq!(check.engine.relation, VersionRelation::Newer);
    assert_eq!(check.engine.available, "v0.0.76");
    assert_eq!(check.engine_asset.platform_key, "linux-x64");
    assert_eq!(check.engine_asset.asset.size, 8192);

    assert!(check.update_available);
    assert_eq!(check.state, UpdateState::UpdateAvailable);
    assert_eq!(check.state.id(), "update-available");

    let urls: Vec<&str> = transport.requests.iter().map(|r| r.url.as_str()).collect();
    assert_eq!(urls, vec![REDIRECT_URL, RELEASE_URL]);
    assert!(!transport.requests[0].follow_redirects);
    assert!(transport.requests[1].follow_redirects);
}

#[test]
fn same_and_older_release_versions_are_up_to_date() {
    let release = simple_release("0.1.1", "v0.0.76");

    let mut same_transport = stable_transport(&release);
    let same = updater::check_update_with(
        &mut same_transport,
        &options(Channel::Stable, "0.1.1", Some("v0.0.76")),
    )
    .expect("same version check");
    assert_eq!(same.launcher.relation, VersionRelation::Same);
    assert_eq!(same.engine.relation, VersionRelation::Same);
    assert!(!same.update_available);
    assert_eq!(same.state, UpdateState::UpToDate);

    let mut older_transport = stable_transport(&release);
    let older = updater::check_update_with(
        &mut older_transport,
        &options(Channel::Stable, "0.2.0", Some("v0.0.80")),
    )
    .expect("older release check");
    assert_eq!(older.launcher.relation, VersionRelation::Older);
    assert_eq!(older.engine.relation, VersionRelation::Older);
    assert!(!older.update_available);
    assert_eq!(older.state, UpdateState::UpToDate);
}

#[test]
fn stable_skips_prereleases_and_beta_channel_selects_them() {
    let stable = simple_release("0.1.1", "v0.0.76");
    let beta_tag = "v0.3.0-rc.1";
    let beta_url = format!(
        "https://github.example/example/repo/releases/download/{beta_tag}/release.json"
    );
    let beta = release_json_with(
        "0.3.0-rc.1",
        "v0.0.77",
        &[("linux-x64", 'a')],
        &[("linux-x64", 'b')],
        "\"build\": {\"official_build\": true},",
        "",
        "",
    );
    let api_body = r#"[
        {"tag_name": "v0.1.1", "draft": false, "prerelease": false},
        {"tag_name": "v0.2.0-beta.1", "draft": false, "prerelease": true},
        {"tag_name": "v0.3.0-rc.1", "draft": false, "prerelease": false},
        {"tag_name": "v9.9.9", "draft": true, "prerelease": false}
    ]"#;

    // Stable: redirect is offline, API fallback filters drafts and prereleases.
    let mut stable_transport = FakeTransport::default()
        .offline(REDIRECT_URL, "redirect unavailable in fixture")
        .route(API_URL, FakeReply::ok(api_body.as_bytes().to_vec()))
        .route(RELEASE_URL, FakeReply::ok(stable.into_bytes()));
    let stable_check = updater::check_update_with(
        &mut stable_transport,
        &options(Channel::Stable, "0.1.0", Some("v0.0.75")),
    )
    .expect("stable check");
    assert_eq!(stable_check.source, UpdateSource::Api);
    assert_eq!(stable_check.tag, "v0.1.1");
    assert!(!stable_check.prerelease);
    assert_eq!(stable_check.launcher.available, "0.1.1");
    assert_eq!(stable_check.state, UpdateState::UpdateAvailable);
    let urls: Vec<&str> = stable_transport
        .requests
        .iter()
        .map(|r| r.url.as_str())
        .collect();
    assert_eq!(urls, vec![REDIRECT_URL, API_URL, RELEASE_URL]);
    assert!(stable_transport.requests[1].follow_redirects);

    // Beta: API first includes prereleases, picks the highest SemVer.
    let mut beta_transport = FakeTransport::default()
        .route(API_URL, FakeReply::ok(api_body.as_bytes().to_vec()))
        .route(&beta_url, FakeReply::ok(beta.into_bytes()));
    let beta_check = updater::check_update_with(
        &mut beta_transport,
        &options(Channel::Beta, "0.1.0", Some("v0.0.75")),
    )
    .expect("beta check");
    assert_eq!(beta_check.source, UpdateSource::Api);
    assert_eq!(beta_check.tag, beta_tag);
    assert!(beta_check.prerelease);
    assert_eq!(beta_check.launcher.relation, VersionRelation::Newer);
    assert_eq!(beta_check.launcher.available, "0.3.0-rc.1");
}

#[test]
fn missing_platform_asset_reports_component_and_available_platforms() {
    let release = release_json_with(
        "0.1.1",
        "v0.0.76",
        &[("windows-x64", 'a')],
        &[("windows-x64", 'b')],
        "\"build\": {\"official_build\": true},",
        "",
        "",
    );
    let mut transport = stable_transport(&release);
    let err = updater::check_update_with(
        &mut transport,
        &options(Channel::Stable, "0.1.0", Some("v0.0.75")),
    )
    .expect_err("launcher asset missing");
    match &err {
        UpdateError::MissingPlatformAsset {
            component,
            platform,
            available,
        } => {
            assert_eq!(component, "launcher");
            assert_eq!(platform, "linux-x64");
            assert_eq!(available, &vec!["windows-x64".to_owned()]);
        }
        other => panic!("unexpected error: {other}"),
    }
    assert_eq!(err.code(), "missing_platform_asset");

    let engine_missing = release_json_with(
        "0.1.1",
        "v0.0.76",
        &[("linux-x64", 'a')],
        &[("windows-x64", 'b')],
        "\"build\": {\"official_build\": true},",
        "",
        "",
    );
    let mut transport = stable_transport(&engine_missing);
    let err = updater::check_update_with(
        &mut transport,
        &options(Channel::Stable, "0.1.0", Some("v0.0.75")),
    )
    .expect_err("engine asset missing");
    assert_eq!(err.code(), "missing_platform_asset");
    assert!(err.to_string().contains("engine on linux-x64"), "{err}");
}

#[test]
fn rate_limited_api_falls_back_to_redirect_and_surfaces_empty_rate_limit() {
    let release = simple_release("0.1.1", "v0.0.76");
    // Beta starts with the API; when it is rate limited the redirect is used.
    let mut transport = FakeTransport::default()
        .route(
            API_URL,
            FakeReply::status(
                429,
                &[("retry-after", "60")],
                "API rate limit exceeded",
            ),
        )
        .route(
            REDIRECT_URL,
            FakeReply::redirect("https://github.example/example/repo/releases/tag/v0.1.1"),
        )
        .route(RELEASE_URL, FakeReply::ok(release.as_bytes().to_vec()));
    let check = updater::check_update_with(
        &mut transport,
        &options(Channel::Beta, "0.1.0", Some("v0.0.75")),
    )
    .expect("redirect fallback succeeds");
    assert_eq!(check.source, UpdateSource::Redirect);
    assert_eq!(check.tag, "v0.1.1");
    assert!(!check.prerelease);
    let urls: Vec<&str> = transport.requests.iter().map(|r| r.url.as_str()).collect();
    assert_eq!(urls, vec![API_URL, REDIRECT_URL, RELEASE_URL]);

    // Stable redirect fails, API is rate limited: clear rate-limit error.
    let mut limited = FakeTransport::default()
        .offline(REDIRECT_URL, "redirect unavailable")
        .route(
            API_URL,
            FakeReply::status(
                403,
                &[("x-ratelimit-remaining", "0"), ("retry-after", "120")],
                "{\"message\":\"API rate limit exceeded\"}",
            ),
        );
    let err = updater::check_update_with(
        &mut limited,
        &options(Channel::Stable, "0.1.0", Some("v0.0.75")),
    )
    .expect_err("both routes limited");
    assert_eq!(err.code(), "rate_limited");
    assert_eq!(err.retry_after(), Some("120"));
    assert!(err.to_string().contains("rate limit"), "{err}");
}

#[test]
fn offline_and_broken_json_produce_clear_errors() {
    let mut offline = FakeTransport::default()
        .offline(REDIRECT_URL, "dns failure")
        .offline(API_URL, "dns failure");
    let err = updater::check_update_with(
        &mut offline,
        &options(Channel::Stable, "0.1.0", Some("v0.0.75")),
    )
    .expect_err("offline");
    assert_eq!(err.code(), "offline");
    assert!(err.to_string().contains("offline"), "{err}");

    let mut broken_release = stable_transport("{ definitely not json");
    let err = updater::check_update_with(
        &mut broken_release,
        &options(Channel::Stable, "0.1.0", Some("v0.0.75")),
    )
    .expect_err("broken release.json");
    assert_eq!(err.code(), "invalid_response");
    assert!(err.to_string().contains("release.json"), "{err}");

    let mut broken_api = FakeTransport::default()
        .offline(REDIRECT_URL, "redirect unavailable")
        .route(API_URL, FakeReply::ok("{\"not\":\"an array\"}".as_bytes().to_vec()));
    let err = updater::check_update_with(
        &mut broken_api,
        &options(Channel::Stable, "0.1.0", Some("v0.0.75")),
    )
    .expect_err("broken API JSON");
    assert_eq!(err.code(), "invalid_response");
}

#[test]
fn official_build_flag_from_build_metadata_gates_self_update() {
    let unofficial = release_json_with(
        "0.1.1",
        "v0.0.76",
        &[("linux-x64", 'a')],
        &[("linux-x64", 'b')],
        "\"build\": {\"official_build\": false, \"commit\": \"dev123\"},",
        "",
        "",
    );
    let mut transport = stable_transport(&unofficial);
    let check = updater::check_update_with(
        &mut transport,
        &options(Channel::Stable, "0.1.0", Some("v0.0.75")),
    )
    .expect("metadata still readable");
    assert!(!check.build.official_build);
    assert_eq!(check.build.commit.as_deref(), Some("dev123"));
    assert!(!check.update_available);
    assert_eq!(check.state, UpdateState::DevBuild);
    assert_eq!(check.state.id(), "dev-build");
    assert_eq!(check.launcher.relation, VersionRelation::Newer);

    let official = simple_release("0.1.1", "v0.0.76");
    let mut dev_transport = stable_transport(&official);
    let dev = updater::check_update_with(
        &mut dev_transport,
        &options(Channel::Stable, "0.1.0", Some("v0.0.75")).with_official_build(false),
    )
    .expect("dev build check");
    assert!(dev.build.official_build);
    assert_eq!(dev.state, UpdateState::DevBuild);
    assert!(!dev.update_available);

    // Top-level and per-entry flags are accepted too.
    let per_entry = release_json_with(
        "0.1.1",
        "v0.0.76",
        &[("linux-x64", 'a')],
        &[("linux-x64", 'b')],
        "\"official_build\": false,",
        "\"official_build\": true,",
        "",
    );
    let manifest = updater::load_release_metadata(&per_entry).expect("per-entry flag");
    assert!(!manifest.official_build());
    assert!(manifest.launcher.official_build);
    assert!(!manifest.engines[0].official_build);
}

#[test]
fn platform_matching_covers_os_and_arch_aliases() {
    let release = release_json_with(
        "0.1.1",
        "v0.0.76",
        &[("windows-x64", 'a'), ("linux-x64", 'b'), ("macos-arm64", 'c')],
        &[("windows-x64", 'd'), ("linux-x64", 'e'), ("macos-arm64", 'f')],
        "\"build\": {\"official_build\": true},",
        "",
        "",
    );
    for (platform, expected, launcher_seed) in [
        ("windows", "windows-x64", 'a'),
        ("linux", "linux-x64", 'b'),
        ("macos", "macos-arm64", 'c'),
    ] {
        let mut transport = stable_transport(&release);
        let mut opts = options(Channel::Stable, "0.1.0", Some("v0.0.75"));
        opts.platform = Platform::parse(platform).unwrap();
        let check = updater::check_update_with(&mut transport, &opts).expect("platform check");
        assert_eq!(check.launcher_asset.platform_key, expected, "{platform}");
        assert_eq!(check.engine_asset.platform_key, expected, "{platform}");
        assert_eq!(check.launcher_asset.asset.sha256, sha(launcher_seed));
    }

    assert_eq!(
        updater::compare_release_versions("v0.1.1", "0.1.0"),
        Ordering::Greater
    );
    assert_eq!(
        updater::compare_release_versions("0.2.0-beta.2", "0.2.0-beta.1"),
        Ordering::Greater
    );
    assert_eq!(
        updater::compare_release_versions("0.2.0", "0.2.0-beta.9"),
        Ordering::Greater
    );
    assert_eq!(
        updater::compare_release_versions("v1.0", "1.0.0"),
        Ordering::Equal
    );
    assert_eq!(
        updater::classify_version(None, "v0.0.76"),
        VersionRelation::Newer
    );
}
