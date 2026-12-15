//! Engine-Dienstschicht: scummvm.ini `[comi]`, Engine-Start, Status, Exit/Log
//! und sauberes Beenden des eigenen Prozessbaums.

use std::fmt::Write as _;
use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::process::{Child, Command, ExitStatus, Stdio};
use std::thread;
use std::time::{Duration, Instant};

use crate::platform;

use super::lock::Lock;

const MANAGED_KEYS: [&str; 3] = ["hd_enabled", "hd_path", "hq_music"];
const STOP_GRACE: Duration = Duration::from_secs(2);

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct ComiIni {
    pub hd_enabled: Option<bool>,
    pub hd_path: Option<String>,
    pub hq_music: Option<bool>,
    pub other: Vec<(String, String)>,
}

fn parse_bool(value: &str) -> Option<bool> {
    match value.trim().to_ascii_lowercase().as_str() {
        "true" | "1" | "yes" | "on" => Some(true),
        "false" | "0" | "no" | "off" => Some(false),
        _ => None,
    }
}

pub fn parse_comi_ini(text: &str) -> Result<Option<ComiIni>, String> {
    let mut current_section: Option<String> = None;
    let mut found_comi = false;
    let mut config = ComiIni::default();
    for (index, raw) in text.lines().enumerate() {
        let line_no = index + 1;
        let trimmed = raw.trim();
        if trimmed.is_empty() || trimmed.starts_with('#') || trimmed.starts_with(';') {
            continue;
        }
        if trimmed.starts_with('[') {
            if !trimmed.ends_with(']') || trimmed.len() < 2 {
                return Err(format!(
                    "scummvm.ini line {line_no}: unterminated section header"
                ));
            }
            let section = trimmed[1..trimmed.len() - 1].trim();
            if section.is_empty() {
                return Err(format!("scummvm.ini line {line_no}: empty section name"));
            }
            if section.eq_ignore_ascii_case("comi") {
                if found_comi {
                    return Err(format!(
                        "scummvm.ini line {line_no}: duplicate [comi] section"
                    ));
                }
                found_comi = true;
            }
            current_section = Some(section.to_owned());
            continue;
        }
        let Some(section) = current_section.as_deref() else {
            return Err(format!(
                "scummvm.ini line {line_no}: entry outside section"
            ));
        };
        let Some((key, value)) = raw.split_once('=') else {
            return Err(format!("scummvm.ini line {line_no}: malformed entry"));
        };
        let key = key.trim();
        if key.is_empty() {
            return Err(format!("scummvm.ini line {line_no}: empty key"));
        }
        let value = value.trim();
        if section.eq_ignore_ascii_case("comi") {
            if key.eq_ignore_ascii_case("hd_enabled") || key.eq_ignore_ascii_case("hq_music") {
                let parsed = parse_bool(value).ok_or_else(|| {
                    format!("scummvm.ini line {line_no}: invalid boolean {value:?} for {key}")
                })?;
                if key.eq_ignore_ascii_case("hd_enabled") {
                    config.hd_enabled = Some(parsed);
                } else {
                    config.hq_music = Some(parsed);
                }
            } else if key.eq_ignore_ascii_case("hd_path") {
                config.hd_path = Some(value.to_owned());
            } else {
                config.other.push((key.to_owned(), value.to_owned()));
            }
        }
    }
    Ok(if found_comi { Some(config) } else { None })
}

pub fn read_scummvm_ini(path: &Path) -> Result<Option<ComiIni>, String> {
    match fs::read_to_string(path) {
        Ok(text) => parse_comi_ini(&text),
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => Ok(None),
        Err(err) => Err(format!("cannot read {}: {err}", path.display())),
    }
}

