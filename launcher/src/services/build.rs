//! Selbstbau der Engine aus einem lokalen Repo-Ordner (`build/build-all.sh` +
//! `scummvm/fork`): Vorflug, Start als eigener Prozessbaum mit Log und
//! Lock, Abbruch nur des eigenen Baums, Artefaktpruefung und Uebernahme als
//! lokale Engine-Version (`official_build=false`).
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

use crate::platform;

use super::download::sha256_file;
use super::lock::Lock;
use super::manifest::is_sha256;

const TOOL_NAMES: [&str; 5] = ["make", "cmake", "pkg-config", "git", "bash"];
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

pub fn detect_format(bytes: &[u8]) -> Option<BinaryFormat> {
    if bytes.len() >= 4 && &bytes[..4] == b"\x7fELF" {
        return Some(BinaryFormat::Elf);
    }
    if bytes.len() >= 2 && &bytes[..2] == b"MZ" {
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
        let mut parts = rest.split(|c: char| !c.is_ascii_digit() && c != '/');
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
