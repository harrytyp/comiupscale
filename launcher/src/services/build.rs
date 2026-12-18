//! Selbstbau der Engine aus einem lokalen Repo-Ordner oder einem Remote-Ref
//! (`build/build-all.sh` + `scummvm/fork`): Vorflug, Start als eigener
//! Prozessbaum mit Log und Lock, Abbruch nur des eigenen Baums,
//! Artefaktpruefung und Uebernahme als lokale Engine-Version
//! (`official_build=false`).
//!
//! Remote-Quellen werden als Source-Tarball geladen, sicher entpackt und mit
//! festgehaltenem Commit-SHA an denselben Build-/Adopt-Pfad uebergeben.
//!
//! Der Dienst schreibt nie in die Installation. `adopt` liefert nur die fertigen
//! Werte zurueck; der Aufrufer entscheidet ueber die Uebernahme.

use std::ffi::OsStr;
use std::fs::{self, File};
use std::io::Read;
use std::path::{Path, PathBuf};
use std::process::{Child, Command, ExitStatus, Stdio};
use std::sync::atomic::{AtomicU64, Ordering};
use std::thread;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use sha2::{Digest, Sha256};

use crate::platform;

use super::archive::{extract_tar_gz, Limits as ArchiveLimits};
use super::download::{download_to, sha256_file, DownloadOptions};
use super::json;
use super::lock::Lock;
use super::manifest::is_sha256;

const TOOL_NAMES: [&str; 5] = ["make", "cmake", "pkg-config", "git", "bash"];
pub const REMOTE_REPO: &str = "harrytyp/comiupscale";
pub const DEFAULT_API_BASE: &str = "https://api.github.com/repos/harrytyp/comiupscale";
pub const DEFAULT_ARCHIVE_BASE: &str = "https://github.com/harrytyp/comiupscale/archive";
pub const MAX_TARBALL_BYTES: u64 = 512 * 1024 * 1024;
const MAX_LOOKUP_BYTES: usize = 256 * 1024;
pub const VERSION_TIMEOUT: Duration = Duration::from_secs(10);
const CANCEL_GRACE: Duration = Duration::from_secs(2);
const STOP_POLL: Duration = Duration::from_millis(20);