pub fn render_scummvm_ini_with(
    existing: &str,
    hd_path: &str,
    hd_enabled: bool,
    hq_music: bool,
) -> String {
    let enabled = if hd_enabled { "true" } else { "false" };
    let music = if hq_music { "true" } else { "false" };
    let managed = [
        ("hd_enabled", enabled),
        ("hd_path", hd_path),
        ("hq_music", music),
    ];
    let mut out = String::new();
    let mut in_comi = false;
    let mut seen_comi = false;
    for line in existing.lines() {
        let trimmed = line.trim();
        if trimmed.starts_with('[') && trimmed.ends_with(']') && trimmed.len() >= 2 {
            let section = trimmed[1..trimmed.len() - 1].trim();
            if in_comi {
                for (key, value) in managed {
                    let _ = writeln!(out, "{key}={value}");
                }
            }
            in_comi = section.eq_ignore_ascii_case("comi");
            if in_comi {
                seen_comi = true;
            }
            out.push_str(line);
            out.push('\n');
            continue;
        }
        if in_comi {
            if let Some((key, _)) = line.split_once('=') {
                let key = key.trim();
                if MANAGED_KEYS
                    .iter()
                    .any(|managed_key| key.eq_ignore_ascii_case(managed_key))
                {
                    continue;
                }
            }
        }
        out.push_str(line);
        out.push('\n');
    }
    if in_comi {
        for (key, value) in managed {
            let _ = writeln!(out, "{key}={value}");
        }
    }
    if !seen_comi {
        if !out.is_empty() && !out.ends_with("\n\n") {
            out.push('\n');
        }
        out.push_str("[comi]\n");
        for (key, value) in managed {
            let _ = writeln!(out, "{key}={value}");
        }
    }
    out
}

pub fn render_scummvm_ini(existing: &str, hd_path: &str) -> String {
    render_scummvm_ini_with(existing, hd_path, true, true)
}

pub fn write_scummvm_ini_atomic(path: &Path, text: &str) -> Result<(), String> {
    if let Some(parent) = path.parent().filter(|p| !p.as_os_str().is_empty()) {
        fs::create_dir_all(parent)
            .map_err(|e| format!("cannot create {}: {e}", parent.display()))?;
    }
    let name = path
        .file_name()
        .and_then(|n| n.to_str())
        .ok_or_else(|| format!("bad path {}", path.display()))?;
    let tmp = path.with_file_name(format!("{name}.tmp"));
    {
        let mut file = fs::File::create(&tmp)
            .map_err(|e| format!("cannot create {}: {e}", tmp.display()))?;
        file.write_all(text.as_bytes())
            .map_err(|e| format!("cannot write {}: {e}", tmp.display()))?;
        file.sync_all()
            .map_err(|e| format!("cannot sync {}: {e}", tmp.display()))?;
    }
    fs::rename(&tmp, path).map_err(|e| {
        let _ = fs::remove_file(&tmp);
        format!("cannot rename {} to {}: {e}", tmp.display(), path.display())
    })
}

