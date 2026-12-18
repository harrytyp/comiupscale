//! Update-Pruefung und Release-Metadaten (`release.json`).
//!
//! Die Pruefung nutzt zuerst den rate-limit-schonenden
//! `releases/latest`-Redirect von GitHub, leitet die Tag-Version ab und laedt
//! `release.json` direkt als Release-Asset. Scheitert der Redirect, wird die
//! GitHub-Releases-API als Fallback befragt. Der optionale Beta-Kanal braucht
//! die API, weil der Redirect nur stabile Releases kennt; bei einem
//! API-Rate-Limit faellt er auf den Redirect zurueck.
//!
//! `release.json` hat das bestehende Manifest-Schema (`schema`, `launcher`,
//! `engines`) und traegt zusaetzlich Build-Metadaten:
//!
//! ```json
//! {
//!   "schema": 1,
//!   "build": {
//!     "official_build": true,
//!     "commit": "0123abc",
//!     "ref": "v0.1.1",
//!     "built_at": "2026-12-16"
//!   },
//!   "launcher": { "version": "0.1.1", "assets": { "linux-x64": { ... } } },
//!   "engines": [ { "version": "v0.0.76", "assets": { "linux-x64": { ... } } } ]
//! }
//! ```
//!
//! `official_build` kann alternativ direkt auf oberster Ebene oder je Launcher-
//! bzw. Engine-Eintrag stehen; fehlt es, gilt der Build als offiziell. Der
//! Netzwerkzugriff ist ueber [`Transport`] injizierbar, damit Tests ohne
//! echtes Netz laufen.

use std::cmp::Ordering;
use std::collections::{BTreeMap, BTreeSet};
use std::fmt;
use std::io::Read as _;
use std::time::Duration;

use super::json::{self, Json};
use super::manifest::{Asset, BuildMetadata, EngineRelease, ReleaseManifest};

pub const RELEASE_FILE: &str = "release.json";
pub const DEFAULT_REPO: &str = "harrytyp/comiupscale";
pub const DEFAULT_GITHUB_BASE: &str = "https://github.com";
pub const DEFAULT_API_BASE: &str = "https://api.github.com";

const MAX_METADATA_BYTES: u64 = 4 * 1024 * 1024;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Os {
    Windows,
    Linux,
    Macos,
}