static TEMP_COUNTER: AtomicU64 = AtomicU64::new(0);

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct BuildSource {
    pub root: PathBuf,
    pub build_script: PathBuf,
    pub fork_dir: PathBuf,
    pub commit_sha: String,
    pub ref_name: String,
    pub dirty: bool,
    pub warnings: Vec<String>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct RemoteRef {
    pub ref_name: String,
    pub commit_sha: String,
    pub archive_url: String,
}

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct ToolchainReport {
    pub available: Vec<String>,
    pub missing: Vec<String>,
}

impl ToolchainReport {
    pub fn ok(&self) -> bool {
        self.missing.is_empty()
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Preflight {
    pub source: BuildSource,
    pub toolchain: ToolchainReport,
}

impl Preflight {
    pub fn ready(&self) -> bool {
        self.toolchain.ok()
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum BinaryFormat {
    Elf,
    Pe,
    MachO,
}

impl BinaryFormat {
    pub fn label(self) -> &'static str {
        match self {
            BinaryFormat::Elf => "ELF",
            BinaryFormat::Pe => "PE",
            BinaryFormat::MachO => "Mach-O",
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ArtifactReport {
    pub path: PathBuf,
    pub size: u64,
    pub format: BinaryFormat,
    pub version: String,
    pub version_output: String,
    pub sha256: String,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct BuildRequest {
    pub source: BuildSource,
    pub log_path: PathBuf,
    pub lock_path: PathBuf,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct BuildExit {
    pub code: Option<i32>,
    pub success: bool,
    pub cancelled: bool,
    pub log_path: PathBuf,
    pub log: String,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct BuildProgress {
    pub lines: usize,
    pub percent: Option<u8>,
    pub last_line: Option<String>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct BuildResult {
    pub official_build: bool,
    pub engine_version: String,
    pub build_time: String,
    pub commit_sha: String,
    pub ref_name: String,
    pub format: BinaryFormat,
    pub artifact_sha256: String,
    pub artifact_path: PathBuf,
}

fn validate_source_paths(root: &Path) -> Result<(PathBuf, PathBuf), String> {
    if !root.exists() {
        return Err(format!(
            "build source: local repo folder {} does not exist",
            root.display()
        ));
    }
    if !root.is_dir() {
        return Err(format!(
            "build source: local repo folder {} is not a directory",
            root.display()
        ));
    }
    let script = root.join("build").join("build-all.sh");
    if !script.exists() {
        return Err(format!(
            "build source: missing build/build-all.sh at {}",
            script.display()
        ));
    }
    if !script.is_file() {
        return Err(format!(
            "build source: build/build-all.sh at {} is not a file",
            script.display()
        ));
    }
    let fork = root.join("scummvm").join("fork");
    if !fork.exists() {
        return Err(format!(
            "build source: missing scummvm/fork at {}",
            fork.display()
        ));
    }
    if !fork.is_dir() {
        return Err(format!(
            "build source: scummvm/fork at {} is not a directory",
            fork.display()
        ));
    }
    Ok((script, fork))
}

fn git_output(root: &Path, args: &[&str]) -> Option<String> {
    let output = Command::new("git")
        .arg("-C")
        .arg(root)
        .args(args)
        .stdin(Stdio::null())
        .stderr(Stdio::null())
        .output()
        .ok()?;
    if !output.status.success() {
        return None;
    }
    let text = String::from_utf8(output.stdout).ok()?;
    let text = text.trim();
    if text.is_empty() {
        None
    } else {
        Some(text.to_owned())
    }
}

pub fn check_source(root: &Path) -> Result<BuildSource, String> {
    let (script, fork) = validate_source_paths(root)?;
    let commit_sha = git_output(root, &["rev-parse", "HEAD"]).unwrap_or_default();
    let mut warnings = Vec::new();
    let ref_name = if commit_sha.is_empty() {
        warnings.push("commit SHA unavailable (not a git checkout?)".to_owned());
        String::new()
    } else {
        git_output(root, &["symbolic-ref", "--short", "HEAD"])
            .or_else(|| git_output(root, &["rev-parse", "--abbrev-ref", "HEAD"]))
            .unwrap_or_else(|| "HEAD".to_owned())
    };
    let mut dirty = false;
    if !commit_sha.is_empty() {
        if let Some(status) = git_output(root, &["status", "--porcelain", "--untracked-files=no"]) {
            if !status.is_empty() {
                dirty = true;
                warnings.push("local checkout has uncommitted changes".to_owned());
            }
        }
    }
    Ok(BuildSource {
        root: root.to_path_buf(),
        build_script: script,
        fork_dir: fork,
        commit_sha,
        ref_name,
        dirty,
        warnings,
    })
}

fn validate_ref_name(ref_name: &str) -> Result<&str, String> {
    let trimmed = ref_name.trim();
    if trimmed.is_empty() {
        return Err("remote source: ref must not be empty".to_owned());
    }
    if trimmed
        .bytes()
        .any(|b| b.is_ascii_control() || b.is_ascii_whitespace())
    {
        return Err(format!(
            "remote source: ref {ref_name:?} contains whitespace or control characters"
        ));
    }
    Ok(trimmed)
}

fn encode_path_segment(value: &str) -> String {
    let mut out = String::new();
    for byte in value.bytes() {
        if byte.is_ascii_alphanumeric() || matches!(byte, b'-' | b'.' | b'_' | b'~') {
            out.push(byte as char);
        } else {
            out.push_str(&format!("%{byte:02X}"));
        }
    }
    out
}

fn normalize_commit_sha(raw: &str) -> Option<String> {
    let text = raw.trim();
    if text.len() == 40 && text.bytes().all(|b| b.is_ascii_hexdigit()) {
        Some(text.to_ascii_lowercase())
    } else {
        None
    }
}

fn remote_agent(opts: &DownloadOptions, follow_redirects: bool) -> ureq::Agent {
    let _ = rustls::crypto::ring::default_provider().install_default();
    ureq::Agent::config_builder()
        .timeout_global(Some(opts.timeout))
        .http_status_as_error(false)
        .max_redirects(if follow_redirects { 10 } else { 0 })
        .max_redirects_will_error(false)
        .build()
        .new_agent()
}

pub fn resolve_remote_ref_with(
    ref_name: &str,
    api_base: &str,
    archive_base: &str,
    opts: &DownloadOptions,
) -> Result<RemoteRef, String> {
    let name = validate_ref_name(ref_name)?;
    let url = format!(
        "{}/commits/{}",
        api_base.trim_end_matches('/'),
        encode_path_segment(name)
    );
    let agent = remote_agent(opts, true);
    let mut response = agent
        .get(&url)
        .header("User-Agent", &opts.user_agent)
        .header("Accept", "application/vnd.github+json")
        .call()
        .map_err(|e| format!("remote source: cannot resolve ref {name:?}: {e}"))?;
    let status = response.status().as_u16();
    if status == 404 || status == 422 {
        return Err(format!(
            "remote source: unknown ref {name:?} in {REMOTE_REPO} (server answered {status})"
        ));
    }
    if status != 200 {
        return Err(format!(
            "remote source: cannot resolve ref {name:?} in {REMOTE_REPO} (server answered {status})"
        ));
    }
    let mut body = Vec::new();
    response
        .body_mut()
        .as_reader()
        .take(MAX_LOOKUP_BYTES as u64 + 1)
        .read_to_end(&mut body)
        .map_err(|e| format!("remote source: cannot read commit lookup for ref {name:?}: {e}"))?;
    if body.len() > MAX_LOOKUP_BYTES {
        return Err(format!(
            "remote source: commit lookup for ref {name:?} exceeds {MAX_LOOKUP_BYTES} bytes"
        ));
    }
    let text = std::str::from_utf8(&body)
        .map_err(|e| format!("remote source: commit lookup for ref {name:?} is not UTF-8: {e}"))?;
    let value = json::parse(text).map_err(|e| {
        format!("remote source: invalid commit lookup response for ref {name:?}: {e}")
    })?;
    let raw = value.str_field("sha").ok_or_else(|| {
        format!("remote source: commit lookup for ref {name:?} has no `sha` field")
    })?;
    let commit_sha = normalize_commit_sha(raw).ok_or_else(|| {
        format!("remote source: commit lookup for ref {name:?} returned invalid sha {raw:?}")
    })?;
    let archive_url = format!(
        "{}/{}.tar.gz",
        archive_base.trim_end_matches('/'),
        commit_sha
    );
    Ok(RemoteRef {
        ref_name: name.to_owned(),
        commit_sha,
        archive_url,
    })
}

pub fn resolve_remote_ref(ref_name: &str) -> Result<RemoteRef, String> {
    resolve_remote_ref_with(
        ref_name,
        DEFAULT_API_BASE,
        DEFAULT_ARCHIVE_BASE,
        &DownloadOptions::default(),
    )
}

fn probe_tarball(url: &str, opts: &DownloadOptions) -> Result<(u64, String), String> {
    let agent = remote_agent(opts, true);
    let mut response = agent
        .get(url)
        .header("User-Agent", &opts.user_agent)
        .call()
        .map_err(|e| format!("remote source: cannot fetch source tarball from {url}: {e}"))?;
    let status = response.status().as_u16();
    if status == 404 {
        return Err(format!("remote source: source tarball not found at {url}"));
    }
    if status != 200 {
        return Err(format!(
            "remote source: server answered {status} for source tarball {url}"
        ));
    }
    let declared = response
        .headers()
        .get("content-length")
        .and_then(|value| value.to_str().ok())
        .and_then(|text| text.parse::<u64>().ok());
    if let Some(len) = declared {
        if len == 0 {
            return Err("remote source: source tarball is empty".to_owned());
        }
        if len > MAX_TARBALL_BYTES {
            return Err(format!(
                "remote source: source tarball is {len} bytes, limit is {MAX_TARBALL_BYTES}"
            ));
        }
    }
    let mut reader = response.body_mut().as_reader();
    let mut hasher = Sha256::new();
    let mut total: u64 = 0;
    let mut buf = [0u8; 65536];
    loop {
        let n = reader.read(&mut buf).map_err(|e| {
            format!("remote source: cannot read source tarball from {url}: {e}")
        })?;
        if n == 0 {
            break;
        }
        total += n as u64;
        if total > MAX_TARBALL_BYTES {
            return Err(format!(
                "remote source: source tarball exceeds the {MAX_TARBALL_BYTES} byte limit"
            ));
        }
        hasher.update(&buf[..n]);
    }
    if total == 0 {
        return Err("remote source: source tarball is empty".to_owned());
    }
    let digest = hasher.finalize();
    let mut sha256 = String::with_capacity(64);
    for byte in digest {
        sha256.push_str(&format!("{byte:02x}"));
    }
    Ok((total, sha256))
}

fn find_extracted_root(extract_dir: &Path) -> Result<PathBuf, String> {
    if extract_dir.join("build").join("build-all.sh").exists() {
        return Ok(extract_dir.to_path_buf());
    }
    let mut dirs = Vec::new();
    let entries = fs::read_dir(extract_dir)
        .map_err(|e| format!("remote source: cannot inspect extracted tarball: {e}"))?;
    for entry in entries {
        let entry = entry
            .map_err(|e| format!("remote source: cannot inspect extracted tarball: {e}"))?;
        let is_dir = entry
            .file_type()
            .map(|kind| kind.is_dir())
            .unwrap_or(false);
        if is_dir {
            dirs.push(entry.path());
        }
    }
    if dirs.len() == 1 {
        Ok(dirs.remove(0))
    } else {
        Ok(extract_dir.to_path_buf())
    }
}

fn validate_remote_source_paths(root: &Path) -> Result<(PathBuf, PathBuf), String> {
    if !root.is_dir() {
        return Err(format!(
            "remote source: extracted tarball has no source folder at {}",
            root.display()
        ));
    }
    let script = root.join("build").join("build-all.sh");
    if !script.is_file() {
        return Err(format!(
            "remote source: extracted tarball is missing build/build-all.sh at {}",
            script.display()
        ));
    }
    let fork = root.join("scummvm").join("fork");
    if !fork.is_dir() {
        return Err(format!(
            "remote source: extracted tarball is missing scummvm/fork at {}",
            fork.display()
        ));
    }
    Ok((script, fork))
}

pub fn fetch_remote_source_with(
    ref_name: &str,
    work_dir: &Path,
    api_base: &str,
    archive_base: &str,
    opts: &DownloadOptions,
) -> Result<BuildSource, String> {
    let resolved = resolve_remote_ref_with(ref_name, api_base, archive_base, opts)?;
    fs::create_dir_all(work_dir).map_err(|e| {
        format!(
            "remote source: cannot create work folder {}: {e}",
            work_dir.display()
        )
    })?;
    let (size, expected_sha256) = probe_tarball(&resolved.archive_url, opts)?;
    let archive_path = work_dir.join(format!("source-{}.tar.gz", resolved.commit_sha));
    download_to(
        &resolved.archive_url,
        &archive_path,
        size,
        &expected_sha256,
        opts,
        &mut |_, _| true,
    )
    .map_err(|e| format!("remote source: cannot download source tarball: {e}"))?;
    let bytes = fs::read(&archive_path).map_err(|e| {
        format!(
            "remote source: cannot read source tarball {}: {e}",
            archive_path.display()
        )
    })?;
    let extract_dir = loop {
        let candidate = work_dir.join(format!(
            "tree-{}-{}",
            std::process::id(),
            TEMP_COUNTER.fetch_add(1, Ordering::Relaxed)
        ));
        if !candidate.exists() {
            break candidate;
        }
    };
    extract_tar_gz(&bytes, &extract_dir, ArchiveLimits::default())
        .map_err(|e| format!("remote source: cannot extract source tarball: {e}"))?;
    let root = find_extracted_root(&extract_dir)?;
    let (script, fork) = validate_remote_source_paths(&root)?;
    Ok(BuildSource {
        root,
        build_script: script,
        fork_dir: fork,
        commit_sha: resolved.commit_sha,
        ref_name: resolved.ref_name,
        dirty: false,
        warnings: Vec::new(),
    })
}

pub fn fetch_remote_source(ref_name: &str, work_dir: &Path) -> Result<BuildSource, String> {
    fetch_remote_source_with(
        ref_name,
        work_dir,
        DEFAULT_API_BASE,
        DEFAULT_ARCHIVE_BASE,
        &DownloadOptions::default(),
    )
}

fn executable_file(path: &Path) -> bool {
    let Ok(metadata) = fs::metadata(path) else {
        return false;
    };
    if !metadata.is_file() {
        return false;
    }
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        metadata.permissions().mode() & 0o111 != 0
    }
    #[cfg(not(unix))]
    {
        true
    }
}

fn candidate_names(tool: &str) -> Vec<String> {
    #[cfg(windows)]
    {
        vec![
            format!("{tool}.exe"),
            format!("{tool}.cmd"),
            format!("{tool}.bat"),
            tool.to_owned(),
        ]
    }
    #[cfg(not(windows))]
    {
        vec![tool.to_owned()]
    }
}

fn find_tool(tool: &str, search_path: &OsStr) -> Option<PathBuf> {
    for dir in std::env::split_paths(search_path) {
        if dir.as_os_str().is_empty() {
            continue;
        }
        for name in candidate_names(tool) {
            let candidate = dir.join(&name);
            if executable_file(&candidate) {
                return Some(candidate);
            }
        }
    }
    None
}

pub fn check_toolchain_with_path(search_path: &OsStr) -> ToolchainReport {
    let mut report = ToolchainReport::default();
    if let Some(found) = find_tool("gcc", search_path) {
        report.available.push("gcc".to_owned());
        let _ = found;
    } else if let Some(found) = find_tool("clang", search_path) {
        report.available.push("clang".to_owned());
        let _ = found;
    } else {
        report.missing.push("gcc/clang".to_owned());
    }
    for tool in TOOL_NAMES {
        if find_tool(tool, search_path).is_some() {
            report.available.push(tool.to_owned());
        } else {
            report.missing.push(tool.to_owned());
        }
    }
    report
}

pub fn check_toolchain() -> ToolchainReport {
    let path = std::env::var_os("PATH").unwrap_or_default();
    check_toolchain_with_path(&path)
}

pub fn preflight_with_path(root: &Path, search_path: &OsStr) -> Result<Preflight, String> {
    let source = check_source(root)?;
    let toolchain = check_toolchain_with_path(search_path);
    Ok(Preflight { source, toolchain })
}

pub fn preflight(root: &Path) -> Result<Preflight, String> {
    let path = std::env::var_os("PATH").unwrap_or_default();
    preflight_with_path(root, &path)
}

pub fn preflight_source_with_path(source: BuildSource, search_path: &OsStr) -> Preflight {
    let toolchain = check_toolchain_with_path(search_path);
    Preflight { source, toolchain }
}

pub fn preflight_source(source: BuildSource) -> Preflight {
    let path = std::env::var_os("PATH").unwrap_or_default();
    preflight_source_with_path(source, &path)
}

pub fn detect_format(bytes: &[u8]) -> Option<BinaryFormat> {
    if bytes.starts_with(b"\x7fELF") {
        return Some(BinaryFormat::Elf);
    }
    if bytes.starts_with(b"MZ") {
        return Some(BinaryFormat::Pe);
    }
    if bytes.len() >= 4 {
        let magic = [bytes[0], bytes[1], bytes[2], bytes[3]];
        if matches!(
            magic,
            [0xfe, 0xed, 0xfa, 0xce]
                | [0xce, 0xfa, 0xed, 0xfe]
                | [0xfe, 0xed, 0xfa, 0xcf]
                | [0xcf, 0xfa, 0xed, 0xfe]
                | [0xca, 0xfe, 0xba, 0xbe]
                | [0xbe, 0xba, 0xfe, 0xca]
                | [0xca, 0xfe, 0xba, 0xbf]
                | [0xbf, 0xba, 0xfe, 0xca]
        ) {
            return Some(BinaryFormat::MachO);
        }
    }
    None
}

pub fn parse_version(output: &str) -> Option<String> {
    for raw in output.split_whitespace() {
        let token = raw.trim_matches(|c: char| {
            !c.is_ascii_alphanumeric() && c != '.' && c != '-' && c != '+'
        });
        let token = token
            .strip_prefix('v')
            .filter(|rest| rest.starts_with(|c: char| c.is_ascii_digit()))
            .unwrap_or(token);
        let core = token
            .split(|c: char| !(c.is_ascii_digit() || c == '.'))
            .next()
            .unwrap_or("");
        let version = core.trim_matches('.');
        let parts: Vec<&str> = version.split('.').collect();
        if parts.len() >= 2
            && parts
                .iter()
                .all(|part| !part.is_empty() && part.chars().all(|c| c.is_ascii_digit()))
        {
            return Some(version.to_owned());
        }
    }
    None
}

fn read_prefix(path: &Path, max: usize) -> Result<Vec<u8>, String> {
    let mut file =
        File::open(path).map_err(|e| format!("build artifact: cannot open {}: {e}", path.display()))?;
    let mut buf = vec![0u8; max];
    let mut filled = 0usize;
    while filled < buf.len() {
        let n = file
            .read(&mut buf[filled..])
            .map_err(|e| format!("build artifact: cannot read {}: {e}", path.display()))?;
        if n == 0 {
            break;
        }
        filled += n;
    }
    buf.truncate(filled);
    Ok(buf)
}

fn cleanup(paths: &[PathBuf]) {
    for path in paths {
        let _ = fs::remove_file(path);
    }
}

pub fn check_artifact(path: &Path, timeout: Duration) -> Result<ArtifactReport, String> {
    let metadata = match fs::metadata(path) {
        Ok(metadata) => metadata,
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
            return Err(format!(
                "build artifact: missing {}",
                path.display()
            ));
        }
        Err(err) => {
            return Err(format!(
                "build artifact: cannot inspect {}: {err}",
                path.display()
            ));
        }
    };
    if !metadata.is_file() {
        return Err(format!(
            "build artifact: {} is not a file",
            path.display()
        ));
    }
    let prefix = read_prefix(path, 16)?;
    let format = detect_format(&prefix).ok_or_else(|| {
        format!(
            "build artifact: {} is not ELF, PE or Mach-O",
            path.display()
        )
    })?;
    let sha256 = sha256_file(path).map_err(|e| format!("build artifact: {e}"))?;

    let key = format!(
        "comi-hd-build-version-{}-{}",
        std::process::id(),
        TEMP_COUNTER.fetch_add(1, Ordering::Relaxed)
    );
    let out_path = std::env::temp_dir().join(format!("{key}.out"));
    let err_path = std::env::temp_dir().join(format!("{key}.err"));
    let cleanup_paths = [out_path.clone(), err_path.clone()];

    let out_file = match File::create(&out_path) {
        Ok(file) => file,
        Err(err) => {
            cleanup(&cleanup_paths);
            return Err(format!(
                "build artifact: cannot create version output: {err}"
            ));
        }
    };
    let err_file = match File::create(&err_path) {
        Ok(file) => file,
        Err(err) => {
            cleanup(&cleanup_paths);
            return Err(format!(
                "build artifact: cannot create version output: {err}"
            ));
        }
    };
    let mut command = Command::new(path);
    command
        .arg("--version")
        .stdin(Stdio::null())
        .stdout(Stdio::from(out_file))
        .stderr(Stdio::from(err_file));
    platform::configure_process_group(&mut command);
    let mut child = match command.spawn() {
        Ok(child) => child,
        Err(err) => {
            cleanup(&cleanup_paths);
            return Err(format!(
                "build artifact: cannot run --version of {}: {err}",
                path.display()
            ));
        }
    };
    let deadline = Instant::now() + timeout;
    let status = loop {
        match child.try_wait() {
            Ok(Some(status)) => break status,
            Ok(None) => {
                if Instant::now() >= deadline {
                    let _ = platform::signal_tree(child.id(), true);
                    let _ = child.kill();
                    let _ = child.wait();
                    cleanup(&cleanup_paths);
                    return Err(format!(
                        "build artifact: --version of {} timed out after {}s",
                        path.display(),
                        timeout.as_secs()
                    ));
                }
                thread::sleep(STOP_POLL);
            }
            Err(err) => {
                let _ = platform::signal_tree(child.id(), true);
                let _ = child.kill();
                let _ = child.wait();
                cleanup(&cleanup_paths);
                return Err(format!(
                    "build artifact: cannot wait for --version of {}: {err}",
                    path.display()
                ));
            }
        }
    };
    let stdout = fs::read_to_string(&out_path).unwrap_or_default();
    let stderr = fs::read_to_string(&err_path).unwrap_or_default();
    cleanup(&cleanup_paths);
    let combined = if stderr.trim().is_empty() {
        stdout
    } else if stdout.trim().is_empty() {
        stderr
    } else {
        format!("{stdout}\n{stderr}")
    };
    if !status.success() {
        return Err(format!(
            "build artifact: --version of {} failed ({}): {}",
            path.display(),
            status
                .code()
                .map(|code| format!("exit {code}"))
                .unwrap_or_else(|| "terminated".to_owned()),
            combined.trim()
        ));
    }
    let version = parse_version(&combined).ok_or_else(|| {
        format!(
            "build artifact: --version of {} has no usable version string: {:?}",
            path.display(),
            combined.trim()
        )
    })?;
    Ok(ArtifactReport {
        path: path.to_path_buf(),
        size: metadata.len(),
        format,
        version,
        version_output: combined.trim().to_owned(),
        sha256,
    })
}

pub fn default_artifact_path(root: &Path) -> PathBuf {
    let name = if cfg!(windows) { "scummvm.exe" } else { "scummvm" };
    root.join("build").join("out").join(name)
}

pub fn check_build_artifact(source: &BuildSource) -> Result<ArtifactReport, String> {
    check_artifact(&default_artifact_path(&source.root), VERSION_TIMEOUT)
}

pub fn read_log(path: &Path) -> Result<String, String> {
    match fs::read(path) {
        Ok(bytes) => Ok(String::from_utf8_lossy(&bytes).into_owned()),
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => Ok(String::new()),
        Err(err) => Err(format!("build: cannot read log {}: {err}", path.display())),
    }
}

pub fn read_log_tail(path: &Path, max_bytes: usize) -> Result<String, String> {
    match fs::read(path) {
        Ok(bytes) => {
            let start = bytes.len().saturating_sub(max_bytes);
            Ok(String::from_utf8_lossy(&bytes[start..]).into_owned())
        }
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => Ok(String::new()),
        Err(err) => Err(format!("build: cannot read log {}: {err}", path.display())),
    }
}

fn parse_progress_line(line: &str) -> Option<u8> {
    if let Some(index) = line.find("Step ") {
        let rest = &line[index + 5..];
        let mut parts = rest.split(|c: char| !c.is_ascii_digit());
        let done: u32 = parts.next()?.parse().ok()?;
        let total: u32 = parts.find(|part| !part.is_empty())?.parse().ok()?;
        if total > 0 && done <= total {
            return Some(((done * 100) / total) as u8);
        }
    }
    if let Some(percent) = line.find('%') {
        let start = line[..percent]
            .rfind(|c: char| !c.is_ascii_digit())
            .map(|index| index + 1)
            .unwrap_or(0);
        if let Ok(value) = line[start..percent].parse::<u8>() {
            return Some(value.min(100));
        }
    }
    None
}

pub fn read_progress(path: &Path) -> Result<BuildProgress, String> {
    let log = read_log(path)?;
    let lines = log.lines().count();
    let last_line = log
        .lines()
        .rev()
        .find(|line| !line.trim().is_empty())
        .map(|line| line.trim().to_owned());
    let percent = log.lines().rev().find_map(parse_progress_line);
    Ok(BuildProgress {
        lines,
        percent,
        last_line,
    })
}

pub struct BuildSession {
    child: Child,
    pid: u32,
    log_path: PathBuf,
    lock: Option<Lock>,
    exit: Option<BuildExit>,
}

pub fn start_build(req: &BuildRequest) -> Result<BuildSession, String> {
    validate_source_paths(&req.source.root)?;
    let lock = Lock::acquire(&req.lock_path).map_err(|err| {
        format!("build: cannot start while another build or update is running: {err}")
    })?;
    if let Some(parent) = req.log_path.parent().filter(|p| !p.as_os_str().is_empty()) {
        fs::create_dir_all(parent)
            .map_err(|e| format!("build: cannot create {}: {e}", parent.display()))?;
    }
    let log = File::create(&req.log_path).map_err(|e| {
        format!(
            "build: cannot create log {}: {e}",
            req.log_path.display()
        )
    })?;
    let stderr = log.try_clone().map_err(|e| {
        format!(
            "build: cannot open log {}: {e}",
            req.log_path.display()
        )
    })?;
    let mut command = Command::new("bash");
    command
        .arg("build/build-all.sh")
        .arg("native")
        .current_dir(&req.source.root)
        .stdin(Stdio::null())
        .stdout(Stdio::from(log))
        .stderr(Stdio::from(stderr));
    platform::configure_process_group(&mut command);
    let child = command.spawn().map_err(|e| {
        format!(
            "build: cannot start bash build/build-all.sh native in {}: {e}",
            req.source.root.display()
        )
    })?;
    let pid = child.id();
    Ok(BuildSession {
        child,
        pid,
        log_path: req.log_path.clone(),
        lock: Some(lock),
        exit: None,
    })
}

impl BuildSession {
    pub fn pid(&self) -> u32 {
        self.pid
    }

    pub fn log_path(&self) -> &Path {
        &self.log_path
    }

    fn finalize(&mut self, status: ExitStatus, cancelled: bool) -> Result<BuildExit, String> {
        self.lock.take();
        let log = read_log(&self.log_path)?;
        Ok(BuildExit {
            code: status.code(),
            success: status.success() && !cancelled,
            cancelled,
            log_path: self.log_path.clone(),
            log,
        })
    }

    pub fn poll(&mut self) -> Result<Option<BuildExit>, String> {
        if let Some(exit) = &self.exit {
            return Ok(Some(exit.clone()));
        }
        match self
            .child
            .try_wait()
            .map_err(|e| format!("build: cannot poll process {}: {e}", self.pid))?
        {
            Some(status) => {
                let exit = self.finalize(status, false)?;
                self.exit = Some(exit.clone());
                Ok(Some(exit))
            }
            None => Ok(None),
        }
    }

    pub fn wait(&mut self) -> Result<BuildExit, String> {
        if let Some(exit) = &self.exit {
            return Ok(exit.clone());
        }
        let status = self
            .child
            .wait()
            .map_err(|e| format!("build: cannot wait for process {}: {e}", self.pid))?;
        let exit = self.finalize(status, false)?;
        self.exit = Some(exit.clone());
        Ok(exit)
    }

    pub fn cancel(&mut self) -> Result<BuildExit, String> {
        if let Some(exit) = &self.exit {
            return Ok(exit.clone());
        }
        if let Some(status) = self
            .child
            .try_wait()
            .map_err(|e| format!("build: cannot poll process {}: {e}", self.pid))?
        {
            let exit = self.finalize(status, false)?;
            self.exit = Some(exit.clone());
            return Ok(exit);
        }
        platform::signal_tree(self.pid, false)?;
        let deadline = Instant::now() + CANCEL_GRACE;
        loop {
            if let Some(status) = self
                .child
                .try_wait()
                .map_err(|e| format!("build: cannot poll process {}: {e}", self.pid))?
            {
                let _ = platform::signal_tree(self.pid, true);
                let exit = self.finalize(status, true)?;
                self.exit = Some(exit.clone());
                return Ok(exit);
            }
            if Instant::now() >= deadline {
                break;
            }
            thread::sleep(STOP_POLL);
        }
        let _ = platform::signal_tree(self.pid, true);
        let status = self
            .child
            .wait()
            .map_err(|e| format!("build: cannot wait for process {}: {e}", self.pid))?;
        let exit = self.finalize(status, true)?;
        self.exit = Some(exit.clone());
        Ok(exit)
    }
}

impl Drop for BuildSession {
    fn drop(&mut self) {
        if self.exit.is_none() {
            let _ = platform::signal_tree(self.pid, true);
            let _ = self.child.kill();
            let _ = self.child.wait();
        }
    }
}

fn now_secs(time: SystemTime) -> u64 {
    time.duration_since(UNIX_EPOCH)
        .map(|duration| duration.as_secs())
        .unwrap_or(0)
}

pub fn adopt_at(
    source: &BuildSource,
    artifact: &ArtifactReport,
    time: SystemTime,
) -> Result<BuildResult, String> {
    if source.commit_sha.trim().is_empty() {
        return Err(
            "build adopt: commit SHA is unavailable; the source folder is not a git checkout"
                .to_owned(),
        );
    }
    if artifact.version.trim().is_empty() {
        return Err("build adopt: artifact has no version".to_owned());
    }
    if !is_sha256(&artifact.sha256) {
        return Err(format!(
            "build adopt: artifact has invalid sha256 {:?}",
            artifact.sha256
        ));
    }
    Ok(BuildResult {
        official_build: false,
        engine_version: artifact.version.clone(),
        build_time: now_secs(time).to_string(),
        commit_sha: source.commit_sha.clone(),
        ref_name: source.ref_name.clone(),
        format: artifact.format,
        artifact_sha256: artifact.sha256.clone(),
        artifact_path: artifact.path.clone(),
    })
}

pub fn adopt(source: &BuildSource, artifact: &ArtifactReport) -> Result<BuildResult, String> {
    adopt_at(source, artifact, SystemTime::now())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn temp_dir(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!(
            "comi-hd-build-{tag}-{}",
            std::process::id()
        ));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).unwrap();
        dir
    }

    #[test]
    fn validate_ref_name_accepts_plain_and_slash_names() {
        assert_eq!(validate_ref_name("main"), Ok("main"));
        assert_eq!(validate_ref_name("release/1.2"), Ok("release/1.2"));
        assert_eq!(validate_ref_name("  v1.0  "), Ok("v1.0"));
    }

    #[test]
    fn validate_ref_name_rejects_empty_and_whitespace() {
        assert!(validate_ref_name("").is_err());
        assert!(validate_ref_name("   ").is_err());
        assert!(validate_ref_name("feature branch").is_err());
        assert!(validate_ref_name("main\nnext").is_err());
    }

    #[test]
    fn validate_ref_name_currently_accepts_dotdot_and_leading_dash() {
        assert_eq!(validate_ref_name(".."), Ok(".."));
        assert_eq!(validate_ref_name("-main"), Ok("-main"));
    }

    #[test]
    fn encode_path_segment_encodes_special_and_unicode_bytes() {
        assert_eq!(encode_path_segment("main"), "main");
        assert_eq!(encode_path_segment("a/b c"), "a%2Fb%20c");
        assert_eq!(encode_path_segment("v1.2_3-4~5"), "v1.2_3-4~5");
        assert_eq!(encode_path_segment("ä"), "%C3%A4");
    }

    #[test]
    fn encode_path_segment_empty_stays_empty() {
        assert_eq!(encode_path_segment(""), "");
    }

    #[test]
    fn normalize_commit_sha_accepts_forty_hex_and_lowercases() {
        let lower = "0123456789abcdef0123456789abcdef01234567";
        let upper = "0123456789ABCDEF0123456789ABCDEF01234567";
        assert_eq!(normalize_commit_sha(lower), Some(lower.to_owned()));
        assert_eq!(normalize_commit_sha(upper), Some(lower.to_owned()));
        assert_eq!(
            normalize_commit_sha(&format!("  {lower}\n")),
            Some(lower.to_owned())
        );
    }

    #[test]
    fn normalize_commit_sha_rejects_short_and_non_hex() {
        assert_eq!(normalize_commit_sha("919221d"), None);
        assert_eq!(normalize_commit_sha("0123456789abcdef0123456789abcdef0123456"), None);
        assert_eq!(
            normalize_commit_sha("0123456789abcdef0123456789abcdef0123456g"),
            None
        );
        assert_eq!(normalize_commit_sha(""), None);
    }

    #[test]
    fn candidate_names_has_direct_name_and_windows_extensions() {
        let names = candidate_names("gcc");
        assert!(names.contains(&"gcc".to_owned()));
        #[cfg(windows)]
        {
            for name in ["gcc.exe", "gcc.cmd", "gcc.bat"] {
                assert!(names.contains(&name.to_owned()), "{name}");
            }
        }
        #[cfg(not(windows))]
        {
            assert_eq!(names, vec!["gcc".to_owned()]);
        }
    }

    #[test]
    fn detect_format_recognizes_elf_pe_and_macho() {
        assert_eq!(detect_format(b"\x7fELFrest"), Some(BinaryFormat::Elf));
        assert_eq!(detect_format(b"MZrest"), Some(BinaryFormat::Pe));
        assert_eq!(
            detect_format(&[0xcf, 0xfa, 0xed, 0xfe, 0, 0]),
            Some(BinaryFormat::MachO)
        );
        assert_eq!(detect_format(&[0xca, 0xfe, 0xba, 0xbe]), Some(BinaryFormat::MachO));
    }

    #[test]
    fn detect_format_returns_none_for_unknown_or_short_input() {
        assert_eq!(detect_format(b""), None);
        assert_eq!(detect_format(b"hello world"), None);
        assert_eq!(detect_format(b"\xcf\xfa"), None);
    }

    #[test]
    fn parse_version_finds_version_tokens() {
        assert_eq!(
            parse_version("ScummVM 2.9.1 (2024-01-01)"),
            Some("2.9.1".to_owned())
        );
        assert_eq!(parse_version("v3.0.0"), Some("3.0.0".to_owned()));
        assert_eq!(parse_version("Release 2.7"), Some("2.7".to_owned()));
        assert_eq!(
            parse_version("ScummVM version 2.8.0git"),
            Some("2.8.0".to_owned())
        );
    }

    #[test]
    fn parse_version_returns_none_without_match() {
        assert_eq!(parse_version(""), None);
        assert_eq!(parse_version("no version here"), None);
        assert_eq!(parse_version("build 1"), None);
        assert_eq!(parse_version("v1"), None);
    }

    #[test]
    fn parse_progress_line_handles_step_and_percent() {
        assert_eq!(parse_progress_line("Step 0/5"), Some(0));
        assert_eq!(parse_progress_line("Step 1/2"), Some(50));
        assert_eq!(parse_progress_line("Step 5/5"), Some(100));
        assert_eq!(parse_progress_line("progress 50%"), Some(50));
        assert_eq!(parse_progress_line("progress 100%"), Some(100));
        assert_eq!(parse_progress_line("progress 150%"), Some(100));
    }

    #[test]
    fn parse_progress_line_returns_none_for_garbage() {
        assert_eq!(parse_progress_line(""), None);
        assert_eq!(parse_progress_line("garbage"), None);
        assert_eq!(parse_progress_line("Step 3/2"), None);
        assert_eq!(parse_progress_line("Step x/y"), None);
    }

    #[test]
    fn find_extracted_root_returns_single_subdirectory() {
        let base = temp_dir("extract-single");
        let extract = base.join("tree");
        let sub = extract.join("comiupscale-abc123");
        fs::create_dir_all(sub.join("build")).unwrap();
        fs::write(sub.join("build").join("build-all.sh"), "#!/bin/sh\n").unwrap();
        let found = find_extracted_root(&extract).unwrap();
        assert_eq!(found, sub);
        let _ = fs::remove_dir_all(&base);
    }

    #[test]
    fn find_extracted_root_returns_extract_dir_when_script_is_direct() {
        let base = temp_dir("extract-direct");
        let extract = base.join("tree");
        fs::create_dir_all(extract.join("build")).unwrap();
        fs::write(extract.join("build").join("build-all.sh"), "#!/bin/sh\n").unwrap();
        let found = find_extracted_root(&extract).unwrap();
        assert_eq!(found, extract);
        let _ = fs::remove_dir_all(&base);
    }

    #[test]
    fn validate_source_paths_rejects_missing_folder() {
        let base = temp_dir("source-missing");
        let missing = base.join("does-not-exist");
        let err = validate_source_paths(&missing).unwrap_err();
        assert!(err.contains("does not exist"), "{err}");
        let _ = fs::remove_dir_all(&base);
    }

    #[test]
    fn validate_source_paths_accepts_complete_fixture() {
        let base = temp_dir("source-valid");
        let root = base.join("repo");
        fs::create_dir_all(root.join("build")).unwrap();
        fs::create_dir_all(root.join("scummvm").join("fork")).unwrap();
        fs::write(root.join("build").join("build-all.sh"), "#!/bin/sh\n").unwrap();
        let (script, fork) = validate_source_paths(&root).unwrap();
        assert_eq!(script, root.join("build").join("build-all.sh"));
        assert_eq!(fork, root.join("scummvm").join("fork"));
        let _ = fs::remove_dir_all(&base);
    }

    #[test]
    fn validate_source_paths_rejects_missing_script_and_fork() {
        let base = temp_dir("source-partial");
        let root = base.join("repo");
        fs::create_dir_all(root.join("build")).unwrap();
        let err = validate_source_paths(&root).unwrap_err();
        assert!(err.contains("missing build/build-all.sh"), "{err}");
        fs::write(root.join("build").join("build-all.sh"), "#!/bin/sh\n").unwrap();
        let err = validate_source_paths(&root).unwrap_err();
        assert!(err.contains("missing scummvm/fork"), "{err}");
        let _ = fs::remove_dir_all(&base);
    }
}