pub fn write_scummvm_ini(path: &Path, hd_path: &str) -> Result<(), String> {
    let existing = match fs::read_to_string(path) {
        Ok(text) => text,
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => String::new(),
        Err(err) => return Err(format!("cannot read {}: {err}", path.display())),
    };
    let text = render_scummvm_ini(&existing, hd_path);
    write_scummvm_ini_atomic(path, &text)
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct EngineRequest {
    pub engine: PathBuf,
    pub game_dir: PathBuf,
    pub config_path: Option<PathBuf>,
    pub extra_args: Vec<String>,
    pub log_path: PathBuf,
    pub status_path: PathBuf,
    pub lock_path: PathBuf,
}

pub fn state_lock_path(state_path: &Path) -> PathBuf {
    state_path.with_extension("lock")
}

pub fn engine_args(req: &EngineRequest) -> Vec<String> {
    let mut args = Vec::new();
    if let Some(config) = &req.config_path {
        args.push(format!("--config={}", config.display()));
    }
    args.push(format!("--path={}", req.game_dir.display()));
    args.extend(req.extra_args.iter().cloned());
    args.push("comi".to_owned());
    args
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum EngineStatus {
    Stopped,
    Running { pid: u32 },
}

impl EngineStatus {
    pub fn label(&self) -> &'static str {
        match self {
            EngineStatus::Stopped => "stopped",
            EngineStatus::Running { .. } => "running",
        }
    }

    pub fn is_running(&self) -> bool {
        matches!(self, EngineStatus::Running { .. })
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct EngineExit {
    pub code: Option<i32>,
    pub success: bool,
    pub log_path: PathBuf,
    pub log: String,
}

fn write_status_file(path: &Path, pid: u32) -> Result<(), String> {
    if let Some(parent) = path.parent().filter(|p| !p.as_os_str().is_empty()) {
        fs::create_dir_all(parent)
            .map_err(|e| format!("engine: cannot create {}: {e}", parent.display()))?;
    }
    let tmp = path.with_file_name(format!(
        "{}.tmp",
        path.file_name()
            .and_then(|n| n.to_str())
            .ok_or_else(|| format!("engine: bad status path {}", path.display()))?
    ));
    fs::write(&tmp, format!("{pid}\n"))
        .map_err(|e| format!("engine: cannot write {}: {e}", tmp.display()))?;
    fs::rename(&tmp, path)
        .map_err(|e| format!("engine: cannot rename {}: {e}", tmp.display()))
}

pub fn read_engine_status(path: &Path) -> Result<EngineStatus, String> {
    let text = match fs::read_to_string(path) {
        Ok(text) => text,
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
            return Ok(EngineStatus::Stopped);
        }
        Err(err) => return Err(format!("engine: cannot read {}: {err}", path.display())),
    };
    let pid: u32 = text
        .trim()
        .parse()
        .map_err(|_| format!("engine: invalid status file {}", path.display()))?;
    if platform::process_alive(pid) {
        Ok(EngineStatus::Running { pid })
    } else {
        Ok(EngineStatus::Stopped)
    }
}

pub struct EngineSession {
    child: Child,
    pid: u32,
    log_path: PathBuf,
    status_path: PathBuf,
    lock: Option<Lock>,
    exit: Option<EngineExit>,
}

pub fn start_engine(req: &EngineRequest) -> Result<EngineSession, String> {
    let lock = Lock::acquire(&req.lock_path).map_err(|err| {
        format!("engine: cannot start while update or another launch is running: {err}")
    })?;
    if let Some(parent) = req.log_path.parent().filter(|p| !p.as_os_str().is_empty()) {
        fs::create_dir_all(parent)
            .map_err(|e| format!("engine: cannot create {}: {e}", parent.display()))?;
    }
    let log = fs::File::create(&req.log_path)
        .map_err(|e| format!("engine: cannot create log {}: {e}", req.log_path.display()))?;
    let stderr = log
        .try_clone()
        .map_err(|e| format!("engine: cannot open log {}: {e}", req.log_path.display()))?;
    let mut command = Command::new(&req.engine);
    command
        .args(engine_args(req))
        .stdin(Stdio::null())
        .stdout(Stdio::from(log))
        .stderr(Stdio::from(stderr));
    platform::configure_process_group(&mut command);
    let child = command
        .spawn()
        .map_err(|e| format!("engine: cannot start {}: {e}", req.engine.display()))?;
    let pid = child.id();
    if let Err(err) = write_status_file(&req.status_path, pid) {
        let _ = platform::signal_tree(pid, true);
        let mut child = child;
        let _ = child.kill();
        let _ = child.wait();
        return Err(err);
    }
    Ok(EngineSession {
        child,
        pid,
        log_path: req.log_path.clone(),
        status_path: req.status_path.clone(),
        lock: Some(lock),
        exit: None,
    })
}

impl EngineSession {
    pub fn pid(&self) -> u32 {
        self.pid
    }

    fn finalize(&mut self, status: ExitStatus) -> Result<EngineExit, String> {
        let _ = fs::remove_file(&self.status_path);
        self.lock.take();
        let log = fs::read_to_string(&self.log_path).map_err(|e| {
            format!("engine: cannot read log {}: {e}", self.log_path.display())
        })?;
        Ok(EngineExit {
            code: status.code(),
            success: status.success(),
            log_path: self.log_path.clone(),
            log,
        })
    }

    pub fn status(&mut self) -> Result<EngineStatus, String> {
        if self.exit.is_some() {
            return Ok(EngineStatus::Stopped);
        }
        match self
            .child
            .try_wait()
            .map_err(|e| format!("engine: cannot poll process {}: {e}", self.pid))?
        {
            Some(status) => {
                let exit = self.finalize(status)?;
                self.exit = Some(exit);
                Ok(EngineStatus::Stopped)
            }
            None => Ok(EngineStatus::Running { pid: self.pid }),
        }
    }

    pub fn wait(&mut self) -> Result<EngineExit, String> {
        if let Some(exit) = &self.exit {
            return Ok(exit.clone());
        }
        let status = self
            .child
            .wait()
            .map_err(|e| format!("engine: cannot wait for process {}: {e}", self.pid))?;
        let exit = self.finalize(status)?;
        self.exit = Some(exit.clone());
        Ok(exit)
    }

    pub fn stop(&mut self) -> Result<EngineExit, String> {
        if let Some(exit) = &self.exit {
            return Ok(exit.clone());
        }
        if let Some(status) = self
            .child
            .try_wait()
            .map_err(|e| format!("engine: cannot poll process {}: {e}", self.pid))?
        {
            platform::signal_tree(self.pid, true)?;
            let exit = self.finalize(status)?;
            self.exit = Some(exit.clone());
            return Ok(exit);
        }
        platform::signal_tree(self.pid, false)?;
        let deadline = Instant::now() + STOP_GRACE;
        loop {
            if let Some(status) = self
                .child
                .try_wait()
                .map_err(|e| format!("engine: cannot poll process {}: {e}", self.pid))?
            {
                platform::signal_tree(self.pid, true)?;
                let exit = self.finalize(status)?;
                self.exit = Some(exit.clone());
                return Ok(exit);
            }
            if Instant::now() >= deadline {
                break;
            }
            thread::sleep(Duration::from_millis(20));
        }
        platform::signal_tree(self.pid, true)?;
        let status = self
            .child
            .wait()
            .map_err(|e| format!("engine: cannot wait for process {}: {e}", self.pid))?;
        let exit = self.finalize(status)?;
        self.exit = Some(exit.clone());
        Ok(exit)
    }
}

impl Drop for EngineSession {
    fn drop(&mut self) {
        if self.exit.is_none() {
            let _ = platform::signal_tree(self.pid, true);
            let _ = self.child.kill();
            let _ = self.child.wait();
            let _ = fs::remove_file(&self.status_path);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::atomic::{AtomicU64, Ordering};

    static COUNTER: AtomicU64 = AtomicU64::new(0);

    fn temp_dir(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!(
            "comi-hd-engine-{tag}-{}-{}",
            std::process::id(),
            COUNTER.fetch_add(1, Ordering::Relaxed)
        ));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).unwrap();
        dir
    }

    fn script(dir: &Path, name: &str, body: &str) -> PathBuf {
        let path = dir.join(name);
        fs::write(&path, body).unwrap();
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            let mut perms = fs::metadata(&path).unwrap().permissions();
            perms.set_mode(0o755);
            fs::set_permissions(&path, perms).unwrap();
        }
        path
    }

    fn request(dir: &Path, engine: PathBuf) -> EngineRequest {
        let state_path = dir.join("state").join("comi-hd-state.json");
        EngineRequest {
            engine,
            game_dir: dir.join("game"),
            config_path: Some(dir.join("scummvm.ini")),
            extra_args: Vec::new(),
            log_path: dir.join("logs").join("engine.log"),
            status_path: dir.join("state").join("engine.pid"),
            lock_path: state_lock_path(&state_path),
        }
    }

    #[test]
    fn parse_comi_ini_reads_managed_keys_and_preserves_other_order() {
        let text = "[scummvm]\nlastused=comi\n\n[comi]\npath=/games/COMI\nhd_enabled=false\nhd_path=/games/COMI/hd\nhq_music=yes\ncustom=1\n\n[other]\nkey=value\n";
        let parsed = parse_comi_ini(text).unwrap().expect("comi present");
        assert_eq!(parsed.hd_enabled, Some(false));
        assert_eq!(parsed.hd_path.as_deref(), Some("/games/COMI/hd"));
        assert_eq!(parsed.hq_music, Some(true));
        assert_eq!(
            parsed.other,
            vec![
                ("path".to_owned(), "/games/COMI".to_owned()),
                ("custom".to_owned(), "1".to_owned())
            ]
        );
        assert_eq!(
            parse_comi_ini("[scummvm]\nlastused=comi\n").unwrap(),
            None
        );
    }

    #[test]
    fn parse_comi_ini_reports_malformed_input() {
        let err = parse_comi_ini("[comi\nkey=value\n").unwrap_err();
        assert!(err.contains("line 1") && err.contains("unterminated"), "{err}");
        let err = parse_comi_ini("[comi]\nbroken\n").unwrap_err();
        assert!(err.contains("line 2") && err.contains("malformed"), "{err}");
        let err = parse_comi_ini("key=value\n").unwrap_err();
        assert!(err.contains("line 1") && err.contains("outside section"), "{err}");
        let err = parse_comi_ini("[comi]\nhd_enabled=maybe\n").unwrap_err();
        assert!(err.contains("line 2") && err.contains("invalid boolean"), "{err}");
        let err = parse_comi_ini("[comi]\n=value\n").unwrap_err();
        assert!(err.contains("line 2") && err.contains("empty key"), "{err}");
        let err = parse_comi_ini("[comi]\na=1\n[COMI]\nb=2\n").unwrap_err();
        assert!(err.contains("line 3") && err.contains("duplicate"), "{err}");
        let err = parse_comi_ini("[]\n").unwrap_err();
        assert!(err.contains("empty section"), "{err}");
    }

    #[test]
    fn render_and_write_scummvm_ini_keep_sections_bytewise() {
        let dir = temp_dir("ini");
        let path = dir.join("scummvm.ini");
        let existing = "[scummvm]\nlastused=comi\n# keep comment\n\n[comi]\npath=/games/COMI\nhd_enabled=false\ngameid=comi\nhq_music=false\n\n[other]\nkey=value\nweird = spaced \n";
        fs::write(&path, existing).unwrap();
        write_scummvm_ini(&path, "/games/COMI/hd").unwrap();
        let written = fs::read_to_string(&path).unwrap();
        assert!(written.starts_with("[scummvm]\nlastused=comi\n# keep comment\n\n"));
        assert!(written.contains(
            "[comi]\npath=/games/COMI\ngameid=comi\n\nhd_enabled=true\nhd_path=/games/COMI/hd\nhq_music=true\n[other]\n"
        ));
        assert!(written.ends_with("key=value\nweird = spaced \n"));
        assert_eq!(written.matches("hd_enabled=").count(), 1);
        assert_eq!(written.matches("hq_music=").count(), 1);

        let parsed = read_scummvm_ini(&path).unwrap().expect("comi");
        assert_eq!(parsed.hd_enabled, Some(true));
        assert_eq!(parsed.hd_path.as_deref(), Some("/games/COMI/hd"));
        assert_eq!(parsed.hq_music, Some(true));
        assert_eq!(
            parsed.other,
            vec![
                ("path".to_owned(), "/games/COMI".to_owned()),
                ("gameid".to_owned(), "comi".to_owned())
            ]
        );
        assert_eq!(read_scummvm_ini(&dir.join("missing.ini")).unwrap(), None);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn engine_args_put_config_path_and_game_id_in_order() {
        let req = EngineRequest {
            engine: PathBuf::from("/bin/true"),
            game_dir: PathBuf::from("/games/COMI"),
            config_path: Some(PathBuf::from("/cfg/scummvm.ini")),
            extra_args: vec!["--fullscreen".to_owned(), "--nosound".to_owned()],
            log_path: PathBuf::from("/tmp/e.log"),
            status_path: PathBuf::from("/tmp/e.pid"),
            lock_path: PathBuf::from("/tmp/e.lock"),
        };
        assert_eq!(
            engine_args(&req),
            vec![
                "--config=/cfg/scummvm.ini",
                "--path=/games/COMI",
                "--fullscreen",
                "--nosound",
                "comi",
            ]
        );
    }

    #[cfg(unix)]
    #[test]
    fn fake_engine_returns_args_log_and_exit_code() {
        let dir = temp_dir("exit");
        let engine = script(
            &dir,
            "fake-engine",
            "#!/bin/sh\nprintf 'arg:%s\\n' \"$@\"\necho 'stderr line' >&2\nexit 7\n",
        );
        let mut req = request(&dir, engine);
        req.extra_args = vec!["--extra".to_owned()];
        let mut session = start_engine(&req).expect("start");
        let exit = session.wait().unwrap();
        assert_eq!(session.status().unwrap(), EngineStatus::Stopped);
        assert_eq!(exit.code, Some(7));
        assert!(!exit.success);
        assert_eq!(exit.log_path, req.log_path);
        assert!(exit.log.contains("arg:--config="), "{}", exit.log);
        assert!(exit.log.contains(&format!("arg:--path={}", req.game_dir.display())));
        assert!(exit.log.contains("arg:--extra"));
        assert!(exit.log.contains("arg:comi"));
        assert!(exit.log.contains("stderr line"));
        assert!(!req.status_path.exists());
        assert!(!req.lock_path.exists());
        let _ = fs::remove_dir_all(&dir);
    }

    #[cfg(unix)]
    #[test]
    fn running_engine_reports_running_and_blocks_update_lock() {
        let dir = temp_dir("running");
        let engine = script(&dir, "sleep-engine", "#!/bin/sh\necho started\nsleep 30\n");
        let req = request(&dir, engine);
        let mut session = start_engine(&req).expect("start");
        let status = session.status().unwrap();
        assert_eq!(status, EngineStatus::Running { pid: session.pid() });
        assert_eq!(status.label(), "running");
        assert!(status.is_running());
        assert_eq!(read_engine_status(&req.status_path).unwrap(), status);

        let update_lock = state_lock_path(&dir.join("state").join("comi-hd-state.json"));
        assert_eq!(update_lock, req.lock_path);
        let lock_err = Lock::acquire(&update_lock).unwrap_err();
        assert!(lock_err.contains("held by another instance"), "{lock_err}");
        let second_err = start_engine(&req).err().expect("second start rejected");
        assert!(second_err.contains("cannot start"), "{second_err}");

        let exit = session.stop().unwrap();
        assert_eq!(exit.log_path, req.log_path);
        assert!(!req.lock_path.exists());
        assert!(!req.status_path.exists());
        assert_eq!(read_engine_status(&req.status_path).unwrap(), EngineStatus::Stopped);
        let lock_after = Lock::acquire(&update_lock).expect("update possible after stop");
        drop(lock_after);
        let _ = fs::remove_dir_all(&dir);
    }

    #[cfg(unix)]
    #[test]
    fn stop_ends_own_process_tree_and_leaves_foreign_process_alive() {
        let dir = temp_dir("tree");
        let child_pid_file = dir.join("child.pid");
        let engine = script(
            &dir,
            "tree-engine",
            "#!/bin/sh\nchild_file=''\nfor a in \"$@\"; do\n  case \"$a\" in --child-pid=*) child_file=\"${a#--child-pid=}\" ;; esac\ndone\nsleep 60 &\necho $! > \"$child_file\"\nwait\n",
        );
        let mut req = request(&dir, engine);
        req.extra_args = vec![format!("--child-pid={}", child_pid_file.display())];
        let mut session = start_engine(&req).expect("start");
        let deadline = Instant::now() + Duration::from_secs(5);
        let child_pid = loop {
            if let Ok(text) = fs::read_to_string(&child_pid_file) {
                if let Ok(pid) = text.trim().parse::<u32>() {
                    break pid;
                }
            }
            assert!(Instant::now() < deadline, "child pid was not written");
            thread::sleep(Duration::from_millis(20));
        };
        let shell_pid = session.pid();
        assert!(platform::process_alive(shell_pid));
        assert!(platform::process_alive(child_pid));

        let mut foreign = Command::new("sleep").arg("60").spawn().expect("foreign sleep");
        let foreign_pid = foreign.id();
        assert!(platform::process_alive(foreign_pid));

        session.stop().expect("stop tree");
        let wait_until = Instant::now() + Duration::from_secs(3);
        while (platform::process_alive(shell_pid) || platform::process_alive(child_pid))
            && Instant::now() < wait_until
        {
            thread::sleep(Duration::from_millis(20));
        }
        assert!(!platform::process_alive(shell_pid), "shell still alive");
        assert!(!platform::process_alive(child_pid), "child still alive");
        assert!(platform::process_alive(foreign_pid), "foreign process was killed");
        let _ = foreign.kill();
        let _ = foreign.wait();
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn stale_or_malformed_status_file_is_handled() {
        let dir = temp_dir("status");
        let path = dir.join("engine.pid");
        assert_eq!(read_engine_status(&path).unwrap(), EngineStatus::Stopped);
        fs::write(&path, "999999999\n").unwrap();
        assert_eq!(read_engine_status(&path).unwrap(), EngineStatus::Stopped);
        fs::write(&path, format!("{}\n", std::process::id())).unwrap();
        assert_eq!(
            read_engine_status(&path).unwrap(),
            EngineStatus::Running {
                pid: std::process::id()
            }
        );
        fs::write(&path, "not-a-pid\n").unwrap();
        let err = read_engine_status(&path).unwrap_err();
        assert!(err.contains("invalid status file"), "{err}");
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn spawn_failure_releases_lock_without_status_file() {
        let dir = temp_dir("spawn-fail");
        let req = request(&dir, dir.join("does-not-exist"));
        let err = start_engine(&req).err().expect("spawn must fail");
        assert!(err.contains("cannot start"), "{err}");
        assert!(!req.lock_path.exists());
        assert!(!req.status_path.exists());
        Lock::acquire(&req.lock_path).expect("lock is free after failed start");
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn write_flag_false_writes_managed_values_without_touching_others() {
        let out = render_scummvm_ini_with("[comi]\npath=/g\nhd_enabled=true\n", "/g/hd", false, false);
        assert_eq!(
            out,
            "[comi]\npath=/g\nhd_enabled=false\nhd_path=/g/hd\nhq_music=false\n"
        );
    }
}