impl Os {
    pub fn id(self) -> &'static str {
        match self {
            Os::Windows => "windows",
            Os::Linux => "linux",
            Os::Macos => "macos",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Arch {
    X64,
    Arm64,
}

impl Arch {
    pub fn id(self) -> &'static str {
        match self {
            Arch::X64 => "x64",
            Arch::Arm64 => "arm64",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Platform {
    pub os: Os,
    pub arch: Arch,
}

impl Platform {
    pub fn new(os: Os, arch: Arch) -> Self {
        Self { os, arch }
    }

    pub fn host() -> Self {
        let os = if cfg!(target_os = "windows") {
            Os::Windows
        } else if cfg!(target_os = "macos") {
            Os::Macos
        } else {
            Os::Linux
        };
        let arch = if cfg!(target_arch = "aarch64") {
            Arch::Arm64
        } else {
            Arch::X64
        };
        Self { os, arch }
    }

    pub fn id(self) -> String {
        format!("{}-{}", self.os.id(), self.arch.id())
    }

    pub fn parse(value: &str) -> Result<Self, String> {
        let normalized = value.trim().to_ascii_lowercase().replace('_', "-");
        let platform = match normalized.as_str() {
            "windows" | "windows-x64" | "windows-x86-64" | "windows-amd64" | "win64"
            | "x86-64-pc-windows-msvc" => Self::new(Os::Windows, Arch::X64),
            "windows-arm64" | "windows-aarch64" => Self::new(Os::Windows, Arch::Arm64),
            "linux" | "linux-x64" | "linux-x86-64" | "linux-amd64"
            | "x86-64-unknown-linux-gnu" | "x86-64-linux" => Self::new(Os::Linux, Arch::X64),
            "linux-arm64" | "linux-aarch64" | "aarch64-unknown-linux-gnu" => {
                Self::new(Os::Linux, Arch::Arm64)
            }
            "macos" | "macos-arm64" | "macos-aarch64" | "darwin-arm64" | "macos-apple-silicon" => {
                Self::new(Os::Macos, Arch::Arm64)
            }
            "macos-x64" | "macos-x86-64" | "darwin-x64" => Self::new(Os::Macos, Arch::X64),
            other => return Err(format!("unknown platform {other:?}")),
        };
        Ok(platform)
    }

    pub fn candidate_keys(self) -> Vec<&'static str> {
        match (self.os, self.arch) {
            (Os::Windows, Arch::X64) => vec![
                "windows-x64",
                "windows-x86_64",
                "windows-amd64",
                "win64",
                "windows",
            ],
            (Os::Windows, Arch::Arm64) => vec!["windows-arm64", "windows-aarch64", "windows"],
            (Os::Linux, Arch::X64) => vec![
                "linux-x64",
                "linux-x86_64",
                "linux-amd64",
                "x86_64-unknown-linux-gnu",
                "linux",
            ],
            (Os::Linux, Arch::Arm64) => {
                vec!["linux-arm64", "linux-aarch64", "aarch64-unknown-linux-gnu", "linux"]
            }
            (Os::Macos, Arch::Arm64) => {
                vec!["macos-arm64", "macos-aarch64", "darwin-arm64", "macos"]
            }
            (Os::Macos, Arch::X64) => vec!["macos-x64", "macos-x86_64", "darwin-x64", "macos"],
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Channel {
    Stable,
    Beta,
}

impl Channel {
    pub fn id(self) -> &'static str {
        match self {
            Channel::Stable => "stable",
            Channel::Beta => "beta",
        }
    }

    pub fn parse(value: &str) -> Result<Self, String> {
        match value.trim().to_ascii_lowercase().as_str() {
            "stable" | "default" => Ok(Channel::Stable),
            "beta" | "prerelease" | "pre" => Ok(Channel::Beta),
            other => Err(format!(
                "unknown update channel {other:?}; supported channels: stable, beta"
            )),
        }
    }

    fn allows_prerelease(self) -> bool {
        matches!(self, Channel::Beta)
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum UpdateSource {
    Redirect,
    Api,
}

impl UpdateSource {
    pub fn id(self) -> &'static str {
        match self {
            UpdateSource::Redirect => "redirect",
            UpdateSource::Api => "api",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum VersionRelation {
    Newer,
    Same,
    Older,
}

impl VersionRelation {
    pub fn id(self) -> &'static str {
        match self {
            VersionRelation::Newer => "newer",
            VersionRelation::Same => "same",
            VersionRelation::Older => "older",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum UpdateState {
    UpToDate,
    UpdateAvailable,
    DevBuild,
}

impl UpdateState {
    pub fn id(self) -> &'static str {
        match self {
            UpdateState::UpToDate => "up-to-date",
            UpdateState::UpdateAvailable => "update-available",
            UpdateState::DevBuild => "dev-build",
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct VersionStatus {
    pub installed: Option<String>,
    pub available: String,
    pub relation: VersionRelation,
}

impl VersionStatus {
    pub fn update_available(&self) -> bool {
        self.relation == VersionRelation::Newer
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SelectedAsset {
    pub version: String,
    pub platform_key: String,
    pub asset: Asset,
    pub helper_asset: Option<Asset>,
    pub official_build: bool,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct UpdateCheck {
    pub source: UpdateSource,
    pub tag: String,
    pub channel: Channel,
    pub platform: Platform,
    pub prerelease: bool,
    pub build: BuildMetadata,
    pub launcher: VersionStatus,
    pub launcher_asset: SelectedAsset,
    pub engine: VersionStatus,
    pub engine_asset: SelectedAsset,
    pub update_available: bool,
    pub state: UpdateState,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CheckOptions {
    pub repo: String,
    pub github_base: String,
    pub api_base: String,
    pub platform: Platform,
    pub channel: Channel,
    pub installed_launcher: String,
    pub installed_engine: Option<String>,
    pub official_build: bool,
}

impl CheckOptions {
    pub fn new(
        platform: Platform,
        channel: Channel,
        installed_launcher: impl Into<String>,
    ) -> Self {
        Self {
            repo: DEFAULT_REPO.to_owned(),
            github_base: DEFAULT_GITHUB_BASE.to_owned(),
            api_base: DEFAULT_API_BASE.to_owned(),
            platform,
            channel,
            installed_launcher: installed_launcher.into(),
            installed_engine: None,
            official_build: true,
        }
    }

    pub fn with_engine(mut self, installed_engine: impl Into<String>) -> Self {
        self.installed_engine = Some(installed_engine.into());
        self
    }

    pub fn with_official_build(mut self, official: bool) -> Self {
        self.official_build = official;
        self
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum UpdateError {
    Offline(String),
    RateLimited {
        message: String,
        retry_after: Option<String>,
    },
    InvalidResponse(String),
    MissingPlatformAsset {
        component: String,
        platform: String,
        available: Vec<String>,
    },
    HttpStatus {
        status: u16,
        url: String,
    },
    NoRelease {
        repo: String,
        channel: Channel,
    },
}

impl UpdateError {
    pub fn code(&self) -> &'static str {
        match self {
            UpdateError::Offline(_) => "offline",
            UpdateError::RateLimited { .. } => "rate_limited",
            UpdateError::InvalidResponse(_) => "invalid_response",
            UpdateError::MissingPlatformAsset { .. } => "missing_platform_asset",
            UpdateError::HttpStatus { .. } => "http_status",
            UpdateError::NoRelease { .. } => "no_release",
        }
    }

    pub fn retry_after(&self) -> Option<&str> {
        match self {
            UpdateError::RateLimited { retry_after, .. } => retry_after.as_deref(),
            _ => None,
        }
    }
}

impl fmt::Display for UpdateError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            UpdateError::Offline(msg) => write!(f, "update check offline: {msg}"),
            UpdateError::RateLimited {
                message,
                retry_after,
            } => match retry_after {
                Some(seconds) => write!(f, "GitHub rate limit: {message} (retry after {seconds}s)"),
                None => write!(f, "GitHub rate limit: {message}"),
            },
            UpdateError::InvalidResponse(msg) => write!(f, "invalid update response: {msg}"),
            UpdateError::MissingPlatformAsset {
                component,
                platform,
                available,
            } => write!(
                f,
                "missing platform asset for {component} on {platform} (available: {})",
                if available.is_empty() {
                    "none".to_owned()
                } else {
                    available.join(", ")
                }
            ),
            UpdateError::HttpStatus { status, url } => {
                write!(f, "server answered {status} for {url}")
            }
            UpdateError::NoRelease { repo, channel } => write!(
                f,
                "no matching release in {repo} for channel {}",
                channel.id()
            ),
        }
    }
}

impl std::error::Error for UpdateError {}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct HttpRequest {
    pub url: String,
    pub accept: Option<String>,
    pub follow_redirects: bool,
}

impl HttpRequest {
    pub fn new(url: impl Into<String>) -> Self {
        Self {
            url: url.into(),
            accept: None,
            follow_redirects: true,
        }
    }

    pub fn accept(mut self, value: impl Into<String>) -> Self {
        self.accept = Some(value.into());
        self
    }

    pub fn follow_redirects(mut self, follow: bool) -> Self {
        self.follow_redirects = follow;
        self
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct HttpResponse {
    pub status: u16,
    pub headers: BTreeMap<String, String>,
    pub body: Vec<u8>,
}

impl HttpResponse {
    pub fn header(&self, name: &str) -> Option<&str> {
        self.headers.get(&name.to_ascii_lowercase()).map(String::as_str)
    }

    fn text(&self) -> Result<&str, UpdateError> {
        std::str::from_utf8(&self.body)
            .map_err(|e| UpdateError::InvalidResponse(format!("response is not UTF-8: {e}")))
    }
}

pub trait Transport {
    fn get(&mut self, request: &HttpRequest) -> Result<HttpResponse, String>;
}

#[derive(Debug, Clone)]
pub struct UreqTransport {
    pub timeout: Duration,
    pub user_agent: String,
}

impl Default for UreqTransport {
    fn default() -> Self {
        Self {
            timeout: Duration::from_secs(20),
            user_agent: "comi-hd-launcher/0.1".to_owned(),
        }
    }
}

impl Transport for UreqTransport {
    fn get(&mut self, request: &HttpRequest) -> Result<HttpResponse, String> {
        let _ = rustls::crypto::ring::default_provider().install_default();
        let agent = ureq::Agent::config_builder()
            .timeout_global(Some(self.timeout))
            .http_status_as_error(false)
            .max_redirects(if request.follow_redirects { 5 } else { 0 })
            .max_redirects_will_error(false)
            .build()
            .new_agent();
        let mut call = agent
            .get(&request.url)
            .header("User-Agent", &self.user_agent);
        if let Some(accept) = &request.accept {
            call = call.header("Accept", accept);
        }
        let mut response = call
            .call()
            .map_err(|e| format!("request failed: {e}"))?;
        let status = response.status().as_u16();
        let mut headers = BTreeMap::new();
        for name in response.headers().keys() {
            if let Some(value) = response.headers().get(name) {
                if let Ok(text) = value.to_str() {
                    headers.insert(name.as_str().to_ascii_lowercase(), text.to_owned());
                }
            }
        }
        let mut body = Vec::new();
        response
            .body_mut()
            .as_reader()
            .take(MAX_METADATA_BYTES + 1)
            .read_to_end(&mut body)
            .map_err(|e| format!("read failed: {e}"))?;
        if body.len() as u64 > MAX_METADATA_BYTES {
            return Err(format!(
                "response from {} exceeds {MAX_METADATA_BYTES} bytes",
                request.url
            ));
        }
        Ok(HttpResponse {
            status,
            headers,
            body,
        })
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
struct SemVer {
    core: Vec<u64>,
    prerelease: Vec<String>,
}

fn parse_semver(raw: &str) -> Option<SemVer> {
    let mut text = raw.trim();
    if let Some(rest) = text.strip_prefix(['v', 'V']) {
        text = rest;
    }
    if let Some((before, _)) = text.split_once('+') {
        text = before;
    }
    let (core_text, pre_text) = match text.split_once('-') {
        Some((core, pre)) => (core, Some(pre)),
        None => (text, None),
    };
    if core_text.is_empty() {
        return None;
    }
    let mut core = Vec::new();
    for part in core_text.split('.') {
        if part.is_empty() || !part.bytes().all(|b| b.is_ascii_digit()) {
            return None;
        }
        core.push(part.parse().ok()?);
    }
    let prerelease = match pre_text {
        None => Vec::new(),
        Some(pre) => {
            if pre.is_empty() {
                return None;
            }
            let mut identifiers = Vec::new();
            for id in pre.split('.') {
                if id.is_empty() {
                    return None;
                }
                identifiers.push(id.to_owned());
            }
            identifiers
        }
    };
    Some(SemVer { core, prerelease })
}

fn compare_semver(a: &SemVer, b: &SemVer) -> Ordering {
    let len = a.core.len().max(b.core.len());
    for index in 0..len {
        let left = a.core.get(index).copied().unwrap_or(0);
        let right = b.core.get(index).copied().unwrap_or(0);
        if left != right {
            return left.cmp(&right);
        }
    }
    match (a.prerelease.is_empty(), b.prerelease.is_empty()) {
        (true, true) => Ordering::Equal,
        (true, false) => Ordering::Greater,
        (false, true) => Ordering::Less,
        (false, false) => {
            for (left, right) in a.prerelease.iter().zip(&b.prerelease) {
                let both_num = left.bytes().all(|c| c.is_ascii_digit())
                    && right.bytes().all(|c| c.is_ascii_digit());
                let ordering = if both_num {
                    let ln = left.parse::<u64>().ok();
                    let rn = right.parse::<u64>().ok();
                    match (ln, rn) {
                        (Some(ln), Some(rn)) => ln.cmp(&rn),
                        _ => left.cmp(right),
                    }
                } else {
                    left.cmp(right)
                };
                if ordering != Ordering::Equal {
                    return ordering;
                }
            }
            a.prerelease.len().cmp(&b.prerelease.len())
        }
    }
}

/// Compares two release versions (`v0.0.76`, `0.1.1`, `0.2.0-beta.1`).
/// SemVer precedence applies: numeric core first, prerelease lower than the
/// same stable version, numeric prerelease identifiers before textual ones.
pub fn compare_release_versions(a: &str, b: &str) -> Ordering {
    match (parse_semver(a), parse_semver(b)) {
        (Some(left), Some(right)) => compare_semver(&left, &right),
        _ => a.trim().trim_start_matches(['v', 'V']).cmp(b.trim().trim_start_matches(['v', 'V'])),
    }
}

pub fn classify_version(installed: Option<&str>, available: &str) -> VersionRelation {
    let Some(installed) = installed.map(str::trim).filter(|s| !s.is_empty()) else {
        return VersionRelation::Newer;
    };
    match compare_release_versions(available, installed) {
        Ordering::Greater => VersionRelation::Newer,
        Ordering::Equal => VersionRelation::Same,
        Ordering::Less => VersionRelation::Older,
    }
}

fn is_prerelease_tag(tag: &str) -> bool {
    match parse_semver(tag) {
        Some(version) => !version.prerelease.is_empty(),
        None => tag.contains('-'),
    }
}

fn is_rate_limited(response: &HttpResponse) -> bool {
    if response.status == 429 {
        return true;
    }
    if response.status == 403 {
        if response
            .header("x-ratelimit-remaining")
            .map(|value| value.trim() == "0")
            .unwrap_or(false)
        {
            return true;
        }
        let body = String::from_utf8_lossy(&response.body).to_ascii_lowercase();
        if body.contains("rate limit") || body.contains("secondary rate") {
            return true;
        }
    }
    false
}

fn rate_limit_error(response: &HttpResponse, url: &str) -> UpdateError {
    let detail = response
        .text()
        .ok()
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .map(|s| format!("{} ({url})", s.chars().take(160).collect::<String>()))
        .unwrap_or_else(|| format!("status {} ({url})", response.status));
    UpdateError::RateLimited {
        message: detail,
        retry_after: response
            .header("retry-after")
            .map(|value| value.trim().to_owned())
            .filter(|value| !value.is_empty()),
    }
}

fn get_response(
    transport: &mut dyn Transport,
    url: &str,
    accept: Option<&str>,
    follow_redirects: bool,
) -> Result<HttpResponse, UpdateError> {
    let mut request = HttpRequest::new(url).follow_redirects(follow_redirects);
    if let Some(accept) = accept {
        request = request.accept(accept);
    }
    transport
        .get(&request)
        .map_err(|message| UpdateError::Offline(format!("{url}: {message}")))
}

fn check_status(response: &HttpResponse, url: &str) -> Result<(), UpdateError> {
    if is_rate_limited(response) {
        return Err(rate_limit_error(response, url));
    }
    if !(200..=299).contains(&response.status) {
        return Err(UpdateError::HttpStatus {
            status: response.status,
            url: url.to_owned(),
        });
    }
    Ok(())
}

fn release_json_url(options: &CheckOptions, tag: &str) -> String {
    format!(
        "{}/{}/releases/download/{}/{}",
        options.github_base.trim_end_matches('/'),
        options.repo.trim_matches('/'),
        tag,
        RELEASE_FILE
    )
}

fn percent_decode(value: &str) -> String {
    let bytes = value.as_bytes();
    let mut out = Vec::with_capacity(bytes.len());
    let mut i = 0;
    while i < bytes.len() {
        if bytes[i] == b'%' && i + 2 < bytes.len() {
            if let Ok(hex) = std::str::from_utf8(&bytes[i + 1..i + 3]) {
                if let Ok(byte) = u8::from_str_radix(hex, 16) {
                    out.push(byte);
                    i += 3;
                    continue;
                }
            }
        }
        out.push(bytes[i]);
        i += 1;
    }
    String::from_utf8_lossy(&out).into_owned()
}

fn tag_from_location(location: &str) -> Option<String> {
    let path = location.split(['?', '#']).next().unwrap_or(location);
    let parts: Vec<&str> = path.split('/').filter(|part| !part.is_empty()).collect();
    let tag_index = parts.iter().rposition(|part| *part == "tag")?;
    let tag = parts.get(tag_index + 1)?;
    if tag.is_empty() {
        None
    } else {
        Some(percent_decode(tag))
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
struct Discovered {
    tag: String,
    prerelease: bool,
    source: UpdateSource,
    manifest_url: String,
}

fn discover_via_redirect(
    transport: &mut dyn Transport,
    options: &CheckOptions,
) -> Result<Discovered, UpdateError> {
    let url = format!(
        "{}/{}/releases/latest",
        options.github_base.trim_end_matches('/'),
        options.repo.trim_matches('/')
    );
    let response = get_response(transport, &url, None, false)?;
    if is_rate_limited(&response) {
        return Err(rate_limit_error(&response, &url));
    }
    if !(300..=399).contains(&response.status) {
        return Err(UpdateError::InvalidResponse(format!(
            "releases/latest did not redirect (status {} at {url})",
            response.status
        )));
    }
    let location = response
        .header("location")
        .ok_or_else(|| UpdateError::InvalidResponse(format!("missing Location header at {url}")))?;
    let tag = tag_from_location(location)
        .ok_or_else(|| UpdateError::InvalidResponse(format!("cannot parse release tag from {location:?}")))?;
    let prerelease = is_prerelease_tag(&tag);
    if prerelease && !options.channel.allows_prerelease() {
        return Err(UpdateError::InvalidResponse(format!(
            "stable channel received prerelease tag {tag:?} from releases/latest"
        )));
    }
    let manifest_url = release_json_url(options, &tag);
    Ok(Discovered {
        tag,
        prerelease,
        source: UpdateSource::Redirect,
        manifest_url,
    })
}

fn bool_field(value: &Json, key: &str, default: bool, ctx: &str) -> Result<bool, String> {
    match value.get(key) {
        None | Some(Json::Null) => Ok(default),
        Some(Json::Bool(flag)) => Ok(*flag),
        Some(_) => Err(format!("{ctx}: field `{key}` must be a boolean")),
    }
}

fn api_release_json_url(entry: &Json, ctx: &str) -> Result<Option<String>, String> {
    let Some(assets) = entry.get("assets") else {
        return Ok(None);
    };
    if matches!(assets, Json::Null) {
        return Ok(None);
    }
    let items = assets.arr().map_err(|e| format!("{ctx}: assets: {e}"))?;
    for item in items {
        if item.str_field("name") != Some(RELEASE_FILE) {
            continue;
        }
        if let Some(url) = item.str_field("browser_download_url") {
            if url.starts_with("https://") || url.starts_with("http://") {
                return Ok(Some(url.to_owned()));
            }
        }
    }
    Ok(None)
}

fn discover_via_api(
    transport: &mut dyn Transport,
    options: &CheckOptions,
) -> Result<Discovered, UpdateError> {
    let url = format!(
        "{}/repos/{}/releases?per_page=100",
        options.api_base.trim_end_matches('/'),
        options.repo.trim_matches('/')
    );
    let response = get_response(
        transport,
        &url,
        Some("application/vnd.github+json"),
        true,
    )?;
    if is_rate_limited(&response) {
        return Err(rate_limit_error(&response, &url));
    }
    if response.status == 404 {
        return Err(UpdateError::NoRelease {
            repo: options.repo.clone(),
            channel: options.channel,
        });
    }
    check_status(&response, &url)?;
    let text = response.text()?;
    let root = json::parse(text)
        .map_err(|e| UpdateError::InvalidResponse(format!("GitHub releases API: {e}")))?;
    let entries = root
        .arr()
        .map_err(|e| UpdateError::InvalidResponse(format!("GitHub releases API: {e}")))?;

    let mut candidates: Vec<(String, bool, Option<String>)> = Vec::new();
    for (index, entry) in entries.iter().enumerate() {
        let ctx = format!("GitHub releases API entry[{index}]");
        entry
            .fields()
            .map_err(|e| UpdateError::InvalidResponse(format!("{ctx}: {e}")))?;
        let tag = entry
            .str_field("tag_name")
            .ok_or_else(|| UpdateError::InvalidResponse(format!("{ctx}: missing `tag_name`")))?
            .trim()
            .to_owned();
        if tag.is_empty() {
            return Err(UpdateError::InvalidResponse(format!("{ctx}: empty `tag_name`")));
        }
        let draft = bool_field(entry, "draft", false, &ctx)
            .map_err(UpdateError::InvalidResponse)?;
        let flagged_prerelease = bool_field(entry, "prerelease", false, &ctx)
            .map_err(UpdateError::InvalidResponse)?;
        let tag_prerelease = is_prerelease_tag(&tag);
        if draft {
            continue;
        }
        if !options.channel.allows_prerelease() && (flagged_prerelease || tag_prerelease) {
            continue;
        }
        if parse_semver(&tag).is_none() {
            continue;
        }
        let asset_url = api_release_json_url(entry, &ctx).map_err(UpdateError::InvalidResponse)?;
        candidates.push((tag, flagged_prerelease || tag_prerelease, asset_url));
    }

    let Some((tag, prerelease, asset_url)) = candidates
        .into_iter()
        .max_by(|a, b| compare_release_versions(&a.0, &b.0))
    else {
        return Err(UpdateError::NoRelease {
            repo: options.repo.clone(),
            channel: options.channel,
        });
    };
    let manifest_url = asset_url.unwrap_or_else(|| release_json_url(options, &tag));
    Ok(Discovered {
        tag,
        prerelease,
        source: UpdateSource::Api,
        manifest_url,
    })
}

fn merge_discovery_errors(primary: UpdateError, fallback: UpdateError) -> UpdateError {
    if matches!(primary, UpdateError::RateLimited { .. }) {
        return primary;
    }
    if matches!(fallback, UpdateError::RateLimited { .. }) {
        return fallback;
    }
    match (primary, fallback) {
        (UpdateError::Offline(_), UpdateError::Offline(message)) => UpdateError::Offline(message),
        (primary, _) => primary,
    }
}

fn discover_release(
    transport: &mut dyn Transport,
    options: &CheckOptions,
) -> Result<Discovered, UpdateError> {
    match options.channel {
        Channel::Stable => match discover_via_redirect(transport, options) {
            Ok(found) => Ok(found),
            Err(redirect_error) => match discover_via_api(transport, options) {
                Ok(found) => Ok(found),
                Err(api_error) => Err(merge_discovery_errors(api_error, redirect_error)),
            },
        },
        Channel::Beta => match discover_via_api(transport, options) {
            Ok(found) => Ok(found),
            Err(api_error) => match discover_via_redirect(transport, options) {
                Ok(found) => Ok(found),
                Err(redirect_error) => Err(merge_discovery_errors(api_error, redirect_error)),
            },
        },
    }
}

fn fetch_release_manifest(
    transport: &mut dyn Transport,
    url: &str,
) -> Result<ReleaseManifest, UpdateError> {
    let response = get_response(transport, url, Some("application/json"), true)?;
    if is_rate_limited(&response) {
        return Err(rate_limit_error(&response, url));
    }
    check_status(&response, url)?;
    let text = response.text()?;
    super::manifest::parse_release(text)
        .map_err(|e| UpdateError::InvalidResponse(format!("{url}: {e}")))
}

fn matching_asset<'a>(
    assets: &'a BTreeMap<String, Asset>,
    platform: Platform,
) -> Option<(&'a str, &'a Asset)> {
    for candidate in platform.candidate_keys() {
        for (key, asset) in assets {
            if key.eq_ignore_ascii_case(candidate) {
                return Some((key.as_str(), asset));
            }
        }
    }
    None
}

fn available_platforms(assets: &BTreeMap<String, Asset>) -> Vec<String> {
    assets.keys().cloned().collect()
}

fn select_launcher(
    manifest: &ReleaseManifest,
    platform: Platform,
) -> Result<SelectedAsset, UpdateError> {
    let Some((key, asset)) = matching_asset(&manifest.launcher.assets, platform) else {
        return Err(UpdateError::MissingPlatformAsset {
            component: "launcher".to_owned(),
            platform: platform.id(),
            available: available_platforms(&manifest.launcher.assets),
        });
    };
    let helper_asset = matching_asset(&manifest.launcher.helper_assets, platform)
        .map(|(_, helper)| helper.clone());
    Ok(SelectedAsset {
        version: manifest.launcher.version.clone(),
        platform_key: key.to_owned(),
        asset: asset.clone(),
        helper_asset,
        official_build: manifest.launcher.official_build,
    })
}

fn select_engine(
    manifest: &ReleaseManifest,
    platform: Platform,
) -> Result<SelectedAsset, UpdateError> {
    let mut engines: Vec<&EngineRelease> = manifest.engines.iter().collect();
    engines.sort_by(|a, b| compare_release_versions(&b.version, &a.version));
    if let Some(found) = engines.iter().find_map(|engine| {
        matching_asset(&engine.assets, platform).map(|(key, asset)| (engine, key, asset))
    }) {
        let (engine, key, asset) = found;
        return Ok(SelectedAsset {
            version: engine.version.clone(),
            platform_key: key.to_owned(),
            asset: asset.clone(),
            helper_asset: None,
            official_build: engine.official_build,
        });
    }
    let mut available = BTreeSet::new();
    for engine in &engines {
        available.extend(engine.assets.keys().cloned());
    }
    Err(UpdateError::MissingPlatformAsset {
        component: "engine".to_owned(),
        platform: platform.id(),
        available: available.into_iter().collect(),
    })
}

pub fn check_update_with(
    transport: &mut dyn Transport,
    options: &CheckOptions,
) -> Result<UpdateCheck, UpdateError> {
    let discovered = discover_release(transport, options)?;
    let manifest = fetch_release_manifest(transport, &discovered.manifest_url)?;
    let launcher_asset = select_launcher(&manifest, options.platform)?;
    let engine_asset = select_engine(&manifest, options.platform)?;

    let launcher_status = VersionStatus {
        installed: Some(options.installed_launcher.clone()),
        available: launcher_asset.version.clone(),
        relation: classify_version(
            Some(options.installed_launcher.as_str()),
            &launcher_asset.version,
        ),
    };
    let engine_status = VersionStatus {
        installed: options.installed_engine.clone(),
        available: engine_asset.version.clone(),
        relation: classify_version(options.installed_engine.as_deref(), &engine_asset.version),
    };

    let official_build = options.official_build && manifest.official_build();
    let update_available = launcher_status.update_available() || engine_status.update_available();
    let state = if !official_build {
        UpdateState::DevBuild
    } else if update_available {
        UpdateState::UpdateAvailable
    } else {
        UpdateState::UpToDate
    };

    Ok(UpdateCheck {
        source: discovered.source,
        tag: discovered.tag,
        channel: options.channel,
        platform: options.platform,
        prerelease: discovered.prerelease,
        build: manifest.build.clone(),
        launcher: launcher_status,
        launcher_asset,
        engine: engine_status,
        engine_asset,
        update_available: official_build && update_available,
        state,
    })
}

pub fn check_update(options: &CheckOptions) -> Result<UpdateCheck, UpdateError> {
    let mut transport = UreqTransport::default();
    check_update_with(&mut transport, options)
}

pub fn load_release_metadata(text: &str) -> Result<ReleaseManifest, String> {
    super::manifest::parse_release(text)
}


// --- Self-Update (Phase 5.2): Staging, Helfer-Uebergabe, Ergebnis -----------------

use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Child, Command};

use super::download::{self, sha256_file, DownloadOptions};
use super::lock::Lock;

pub const UPDATE_STAGING_DIR: &str = ".comi-update";
pub const UPDATE_RESULT_FILE: &str = ".comi-update-result.json";
pub const UPDATE_STAGED_LAUNCHER: &str = "launcher.new";
pub const UPDATE_HELPER_BASE: &str = "update_helper";

/// Returns the staging directory next to the installation.
pub fn staging_dir(install_dir: &Path) -> PathBuf {
    install_dir.join(UPDATE_STAGING_DIR)
}

/// Returns the result file written by the helper and consumed on next startup.
pub fn result_path(install_dir: &Path) -> PathBuf {
    install_dir.join(UPDATE_RESULT_FILE)
}

/// Platform-specific staged helper filename (keeps the `.exe` suffix on Windows).
pub fn staged_helper_name() -> &'static str {
    if cfg!(windows) {
        "update_helper.exe"
    } else {
        UPDATE_HELPER_BASE
    }
}

pub fn staged_helper_path(install_dir: &Path) -> PathBuf {
    staging_dir(install_dir).join(staged_helper_name())
}

pub fn staged_launcher_path(install_dir: &Path) -> PathBuf {
    staging_dir(install_dir).join(UPDATE_STAGED_LAUNCHER)
}

fn is_reserved_windows_name(name: &str) -> bool {
    let base = name.split('.').next().unwrap_or(name).to_ascii_uppercase();
    matches!(
        base.as_str(),
        "CON" | "PRN" | "AUX" | "NUL" | "COM1" | "COM2" | "COM3" | "COM4" | "COM5" | "COM6"
            | "COM7" | "COM8" | "COM9" | "LPT1" | "LPT2" | "LPT3" | "LPT4" | "LPT5" | "LPT6"
            | "LPT7" | "LPT8" | "LPT9"
    )
}

fn validate_staging_name(name: &str, path: &Path) -> Result<(), String> {
    if name.is_empty() || name.contains('/') || name.contains('\\') || name.contains('\0') {
        return Err(format!(
            "entry {name:?} at {}: name contains a path separator or NUL",
            path.display()
        ));
    }
    if name.contains(':') {
        return Err(format!(
            "entry {name:?} at {}: name contains ':'",
            path.display()
        ));
    }
    if name.ends_with('.') || name.ends_with(' ') {
        return Err(format!(
            "entry {name:?} at {}: name ends with dot or space",
            path.display()
        ));
    }
    if is_reserved_windows_name(name) {
        return Err(format!(
            "entry {name:?} at {}: name uses a reserved Windows name",
            path.display()
        ));
    }
    Ok(())
}

/// Validates the staging directory before it is handed to the update helper.
/// Only the lock, the platform-specific helper and the staged launcher are
/// allowed, each as a regular file. Symlinks, directories, extra entries and
/// unsafe Windows names (path separators, `:`, trailing dot/space, DOS device
/// names) are rejected with the offending entry name and reason.
pub fn validate_staging_dir(dir: &Path) -> Result<(), String> {
    let entries = fs::read_dir(dir).map_err(|e| format!("cannot read {}: {e}", dir.display()))?;
    for entry in entries {
        let entry =
            entry.map_err(|e| format!("cannot read entry in {}: {e}", dir.display()))?;
        let path = entry.path();
        let raw = entry.file_name();
        let name = match raw.to_str() {
            Some(name) => name,
            None => {
                return Err(format!(
                    "entry {:?} at {}: non-UTF-8 entry name",
                    raw.to_string_lossy(),
                    path.display()
                ));
            }
        };
        validate_staging_name(name, &path)?;
        let meta = fs::symlink_metadata(&path)
            .map_err(|e| format!("cannot stat {}: {e}", path.display()))?;
        let file_type = meta.file_type();
        if file_type.is_symlink() {
            return Err(format!(
                "entry {name:?} at {}: symlink not allowed",
                path.display()
            ));
        }
        if file_type.is_dir() {
            return Err(format!(
                "entry {name:?} at {}: directory not allowed",
                path.display()
            ));
        }
        if !file_type.is_file() {
            return Err(format!(
                "entry {name:?} at {}: not a regular file",
                path.display()
            ));
        }
        let allowed = name == "lock"
            || name == staged_helper_name()
            || name == UPDATE_STAGED_LAUNCHER;
        if !allowed {
            return Err(format!(
                "entry {name:?} at {}: not an allowed staging entry",
                path.display()
            ));
        }
    }
    Ok(())
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ApplyError {
    MissingHelperAsset {
        platform: String,
    },
    InvalidAsset {
        component: String,
        reason: String,
    },
    Download {
        component: String,
        message: String,
    },
    Aborted {
        component: String,
        message: String,
    },
    HashMismatch {
        component: String,
        expected: String,
        actual: String,
    },
    Io(String),
    Helper(String),
    InvalidResult(String),
}

impl ApplyError {
    pub fn code(&self) -> &'static str {
        match self {
            ApplyError::MissingHelperAsset { .. } => "missing_helper_asset",
            ApplyError::InvalidAsset { .. } => "invalid_asset",
            ApplyError::Download { .. } => "download",
            ApplyError::Aborted { .. } => "aborted",
            ApplyError::HashMismatch { .. } => "hash_mismatch",
            ApplyError::Io(_) => "io",
            ApplyError::Helper(_) => "helper",
            ApplyError::InvalidResult(_) => "invalid_result",
        }
    }
}

impl fmt::Display for ApplyError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ApplyError::MissingHelperAsset { platform } => {
                write!(f, "update helper asset is missing for platform {platform}")
            }
            ApplyError::InvalidAsset { component, reason } => {
                write!(f, "{component}: invalid asset: {reason}")
            }
            ApplyError::Download { component, message } => {
                write!(f, "{component}: download failed: {message}")
            }
            ApplyError::Aborted { component, message } => {
                write!(f, "{component}: aborted: {message}")
            }
            ApplyError::HashMismatch {
                component,
                expected,
                actual,
            } => write!(
                f,
                "{component}: sha256 mismatch: expected {expected}, got {actual}"
            ),
            ApplyError::Io(message) => write!(f, "update staging: {message}"),
            ApplyError::Helper(message) => write!(f, "update helper: {message}"),
            ApplyError::InvalidResult(message) => write!(f, "update result: {message}"),
        }
    }
}

impl std::error::Error for ApplyError {}

pub type UpdateFetch<'a> =
    dyn FnMut(&str, &Path, u64, &str) -> Result<(), String> + 'a;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct StageRequest {
    pub install_dir: PathBuf,
    pub launcher_path: PathBuf,
    pub platform: String,
    pub from_version: String,
    pub to_version: String,
    pub launcher_asset: Asset,
    pub helper_asset: Option<Asset>,
}

impl StageRequest {
    pub fn new(
        install_dir: impl Into<PathBuf>,
        launcher_path: impl Into<PathBuf>,
        platform: impl Into<String>,
        from_version: impl Into<String>,
        to_version: impl Into<String>,
        launcher_asset: Asset,
        helper_asset: Option<Asset>,
    ) -> Self {
        Self {
            install_dir: install_dir.into(),
            launcher_path: launcher_path.into(),
            platform: platform.into(),
            from_version: from_version.into(),
            to_version: to_version.into(),
            launcher_asset,
            helper_asset,
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct StagedUpdate {
    pub install_dir: PathBuf,
    pub launcher_path: PathBuf,
    pub helper_path: PathBuf,
    pub staged_launcher_path: PathBuf,
    pub staging_dir: PathBuf,
    pub result_path: PathBuf,
    pub from_version: String,
    pub to_version: String,
    pub expected_sha256: String,
}

fn verify_asset_file(path: &Path, asset: &Asset) -> bool {
    let Ok(meta) = fs::metadata(path) else {
        return false;
    };
    if !meta.is_file() || meta.len() != asset.size {
        return false;
    }
    sha256_file(path)
        .map(|actual| actual == asset.sha256)
        .unwrap_or(false)
}

#[cfg(unix)]
fn make_executable(path: &Path) -> Result<(), String> {
    use std::os::unix::fs::PermissionsExt;
    let mut perms = fs::metadata(path)
        .map_err(|e| format!("cannot stat {}: {e}", path.display()))?
        .permissions();
    perms.set_mode(perms.mode() | 0o755);
    fs::set_permissions(path, perms)
        .map_err(|e| format!("cannot mark {} executable: {e}", path.display()))
}

#[cfg(not(unix))]
fn make_executable(_path: &Path) -> Result<(), String> {
    Ok(())
}

fn is_abort_message(message: &str) -> bool {
    let text = message.to_ascii_lowercase();
    text.contains("cancel") || text.contains("abort") || text.contains("storn")
}

fn ensure_staged(
    component: &str,
    asset: &Asset,
    dest: &Path,
    fetch: &mut UpdateFetch<'_>,
) -> Result<bool, ApplyError> {
    asset.validate().map_err(|reason| ApplyError::InvalidAsset {
        component: component.to_owned(),
        reason,
    })?;
    if verify_asset_file(dest, asset) {
        make_executable(dest).map_err(ApplyError::Io)?;
        return Ok(false);
    }
    let file_name = dest
        .file_name()
        .and_then(|n| n.to_str())
        .unwrap_or("download");
    let tmp = dest.with_file_name(format!("{file_name}.download"));
    let _ = fs::remove_file(&tmp);
    if let Some(parent) = dest.parent().filter(|p| !p.as_os_str().is_empty()) {
        fs::create_dir_all(parent).map_err(|e| {
            ApplyError::Io(format!("cannot create {}: {e}", parent.display()))
        })?;
    }
    if let Err(message) = fetch(&asset.url, &tmp, asset.size, &asset.sha256) {
        let _ = fs::remove_file(&tmp);
        return Err(if is_abort_message(&message) {
            ApplyError::Aborted {
                component: component.to_owned(),
                message,
            }
        } else {
            ApplyError::Download {
                component: component.to_owned(),
                message,
            }
        });
    }
    let meta = match fs::metadata(&tmp) {
        Ok(meta) => meta,
        Err(err) => {
            let _ = fs::remove_file(&tmp);
            return Err(ApplyError::Download {
                component: component.to_owned(),
                message: format!("downloaded file missing: {err}"),
            });
        }
    };
    if meta.len() != asset.size {
        let len = meta.len();
        let _ = fs::remove_file(&tmp);
        return Err(ApplyError::Download {
            component: component.to_owned(),
            message: format!("size {len} does not match expected {}", asset.size),
        });
    }
    let actual = sha256_file(&tmp).map_err(|e| {
        let _ = fs::remove_file(&tmp);
        ApplyError::Io(e)
    })?;
    if actual != asset.sha256 {
        let _ = fs::remove_file(&tmp);
        return Err(ApplyError::HashMismatch {
            component: component.to_owned(),
            expected: asset.sha256.clone(),
            actual,
        });
    }
    let _ = fs::remove_file(dest);
    fs::rename(&tmp, dest).map_err(|e| {
        let _ = fs::remove_file(&tmp);
        ApplyError::Io(format!(
            "cannot move {} to {}: {e}",
            tmp.display(),
            dest.display()
        ))
    })?;
    make_executable(dest).map_err(ApplyError::Io)?;
    Ok(true)
}

/// Stages the update helper and new launcher binary next to the installation.
/// Both files are verified against the release manifest SHA-256; already
/// verified staged files are reused without downloading again.
pub fn stage_update_with(
    req: &StageRequest,
    fetch: &mut UpdateFetch<'_>,
) -> Result<StagedUpdate, ApplyError> {
    let helper_asset = req.helper_asset.as_ref().ok_or_else(|| {
        ApplyError::MissingHelperAsset {
            platform: req.platform.clone(),
        }
    })?;
    let staging = staging_dir(&req.install_dir);
    fs::create_dir_all(&staging)
        .map_err(|e| ApplyError::Io(format!("cannot create {}: {e}", staging.display())))?;
    let _lock = Lock::acquire(&staging.join("lock")).map_err(ApplyError::Io)?;

    let helper_path = staged_helper_path(&req.install_dir);
    ensure_staged("update helper", helper_asset, &helper_path, fetch)?;

    let staged_launcher = staged_launcher_path(&req.install_dir);
    ensure_staged("launcher", &req.launcher_asset, &staged_launcher, fetch)?;

    validate_staging_dir(&staging).map_err(ApplyError::Io)?;

    Ok(StagedUpdate {
        install_dir: req.install_dir.clone(),
        launcher_path: req.launcher_path.clone(),
        helper_path,
        staged_launcher_path: staged_launcher,
        staging_dir: staging,
        result_path: result_path(&req.install_dir),
        from_version: req.from_version.clone(),
        to_version: req.to_version.clone(),
        expected_sha256: req.launcher_asset.sha256.clone(),
    })
}

/// Downloads via the default network transport and stages the update.
pub fn stage_update(req: &StageRequest) -> Result<StagedUpdate, ApplyError> {
    let opts = DownloadOptions::default();
    let mut fetch = |url: &str, dest: &Path, size: u64, sha256: &str| {
        download::download_to(url, dest, size, sha256, &opts, &mut |_, _| true)
    };
    stage_update_with(req, &mut fetch)
}

/// Starts the staged helper after waiting for the current launcher process to
/// exit (the helper polls `wait_pid`). The caller is expected to exit promptly.
pub fn launch_update_helper(
    staged: &StagedUpdate,
    wait_pid: u32,
) -> Result<Child, ApplyError> {
    Command::new(&staged.helper_path)
        .arg("--launcher")
        .arg(&staged.launcher_path)
        .arg("--staged")
        .arg(&staged.staged_launcher_path)
        .arg("--staging")
        .arg(&staged.staging_dir)
        .arg("--result")
        .arg(&staged.result_path)
        .arg("--wait-pid")
        .arg(wait_pid.to_string())
        .arg("--from-version")
        .arg(&staged.from_version)
        .arg("--to-version")
        .arg(&staged.to_version)
        .arg("--sha256")
        .arg(&staged.expected_sha256)
        .spawn()
        .map_err(|e| {
            ApplyError::Helper(format!(
                "cannot start update helper {}: {e}",
                staged.helper_path.display()
            ))
        })
}

/// Stages and hands over to the helper in one call.
pub fn begin_self_update_with(
    req: &StageRequest,
    fetch: &mut UpdateFetch<'_>,
    wait_pid: u32,
) -> Result<StagedUpdate, ApplyError> {
    let staged = stage_update_with(req, fetch)?;
    let _child = launch_update_helper(&staged, wait_pid)?;
    Ok(staged)
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum UpdateResultStatus {
    Applied,
    RolledBack,
}

impl UpdateResultStatus {
    pub fn id(self) -> &'static str {
        match self {
            UpdateResultStatus::Applied => "applied",
            UpdateResultStatus::RolledBack => "rolled_back",
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct UpdateResult {
    pub schema: u32,
    pub status: UpdateResultStatus,
    pub from_version: String,
    pub to_version: String,
    pub restored_version: String,
    pub message: String,
}

impl UpdateResult {
    pub fn default_message(&self) -> String {
        match self.status {
            UpdateResultStatus::Applied => {
                format!("Launcher auf {} aktualisiert.", self.to_version)
            }
            UpdateResultStatus::RolledBack => format!(
                "Update auf {} fehlgeschlagen; Launcher {} wiederhergestellt.",
                self.to_version, self.restored_version
            ),
        }
    }

    /// Short text for the startup notice: either the new or restored version.
    pub fn notice(&self) -> String {
        if self.message.trim().is_empty() {
            self.default_message()
        } else {
            self.message.clone()
        }
    }
}

pub fn parse_update_result(text: &str) -> Result<UpdateResult, ApplyError> {
    let root = json::parse(text)
        .map_err(|e| ApplyError::InvalidResult(format!("cannot parse: {e}")))?;
    let schema = root
        .num_field("schema")
        .ok_or_else(|| ApplyError::InvalidResult("missing field `schema`".to_owned()))?;
    if schema.fract() != 0.0 || schema != 1.0 {
        return Err(ApplyError::InvalidResult(format!(
            "unsupported schema {schema}"
        )));
    }
    let status = match root.str_field("status") {
        Some("applied") => UpdateResultStatus::Applied,
        Some("rolled_back") => UpdateResultStatus::RolledBack,
        Some(other) => {
            return Err(ApplyError::InvalidResult(format!(
                "unknown status {other:?}"
            )))
        }
        None => {
            return Err(ApplyError::InvalidResult(
                "missing field `status`".to_owned(),
            ))
        }
    };
    let required = |key: &str| -> Result<String, ApplyError> {
        root.str_field(key)
            .map(str::to_owned)
            .ok_or_else(|| ApplyError::InvalidResult(format!("missing field `{key}`")))
    };
    let from_version = required("from_version")?;
    let to_version = required("to_version")?;
    let restored_version = root
        .str_field("restored_version")
        .map(str::to_owned)
        .unwrap_or_else(|| match status {
            UpdateResultStatus::Applied => to_version.clone(),
            UpdateResultStatus::RolledBack => from_version.clone(),
        });
    let message = root.str_field("message").unwrap_or("").to_owned();
    let mut result = UpdateResult {
        schema: 1,
        status,
        from_version,
        to_version,
        restored_version,
        message,
    };
    if result.message.trim().is_empty() {
        result.message = result.default_message();
    }
    Ok(result)
}

pub fn read_update_result(path: &Path) -> Result<Option<UpdateResult>, ApplyError> {
    match fs::read_to_string(path) {
        Ok(text) => parse_update_result(&text).map(Some),
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => Ok(None),
        Err(err) => Err(ApplyError::InvalidResult(format!(
            "cannot read {}: {err}",
            path.display()
        ))),
    }
}

/// Removes stale staging after the helper has finished. Skips cleanup when a
/// live process still holds the staging lock.
pub fn cleanup_update_staging(install_dir: &Path) {
    let staging = staging_dir(install_dir);
    if !staging.exists() {
        return;
    }
    let Ok(_lock) = Lock::acquire(&staging.join("lock")) else {
        return;
    };
    let _ = fs::remove_dir_all(&staging);
}

/// Reads the helper result on launcher startup, removes the result file and
/// cleans staging. Returns `None` when no update result is present.
pub fn take_update_result(install_dir: &Path) -> Result<Option<UpdateResult>, ApplyError> {
    let path = result_path(install_dir);
    let result = read_update_result(&path)?;
    if path.exists() {
        let _ = fs::remove_file(&path);
    }
    cleanup_update_staging(install_dir);
    Ok(result)
}


// --- Rollback auf vorherige stabile Version (Phase 5.3) --------------------------

use std::sync::atomic::{AtomicU64, Ordering as AtomicOrdering};

use super::archive::{self, Limits};
use super::state::{self, StateDoc};

pub const ROLLBACK_STAGING_DIR: &str = ".comi-rollback";

static ROLLBACK_COUNTER: AtomicU64 = AtomicU64::new(0);

pub fn rollback_staging_dir(install_dir: &Path) -> PathBuf {
    install_dir.join(ROLLBACK_STAGING_DIR)
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RollbackRelease {
    pub tag: String,
    pub manifest_url: String,
    pub launcher_version: String,
    pub engine_version: Option<String>,
    pub build: BuildMetadata,
    pub launcher_asset: Result<SelectedAsset, UpdateError>,
    pub engine_asset: Result<SelectedAsset, UpdateError>,
    pub installed: bool,
    pub older_than_installed: bool,
    pub official_build: bool,
}

impl RollbackRelease {
    pub fn selectable(&self) -> bool {
        !self.installed
            && self.older_than_installed
            && self.official_build
            && self.launcher_asset.is_ok()
            && self.engine_asset.is_ok()
    }

    pub fn unavailable_reason(&self) -> Option<String> {
        if self.installed {
            return Some("installierte Version".to_owned());
        }
        if !self.official_build {
            return Some("kein offizielles Release".to_owned());
        }
        if let Err(err) = &self.launcher_asset {
            return Some(err.to_string());
        }
        if let Err(err) = &self.engine_asset {
            return Some(err.to_string());
        }
        if !self.older_than_installed {
            return Some("nicht aelter als die installierte Version".to_owned());
        }
        None
    }

    pub fn status_labels(&self) -> Vec<String> {
        let mut labels = Vec::new();
        if self.installed {
            labels.push("installiert".to_owned());
        } else if self.selectable() {
            labels.push("rollback verfuegbar".to_owned());
        } else if let Some(reason) = self.unavailable_reason() {
            labels.push(format!("nicht auswaehlbar: {reason}"));
        }
        labels
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
struct ApiReleaseEntry {
    tag: String,
    manifest_url: String,
}

fn api_release_entries(
    transport: &mut dyn Transport,
    options: &CheckOptions,
) -> Result<Vec<ApiReleaseEntry>, UpdateError> {
    let url = format!(
        "{}/repos/{}/releases?per_page=100",
        options.api_base.trim_end_matches('/'),
        options.repo.trim_matches('/')
    );
    let response = get_response(transport, &url, Some("application/vnd.github+json"), true)?;
    if is_rate_limited(&response) {
        return Err(rate_limit_error(&response, &url));
    }
    if response.status == 404 {
        return Err(UpdateError::NoRelease {
            repo: options.repo.clone(),
            channel: Channel::Stable,
        });
    }
    check_status(&response, &url)?;
    let text = response.text()?;
    let root = json::parse(text)
        .map_err(|e| UpdateError::InvalidResponse(format!("GitHub releases API: {e}")))?;
    let entries = root
        .arr()
        .map_err(|e| UpdateError::InvalidResponse(format!("GitHub releases API: {e}")))?;
    let mut out = Vec::new();
    for (index, entry) in entries.iter().enumerate() {
        let ctx = format!("GitHub releases API entry[{index}]");
        entry
            .fields()
            .map_err(|e| UpdateError::InvalidResponse(format!("{ctx}: {e}")))?;
        let tag = entry
            .str_field("tag_name")
            .ok_or_else(|| UpdateError::InvalidResponse(format!("{ctx}: missing `tag_name`")))?
            .trim()
            .to_owned();
        if tag.is_empty() {
            return Err(UpdateError::InvalidResponse(format!("{ctx}: empty `tag_name`")));
        }
        let draft =
            bool_field(entry, "draft", false, &ctx).map_err(UpdateError::InvalidResponse)?;
        let flagged_prerelease = bool_field(entry, "prerelease", false, &ctx)
            .map_err(UpdateError::InvalidResponse)?;
        if draft || flagged_prerelease || is_prerelease_tag(&tag) {
            continue;
        }
        if parse_semver(&tag).is_none() {
            continue;
        }
        let asset_url = api_release_json_url(entry, &ctx).map_err(UpdateError::InvalidResponse)?;
        let manifest_url = asset_url.unwrap_or_else(|| release_json_url(options, &tag));
        out.push(ApiReleaseEntry { tag, manifest_url });
    }
    out.sort_by(|a, b| compare_release_versions(&b.tag, &a.tag));
    Ok(out)
}

fn primary_engine_version(manifest: &ReleaseManifest) -> Option<String> {
    manifest
        .engines
        .iter()
        .max_by(|a, b| compare_release_versions(&a.version, &b.version))
        .map(|engine| engine.version.clone())
}

/// Lists stable releases from the GitHub releases API that are older than the
/// installed launcher/engine pair. Each release's `release.json` is fetched so
/// rows carry the real launcher/engine versions and asset availability.
pub fn list_rollback_releases_with(
    transport: &mut dyn Transport,
    options: &CheckOptions,
) -> Result<Vec<RollbackRelease>, UpdateError> {
    let entries = api_release_entries(transport, options)?;
    let mut rows = Vec::new();
    for entry in entries {
        let manifest = match fetch_release_manifest(transport, &entry.manifest_url) {
            Ok(manifest) => manifest,
            Err(UpdateError::HttpStatus { status: 404, .. }) => continue,
            Err(err) => return Err(err),
        };
        let launcher_version = manifest.launcher.version.clone();
        let engine_version = primary_engine_version(&manifest);
        let launcher_asset = select_launcher(&manifest, options.platform);
        let engine_asset = select_engine(&manifest, options.platform);
        let official_build = manifest.official_build()
            && manifest.launcher.official_build
            && manifest.engines.iter().all(|engine| engine.official_build);

        let launcher_relation = compare_release_versions(
            &launcher_version,
            &options.installed_launcher,
        );
        let engine_relation = match (&engine_version, &options.installed_engine) {
            (Some(candidate), Some(installed)) => {
                Some(compare_release_versions(candidate, installed))
            }
            _ => None,
        };
        let launcher_older = launcher_relation == Ordering::Less;
        let launcher_same = launcher_relation == Ordering::Equal;
        let launcher_newer = launcher_relation == Ordering::Greater;
        let engine_older = engine_relation == Some(Ordering::Less);
        let engine_same = engine_relation.is_none() || engine_relation == Some(Ordering::Equal);
        let engine_newer = engine_relation == Some(Ordering::Greater);
        let installed = launcher_same && engine_same;
        let older_than_installed =
            !installed && !launcher_newer && !engine_newer && (launcher_older || engine_older);

        rows.push(RollbackRelease {
            tag: entry.tag,
            manifest_url: entry.manifest_url,
            launcher_version,
            engine_version,
            build: manifest.build.clone(),
            launcher_asset,
            engine_asset,
            installed,
            older_than_installed,
            official_build,
        });
    }
    rows.sort_by(|a, b| compare_release_versions(&b.tag, &a.tag));
    Ok(rows)
}

/// Fetches the `release.json` of a specific release tag.
pub fn release_manifest_for_tag_with(
    transport: &mut dyn Transport,
    options: &CheckOptions,
    tag: &str,
) -> Result<ReleaseManifest, UpdateError> {
    let url = release_json_url(options, tag);
    fetch_release_manifest(transport, &url)
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum RollbackError {
    InvalidTarget {
        target: String,
        version: String,
    },
    NotStable {
        version: String,
    },
    NonOfficial,
    AlreadyCurrent {
        version: String,
    },
    NotOlder {
        target: String,
        installed: String,
    },
    MissingPlatformAsset {
        component: String,
        platform: String,
        available: Vec<String>,
    },
    InvalidAsset {
        component: String,
        reason: String,
    },
    Download {
        component: String,
        message: String,
    },
    Aborted {
        component: String,
        message: String,
    },
    HashMismatch {
        component: String,
        expected: String,
        actual: String,
    },
    InvalidPackage {
        component: String,
        message: String,
    },
    Io(String),
    State(String),
}

impl RollbackError {
    pub fn code(&self) -> &'static str {
        match self {
            RollbackError::InvalidTarget { .. } => "invalid_target",
            RollbackError::NotStable { .. } => "not_stable",
            RollbackError::NonOfficial => "non_official",
            RollbackError::AlreadyCurrent { .. } => "already_current",
            RollbackError::NotOlder { .. } => "not_older",
            RollbackError::MissingPlatformAsset { .. } => "missing_platform_asset",
            RollbackError::InvalidAsset { .. } => "invalid_asset",
            RollbackError::Download { .. } => "download",
            RollbackError::Aborted { .. } => "aborted",
            RollbackError::HashMismatch { .. } => "hash_mismatch",
            RollbackError::InvalidPackage { .. } => "invalid_package",
            RollbackError::Io(_) => "io",
            RollbackError::State(_) => "state",
        }
    }
}

impl fmt::Display for RollbackError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            RollbackError::InvalidTarget { target, version } => write!(
                f,
                "rollback target {target:?} does not match release version {version:?}"
            ),
            RollbackError::NotStable { version } => {
                write!(f, "rollback version {version:?} is not a stable semver release")
            }
            RollbackError::NonOfficial => {
                write!(f, "rollback target is not an official release build")
            }
            RollbackError::AlreadyCurrent { version } => {
                write!(f, "version {version} is already installed; nothing to roll back")
            }
            RollbackError::NotOlder { target, installed } => write!(
                f,
                "rollback target {target} is not older than installed version {installed}"
            ),
            RollbackError::MissingPlatformAsset {
                component,
                platform,
                available,
            } => write!(
                f,
                "missing platform asset for {component} on {platform} (available: {})",
                if available.is_empty() {
                    "none".to_owned()
                } else {
                    available.join(", ")
                }
            ),
            RollbackError::InvalidAsset { component, reason } => {
                write!(f, "{component}: invalid asset: {reason}")
            }
            RollbackError::Download { component, message } => {
                write!(f, "{component}: download failed: {message}")
            }
            RollbackError::Aborted { component, message } => {
                write!(f, "{component}: aborted: {message}")
            }
            RollbackError::HashMismatch {
                component,
                expected,
                actual,
            } => write!(
                f,
                "{component}: sha256 mismatch: expected {expected}, got {actual}"
            ),
            RollbackError::InvalidPackage { component, message } => {
                write!(f, "{component}: invalid package: {message}")
            }
            RollbackError::Io(message) => write!(f, "rollback staging: {message}"),
            RollbackError::State(message) => write!(f, "rollback state: {message}"),
        }
    }
}

impl std::error::Error for RollbackError {}

#[derive(Debug, Clone)]
pub struct RollbackRequest {
    pub install_dir: PathBuf,
    pub launcher_path: PathBuf,
    pub engine_dir: PathBuf,
    pub state_path: PathBuf,
    pub platform: Platform,
    pub target_tag: String,
    pub manifest: ReleaseManifest,
}

impl RollbackRequest {
    pub fn new(
        install_dir: impl Into<PathBuf>,
        launcher_path: impl Into<PathBuf>,
        engine_dir: impl Into<PathBuf>,
        state_path: impl Into<PathBuf>,
        platform: Platform,
        target_tag: impl Into<String>,
        manifest: ReleaseManifest,
    ) -> Self {
        Self {
            install_dir: install_dir.into(),
            launcher_path: launcher_path.into(),
            engine_dir: engine_dir.into(),
            state_path: state_path.into(),
            platform,
            target_tag: target_tag.into(),
            manifest,
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RollbackReport {
    pub tag: String,
    pub platform: String,
    pub from_launcher_version: Option<String>,
    pub from_engine_version: Option<String>,
    pub launcher_version: String,
    pub engine_version: String,
    pub launcher_asset: Asset,
    pub engine_asset: Asset,
    pub launcher_downloaded: bool,
    pub engine_downloaded: bool,
    pub engine_files: Vec<String>,
    pub state_path: PathBuf,
}

fn normalize_tag_version(value: &str) -> &str {
    value.trim().trim_start_matches(['v', 'V'])
}

fn check_rollback_target(
    req: &RollbackRequest,
    state_before: Option<&StateDoc>,
    engine_version: &str,
) -> Result<(), RollbackError> {
    let target = req.target_tag.trim();
    let launcher_version = req.manifest.launcher.version.trim();
    if normalize_tag_version(target) != normalize_tag_version(launcher_version)
        && req.manifest.build.ref_name.as_deref() != Some(target)
    {
        return Err(RollbackError::InvalidTarget {
            target: target.to_owned(),
            version: launcher_version.to_owned(),
        });
    }
    let Some(parsed) = parse_semver(launcher_version) else {
        return Err(RollbackError::NotStable {
            version: launcher_version.to_owned(),
        });
    };
    if !parsed.prerelease.is_empty() {
        return Err(RollbackError::NotStable {
            version: launcher_version.to_owned(),
        });
    }
    let Some(engine_parsed) = parse_semver(engine_version) else {
        return Err(RollbackError::NotStable {
            version: engine_version.to_owned(),
        });
    };
    if !engine_parsed.prerelease.is_empty() {
        return Err(RollbackError::NotStable {
            version: engine_version.to_owned(),
        });
    }
    let Some(doc) = state_before else {
        return Ok(());
    };
    let known_launcher = parse_semver(&doc.launcher_version).is_some();
    let known_engine = parse_semver(&doc.engine_version).is_some();
    let launcher_cmp = known_launcher
        .then(|| compare_release_versions(launcher_version, &doc.launcher_version));
    let engine_cmp =
        known_engine.then(|| compare_release_versions(engine_version, &doc.engine_version));
    let same_launcher = launcher_cmp == Some(Ordering::Equal);
    let same_engine = engine_cmp == Some(Ordering::Equal);
    if same_launcher && same_engine {
        return Err(RollbackError::AlreadyCurrent {
            version: launcher_version.to_owned(),
        });
    }
    if launcher_cmp == Some(Ordering::Greater) || engine_cmp == Some(Ordering::Greater) {
        return Err(RollbackError::NotOlder {
            target: format!("{launcher_version}/{}", engine_version),
            installed: format!("{}/{}", doc.launcher_version, doc.engine_version),
        });
    }
    Ok(())
}

fn validate_rollback_asset(component: &str, asset: &Asset) -> Result<(), RollbackError> {
    asset.validate().map_err(|reason| RollbackError::InvalidAsset {
        component: component.to_owned(),
        reason,
    })
}

fn map_apply_error(err: ApplyError) -> RollbackError {
    match err {
        ApplyError::MissingHelperAsset { platform } => RollbackError::MissingPlatformAsset {
            component: "launcher".to_owned(),
            platform,
            available: Vec::new(),
        },
        ApplyError::InvalidAsset { component, reason } => {
            RollbackError::InvalidAsset { component, reason }
        }
        ApplyError::Download { component, message } => {
            RollbackError::Download { component, message }
        }
        ApplyError::Aborted { component, message } => {
            RollbackError::Aborted { component, message }
        }
        ApplyError::HashMismatch {
            component,
            expected,
            actual,
        } => RollbackError::HashMismatch {
            component,
            expected,
            actual,
        },
        ApplyError::Io(message) => RollbackError::Io(message),
        ApplyError::Helper(message) => RollbackError::Io(message),
        ApplyError::InvalidResult(message) => RollbackError::State(message),
    }
}

fn rollback_temp_sibling(target: &Path, prefix: &str) -> Result<PathBuf, RollbackError> {
    let parent = target
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or_else(|| Path::new("."));
    fs::create_dir_all(parent).map_err(|e| {
        RollbackError::Io(format!("cannot create {}: {e}", parent.display()))
    })?;
    Ok(parent.join(format!(
        "{prefix}-{}-{}",
        std::process::id(),
        ROLLBACK_COUNTER.fetch_add(1, AtomicOrdering::Relaxed)
    )))
}

fn extract_engine_package(
    bytes: &[u8],
    dest: &Path,
    url: &str,
) -> Result<(), String> {
    let lower_url = url.to_ascii_lowercase();
    let looks_zip = bytes.starts_with(b"PK\x03\x04") || bytes.starts_with(b"PK\x05\x06");
    let looks_gzip = bytes.starts_with(&[0x1f, 0x8b]);
    if looks_zip || (!looks_gzip && (lower_url.ends_with(".zip") || lower_url.contains(".zip?"))) {
        archive::extract_zip(bytes, dest, Limits::default())?;
    } else if looks_gzip
        || lower_url.ends_with(".tar.gz")
        || lower_url.ends_with(".tgz")
        || lower_url.contains(".tar.gz?")
    {
        archive::extract_tar_gz(bytes, dest, Limits::default())?;
    } else if lower_url.ends_with(".zip") {
        return Err("engine asset is not a valid zip archive".to_owned());
    } else {
        return Err("engine asset is neither a zip nor a tar.gz archive".to_owned());
    }
    Ok(())
}

fn is_protected_engine_path(rel: &str) -> bool {
    let normalized = rel.replace('\\', "/").to_ascii_lowercase();
    let first = normalized.split('/').next().unwrap_or("");
    matches!(
        first,
        "saves" | "save" | "hd" | "scummvm.ini" | "comi-hd-state.json"
    )
}

fn collect_relative_files(
    root: &Path,
    dir: &Path,
    out: &mut Vec<PathBuf>,
) -> Result<(), RollbackError> {
    let mut entries = fs::read_dir(dir)
        .map_err(|e| RollbackError::Io(format!("cannot read {}: {e}", dir.display())))?
        .collect::<Result<Vec<_>, _>>()
        .map_err(|e| RollbackError::Io(format!("cannot read {}: {e}", dir.display())))?;
    entries.sort_by_key(|entry| entry.file_name());
    for entry in entries {
        let path = entry.path();
        let meta = fs::symlink_metadata(&path)
            .map_err(|e| RollbackError::Io(format!("cannot inspect {}: {e}", path.display())))?;
        if meta.is_dir() {
            collect_relative_files(root, &path, out)?;
        } else if meta.is_file() {
            let rel = path
                .strip_prefix(root)
                .map_err(|_| {
                    RollbackError::Io(format!("bad relative path {}", path.display()))
                })?;
            out.push(rel.to_path_buf());
        } else {
            return Err(RollbackError::InvalidPackage {
                component: "engine".to_owned(),
                message: format!("unsupported file type {}", path.display()),
            });
        }
    }
    Ok(())
}

fn make_executable_for_rollback(path: &Path) -> Result<(), RollbackError> {
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let mut perms = fs::metadata(path)
            .map_err(|e| RollbackError::Io(format!("cannot stat {}: {e}", path.display())))?
            .permissions();
        perms.set_mode(perms.mode() | 0o755);
        fs::set_permissions(path, perms).map_err(|e| {
            RollbackError::Io(format!("cannot mark {} executable: {e}", path.display()))
        })?;
    }
    #[cfg(not(unix))]
    let _ = path;
    Ok(())
}

struct AppliedEngineFile {
    rel: String,
    had_original: bool,
    executable: bool,
}

fn restore_engine_files(engine_dir: &Path, backup_dir: &Path, applied: &[AppliedEngineFile]) {
    for item in applied.iter().rev() {
        let target = engine_dir.join(&item.rel);
        if item.had_original {
            let backup = backup_dir.join(&item.rel);
            if let Some(parent) = target.parent() {
                let _ = fs::create_dir_all(parent);
            }
            let _ = fs::copy(&backup, &target);
            if item.executable {
                let _ = make_executable_for_rollback(&target);
            }
        } else {
            let _ = fs::remove_file(&target);
        }
    }
}

fn write_atomic_file(
    target: &Path,
    bytes: &[u8],
    temp: &Path,
    executable: bool,
) -> Result<(), RollbackError> {
    if let Some(parent) = target.parent() {
        fs::create_dir_all(parent)
            .map_err(|e| RollbackError::Io(format!("cannot create {}: {e}", parent.display())))?;
    }
    let _ = fs::remove_file(temp);
    fs::write(temp, bytes)
        .map_err(|e| RollbackError::Io(format!("cannot write {}: {e}", temp.display())))?;
    if executable {
        make_executable_for_rollback(temp)?;
    }
    if let Err(err) = fs::rename(temp, target) {
        let _ = fs::remove_file(temp);
        return Err(RollbackError::Io(format!(
            "cannot move {} to {}: {err}",
            temp.display(),
            target.display()
        )));
    }
    Ok(())
}

fn apply_engine_package(
    staged_package: &Path,
    asset: &Asset,
    engine_dir: &Path,
    backup_dir: &Path,
) -> Result<(Vec<String>, Vec<AppliedEngineFile>), RollbackError> {
    let bytes = fs::read(staged_package).map_err(|e| {
        RollbackError::Io(format!(
            "cannot read engine package {}: {e}",
            staged_package.display()
        ))
    })?;
    let extract_dir = rollback_temp_sibling(engine_dir, ".comi-rollback-engine-extract")?;
    let _ = fs::remove_dir_all(&extract_dir);
    let extract_result = extract_engine_package(&bytes, &extract_dir, &asset.url);
    if let Err(message) = extract_result {
        let _ = fs::remove_dir_all(&extract_dir);
        return Err(RollbackError::InvalidPackage {
            component: "engine".to_owned(),
            message,
        });
    }
    let mut files = Vec::new();
    let collect_result = collect_relative_files(&extract_dir, &extract_dir, &mut files);
    if let Err(err) = collect_result {
        let _ = fs::remove_dir_all(&extract_dir);
        return Err(err);
    }

    fs::create_dir_all(engine_dir).map_err(|e| {
        let _ = fs::remove_dir_all(&extract_dir);
        RollbackError::Io(format!("cannot create {}: {e}", engine_dir.display()))
    })?;
    let _ = fs::remove_dir_all(backup_dir);
    if let Err(err) = fs::create_dir_all(backup_dir) {
        let _ = fs::remove_dir_all(&extract_dir);
        return Err(RollbackError::Io(format!(
            "cannot create {}: {err}",
            backup_dir.display()
        )));
    }

    let mut applied = Vec::new();
    let mut installed = Vec::new();
    let result = (|| -> Result<(), RollbackError> {
        for rel_path in &files {
            let rel = rel_path.to_string_lossy().replace('\\', "/");
            if is_protected_engine_path(&rel) {
                continue;
            }
            let source = extract_dir.join(rel_path);
            let target = engine_dir.join(rel_path);
            let had_original = target.exists();
            let executable = if had_original {
                #[cfg(unix)]
                {
                    use std::os::unix::fs::PermissionsExt;
                    fs::metadata(&target)
                        .map(|meta| meta.permissions().mode() & 0o111 != 0)
                        .unwrap_or(false)
                }
                #[cfg(not(unix))]
                {
                    true
                }
            } else {
                true
            };
            if had_original {
                let backup = backup_dir.join(rel_path);
                if let Some(parent) = backup.parent() {
                    fs::create_dir_all(parent).map_err(|e| {
                        RollbackError::Io(format!("cannot create {}: {e}", parent.display()))
                    })?;
                }
                fs::copy(&target, &backup).map_err(|e| {
                    RollbackError::Io(format!(
                        "cannot backup {} to {}: {e}",
                        target.display(),
                        backup.display()
                    ))
                })?;
            }
            let data = fs::read(&source).map_err(|e| {
                RollbackError::Io(format!("cannot read {}: {e}", source.display()))
            })?;
            let temp = rollback_temp_sibling(
                &target,
                ".comi-rollback-file",
            )?;
            if let Err(err) = write_atomic_file(&target, &data, &temp, executable) {
                if had_original {
                    let backup = backup_dir.join(rel_path);
                    let _ = fs::copy(&backup, &target);
                }
                return Err(err);
            }
            applied.push(AppliedEngineFile {
                rel: rel.clone(),
                had_original,
                executable,
            });
            installed.push(rel);
        }
        Ok(())
    })();
    let _ = fs::remove_dir_all(&extract_dir);
    match result {
        Ok(()) => Ok((installed, applied)),
        Err(err) => {
            restore_engine_files(engine_dir, backup_dir, &applied);
            let _ = fs::remove_dir_all(backup_dir);
            Err(err)
        }
    }
}

/// Downloads, verifies, and applies a previous stable launcher/engine pair.
/// Saves, `hd/audio`, and other user files are preserved; the state file is
/// only written after both components were applied successfully.
pub fn rollback_with(
    req: &RollbackRequest,
    fetch: &mut UpdateFetch<'_>,
    progress: &mut dyn FnMut(&str, u64, u64),
) -> Result<RollbackReport, RollbackError> {
    let manifest = &req.manifest;
    if !manifest.official_build()
        || !manifest.launcher.official_build
        || manifest.engines.iter().any(|engine| !engine.official_build)
    {
        return Err(RollbackError::NonOfficial);
    }
    let launcher_asset = select_launcher(manifest, req.platform).map_err(|err| match err {
        UpdateError::MissingPlatformAsset {
            component,
            platform,
            available,
        } => RollbackError::MissingPlatformAsset {
            component,
            platform,
            available,
        },
        UpdateError::InvalidResponse(message) => RollbackError::InvalidAsset {
            component: "launcher".to_owned(),
            reason: message,
        },
        other => RollbackError::InvalidAsset {
            component: "launcher".to_owned(),
            reason: other.to_string(),
        },
    })?;
    let engine_asset = select_engine(manifest, req.platform).map_err(|err| match err {
        UpdateError::MissingPlatformAsset {
            component,
            platform,
            available,
        } => RollbackError::MissingPlatformAsset {
            component,
            platform,
            available,
        },
        UpdateError::InvalidResponse(message) => RollbackError::InvalidAsset {
            component: "engine".to_owned(),
            reason: message,
        },
        other => RollbackError::InvalidAsset {
            component: "engine".to_owned(),
            reason: other.to_string(),
        },
    })?;

    validate_rollback_asset("launcher", &launcher_asset.asset)?;
    validate_rollback_asset("engine", &engine_asset.asset)?;

    let state_before = state::read_state(&req.state_path).map_err(RollbackError::State)?;
    check_rollback_target(req, state_before.as_ref(), &engine_asset.version)?;

    let staging = rollback_staging_dir(&req.install_dir);
    fs::create_dir_all(&staging).map_err(|e| {
        RollbackError::Io(format!("cannot create {}: {e}", staging.display()))
    })?;
    let lock = Lock::acquire(&staging.join("lock")).map_err(RollbackError::Io)?;

    let result = (|| -> Result<RollbackReport, RollbackError> {
        let launcher_name = "launcher.rollback";
        let engine_name = format!(
            "engine.rollback-{}",
            launcher_asset
                .asset
                .url
                .rsplit('/')
                .next()
                .filter(|name| !name.is_empty())
                .unwrap_or("package")
        );
        let staged_launcher = staging.join(launcher_name);
        let staged_engine = staging.join(&engine_name);

        progress("download", 0, 2);
        let launcher_downloaded = ensure_staged(
            "launcher",
            &launcher_asset.asset,
            &staged_launcher,
            fetch,
        )
        .map_err(map_apply_error)?;
        progress("download", 1, 2);
        let engine_downloaded =
            ensure_staged("engine", &engine_asset.asset, &staged_engine, fetch)
                .map_err(map_apply_error)?;
        progress("download", 2, 2);

        progress("apply-engine", 0, 1);
        let backup_dir = rollback_temp_sibling(&req.engine_dir, ".comi-rollback-engine-backup")?;
        let (engine_files, applied_engine) = apply_engine_package(
            &staged_engine,
            &engine_asset.asset,
            &req.engine_dir,
            &backup_dir,
        )?;
        progress("apply-engine", 1, 1);

        let launcher_backup_path = staging.join("launcher.backup");
        let launcher_existed = req.launcher_path.exists();
        let launcher_permissions = if launcher_existed {
            Some(fs::metadata(&req.launcher_path).map_err(|e| {
                let _ = restore_engine_files(&req.engine_dir, &backup_dir, &applied_engine);
                RollbackError::Io(format!(
                    "cannot stat launcher {}: {e}",
                    req.launcher_path.display()
                ))
            })?)
        } else {
            None
        };
        if launcher_existed {
            let old_bytes = fs::read(&req.launcher_path).map_err(|e| {
                let _ = restore_engine_files(&req.engine_dir, &backup_dir, &applied_engine);
                RollbackError::Io(format!(
                    "cannot read old launcher {}: {e}",
                    req.launcher_path.display()
                ))
            })?;
            fs::write(&launcher_backup_path, &old_bytes).map_err(|e| {
                let _ = restore_engine_files(&req.engine_dir, &backup_dir, &applied_engine);
                RollbackError::Io(format!(
                    "cannot backup old launcher {}: {e}",
                    launcher_backup_path.display()
                ))
            })?;
        }
        let new_launcher = fs::read(&staged_launcher).map_err(|e| {
            let _ = restore_engine_files(&req.engine_dir, &backup_dir, &applied_engine);
            RollbackError::Io(format!(
                "cannot read staged launcher {}: {e}",
                staged_launcher.display()
            ))
        })?;
        progress("apply-launcher", 0, 1);
        let launcher_temp = rollback_temp_sibling(&req.launcher_path, ".comi-rollback-launcher")?;
        if let Err(err) = write_atomic_file(&req.launcher_path, &new_launcher, &launcher_temp, true) {
            let _ = restore_engine_files(&req.engine_dir, &backup_dir, &applied_engine);
            let _ = fs::remove_dir_all(&backup_dir);
            return Err(err);
        }
        progress("apply-launcher", 1, 1);

        let previous_doc = state_before.as_ref();
        let doc = StateDoc {
            schema: state::SCHEMA,
            launcher_version: manifest.launcher.version.clone(),
            engine_version: engine_asset.version.clone(),
            engine_file_hashes: previous_doc
                .map(|d| d.engine_file_hashes.clone())
                .unwrap_or_default(),
            hd_version: previous_doc
                .map(|d| d.hd_version.clone())
                .filter(|v| !v.trim().is_empty())
                .unwrap_or_else(|| "none".to_owned()),
            hd_path: previous_doc.and_then(|d| d.hd_path.clone()),
            components: previous_doc
                .map(|d| d.components.clone())
                .unwrap_or_default(),
            patches: previous_doc.map(|d| d.patches.clone()).unwrap_or_default(),
            official_build: true,
            engine_channel: previous_doc.and_then(|d| d.engine_channel.clone()),
            language: previous_doc.and_then(|d| d.language.clone()),
            install_dir: previous_doc.and_then(|d| d.install_dir.clone()),
            game_dir: previous_doc.and_then(|d| d.game_dir.clone()),
            hd_base_version: previous_doc.and_then(|d| d.hd_base_version.clone()),
            package_cache: previous_doc.and_then(|d| d.package_cache.clone()),
            last_check: previous_doc.and_then(|d| d.last_check.clone()),
        };
        progress("state", 0, 1);
        if let Err(message) = state::write_state_atomic(&req.state_path, &doc) {
            if launcher_existed {
                if let Ok(old_bytes) = fs::read(&launcher_backup_path) {
                    let restore_temp =
                        rollback_temp_sibling(&req.launcher_path, ".comi-rollback-launcher");
                    if let Ok(restore_temp) = restore_temp {
                        let _ = write_atomic_file(&req.launcher_path, &old_bytes, &restore_temp, true);
                    }
                }
            } else {
                let _ = fs::remove_file(&req.launcher_path);
            }
            if launcher_permissions.is_some() {
                let _ = make_executable_for_rollback(&req.launcher_path);
            }
            let _ = restore_engine_files(&req.engine_dir, &backup_dir, &applied_engine);
            let _ = fs::remove_dir_all(&backup_dir);
            return Err(RollbackError::State(message));
        }
        progress("state", 1, 1);
        let _ = fs::remove_dir_all(&backup_dir);

        let from_launcher_version = state_before
            .as_ref()
            .map(|d| d.launcher_version.clone())
            .filter(|v| !v.trim().is_empty());
        let from_engine_version = state_before
            .as_ref()
            .map(|d| d.engine_version.clone())
            .filter(|v| !v.trim().is_empty());
        progress("done", 1, 1);
        Ok(RollbackReport {
            tag: req.target_tag.clone(),
            platform: req.platform.id(),
            from_launcher_version,
            from_engine_version,
            launcher_version: manifest.launcher.version.clone(),
            engine_version: engine_asset.version.clone(),
            launcher_asset: launcher_asset.asset.clone(),
            engine_asset: engine_asset.asset.clone(),
            launcher_downloaded,
            engine_downloaded,
            engine_files,
            state_path: req.state_path.clone(),
        })
    })();

    drop(lock);
    let _ = fs::remove_dir_all(&staging);
    result
}

/// Network convenience wrapper using the default transport and downloader.
pub fn rollback(req: &RollbackRequest) -> Result<RollbackReport, RollbackError> {
    let opts = DownloadOptions::default();
    let mut fetch = |url: &str, dest: &Path, size: u64, sha256: &str| {
        download::download_to(url, dest, size, sha256, &opts, &mut |_, _| true)
    };
    rollback_with(req, &mut fetch, &mut |_, _, _| {})
}

#[cfg(test)]
mod tests {
    use super::*;

    const VALID_SHA256: &str =
        "0000000000000000000000000000000000000000000000000000000000000000";

    const VALID_RELEASE: &str = r#"{
        "schema": 1,
        "build": {
            "official_build": true,
            "commit": "0123abc",
            "ref": "v0.1.1",
            "built_at": "2026-12-16"
        },
        "launcher": {
            "version": "0.1.1",
            "assets": {
                "linux-x64": {
                    "url": "https://example.test/comi-launcher",
                    "size": 1234,
                    "sha256": "0000000000000000000000000000000000000000000000000000000000000000"
                }
            }
        },
        "engines": [
            {
                "version": "v0.0.76",
                "assets": {
                    "linux-x64": {
                        "url": "https://example.test/comi-engine",
                        "size": 4321,
                        "sha256": "0000000000000000000000000000000000000000000000000000000000000000"
                    }
                }
            }
        ]
    }"#;

    #[test]
    fn parse_windows_x64() {
        assert_eq!(
            Platform::parse("windows-x64").unwrap(),
            Platform::new(Os::Windows, Arch::X64)
        );
    }

    #[test]
    fn parse_linux_x86_64() {
        assert_eq!(
            Platform::parse("linux-x86-64").unwrap(),
            Platform::new(Os::Linux, Arch::X64)
        );
    }

    #[test]
    fn parse_linux_aarch64() {
        assert_eq!(
            Platform::parse("linux-aarch64").unwrap(),
            Platform::new(Os::Linux, Arch::Arm64)
        );
    }

    #[test]
    fn parse_windows_arm64() {
        assert_eq!(
            Platform::parse("windows-arm64").unwrap(),
            Platform::new(Os::Windows, Arch::Arm64)
        );
    }

    #[test]
    fn parse_accepts_uppercase_with_underscores() {
        assert_eq!(
            Platform::parse(" LINUX_X86_64 ").unwrap(),
            Platform::new(Os::Linux, Arch::X64)
        );
    }

    #[test]
    fn parse_rejects_unknown_platform() {
        let err = Platform::parse("plan9-sparc").unwrap_err();
        assert!(err.contains("unknown platform"), "{err}");
    }

    #[test]
    fn parse_macos_variants() {
        assert_eq!(
            Platform::parse("macos-aarch64").unwrap(),
            Platform::new(Os::Macos, Arch::Arm64)
        );
        assert_eq!(
            Platform::parse("darwin-x64").unwrap(),
            Platform::new(Os::Macos, Arch::X64)
        );
    }

    #[test]
    fn platform_and_component_ids() {
        assert_eq!(Platform::new(Os::Windows, Arch::X64).id(), "windows-x64");
        assert_eq!(Platform::new(Os::Linux, Arch::Arm64).id(), "linux-arm64");
        assert_eq!(Platform::new(Os::Macos, Arch::Arm64).id(), "macos-arm64");
        assert_eq!(Os::Windows.id(), "windows");
        assert_eq!(Os::Linux.id(), "linux");
        assert_eq!(Os::Macos.id(), "macos");
        assert_eq!(Arch::X64.id(), "x64");
        assert_eq!(Arch::Arm64.id(), "arm64");
    }

    #[test]
    fn compare_equal_versions() {
        assert_eq!(compare_release_versions("1.2.3", "1.2.3"), Ordering::Equal);
    }

    #[test]
    fn compare_older_and_newer() {
        assert_eq!(compare_release_versions("0.1.1", "0.1.2"), Ordering::Less);
        assert_eq!(
            compare_release_versions("0.1.2", "0.1.1"),
            Ordering::Greater
        );
    }

    #[test]
    fn compare_ignores_v_prefix() {
        assert_eq!(compare_release_versions("v0.2.0", "0.2.0"), Ordering::Equal);
        assert_eq!(compare_release_versions("V0.2.0", "0.1.9"), Ordering::Greater);
    }

    #[test]
    fn compare_multidigit_segments() {
        assert_eq!(
            compare_release_versions("0.10.0", "0.9.0"),
            Ordering::Greater
        );
        assert_eq!(compare_release_versions("0.9.0", "0.10.0"), Ordering::Less);
    }

    #[test]
    fn compare_prerelease_below_stable() {
        assert_eq!(
            compare_release_versions("0.2.0-beta.1", "0.2.0"),
            Ordering::Less
        );
        assert_eq!(
            compare_release_versions("0.2.0", "0.2.0-beta.1"),
            Ordering::Greater
        );
    }

    #[test]
    fn classify_none_installed_is_newer() {
        assert_eq!(
            classify_version(None, "0.1.1"),
            VersionRelation::Newer
        );
        assert_eq!(
            classify_version(Some("   "), "0.1.1"),
            VersionRelation::Newer
        );
    }

    #[test]
    fn classify_same_version() {
        assert_eq!(
            classify_version(Some("v0.1.1"), "0.1.1"),
            VersionRelation::Same
        );
    }

    #[test]
    fn classify_newer_and_older() {
        assert_eq!(
            classify_version(Some("0.1.1"), "0.1.2"),
            VersionRelation::Newer
        );
        assert_eq!(
            classify_version(Some("0.2.0"), "0.1.9"),
            VersionRelation::Older
        );
    }

    #[test]
    fn load_release_metadata_accepts_valid_document() {
        let manifest = load_release_metadata(VALID_RELEASE).expect("valid release");
        assert_eq!(manifest.launcher.version, "0.1.1");
        assert!(manifest.official_build());
        assert_eq!(manifest.build.commit.as_deref(), Some("0123abc"));
        assert_eq!(manifest.build.ref_name.as_deref(), Some("v0.1.1"));
        assert_eq!(manifest.build.built_at.as_deref(), Some("2026-12-16"));
        assert_eq!(manifest.engines.len(), 1);
        assert_eq!(manifest.engines[0].version, "v0.0.76");
        assert_eq!(manifest.engines[0].assets["linux-x64"].size, 4321);

        let asset = &manifest.launcher.assets["linux-x64"];
        assert_eq!(asset.url, "https://example.test/comi-launcher");
        assert_eq!(asset.size, 1234);
        assert_eq!(asset.sha256, VALID_SHA256);
    }

    #[test]
    fn load_release_metadata_rejects_broken_json() {
        let err = load_release_metadata("{").unwrap_err();
        assert!(err.contains("release.json"), "{err}");
    }

    #[test]
    fn load_release_metadata_rejects_wrong_schema() {
        let text = VALID_RELEASE.replace("\"schema\": 1", "\"schema\": 2");
        let err = load_release_metadata(&text).unwrap_err();
        assert!(err.contains("unsupported schema 2"), "{err}");
    }

    #[test]
    fn load_release_metadata_rejects_missing_launcher() {
        let err = load_release_metadata(r#"{"schema": 1, "engines": []}"#).unwrap_err();
        assert!(err.contains("missing field `launcher`"), "{err}");
    }
}
