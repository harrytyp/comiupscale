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
    Ok(SelectedAsset {
        version: manifest.launcher.version.clone(),
        platform_key: key.to_owned(),
        asset: asset.clone(),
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
