//! Kleine OS-spezifische Bausteine fuer Prozessstart und Prozessbaum-Ende.

use std::process::{Command, Stdio};

pub fn configure_process_group(command: &mut Command) {
    #[cfg(unix)]
    {
        use std::os::unix::process::CommandExt;
        command.process_group(0);
    }
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        const CREATE_NEW_PROCESS_GROUP: u32 = 0x0000_0200;
        command.creation_flags(CREATE_NEW_PROCESS_GROUP);
    }
}

#[cfg(unix)]
pub fn signal_tree(pid: u32, force: bool) -> Result<(), String> {
    let signal = if force { "-KILL" } else { "-TERM" };
    let group = format!("-{pid}");
    Command::new("kill")
        .args([signal, "--", &group])
        .stderr(Stdio::null())
        .status()
        .map_err(|e| format!("platform: cannot signal process group {pid}: {e}"))?;
    Ok(())
}

#[cfg(windows)]
pub fn signal_tree(pid: u32, force: bool) -> Result<(), String> {
    let mut args = vec!["/PID".to_owned(), pid.to_string(), "/T".to_owned()];
    if force {
        args.push("/F".to_owned());
    }
    Command::new("taskkill")
        .args(args)
        .stderr(Stdio::null())
        .status()
        .map_err(|e| format!("platform: cannot stop process tree {pid}: {e}"))?;
    Ok(())
}

#[cfg(not(any(unix, windows)))]
pub fn signal_tree(pid: u32, _force: bool) -> Result<(), String> {
    Err(format!("platform: cannot stop process tree {pid} on this OS"))
}

pub fn process_alive(pid: u32) -> bool {
    if pid == 0 {
        return false;
    }
    let proc_dir = std::path::Path::new("/proc");
    if !proc_dir.is_dir() {
        return true;
    }
    let Ok(stat) = std::fs::read_to_string(proc_dir.join(pid.to_string()).join("stat")) else {
        return false;
    };
    let Some(close) = stat.rfind(')') else {
        return true;
    };
    let state = stat[close + 1..].trim_start().chars().next();
    !matches!(state, Some('Z') | Some('X'))
}

/// Allows only `http://` and `https://` URLs; used before any browser is started.
pub fn check_url_scheme(url: &str) -> Result<(), String> {
    let trimmed = url.trim();
    let allowed = trimmed.starts_with("https://") || trimmed.starts_with("http://");
    if !allowed || trimmed.chars().any(|c| c.is_control()) {
        return Err(format!(
            "platform: URL scheme not allowed (only http/https): {url}"
        ));
    }
    Ok(())
}

/// Opens a shop URL in the system browser after checking the scheme.
pub fn open_url(url: &str) -> Result<(), String> {
    open_url_with(url, spawn_url)
}

/// Runs the URL scheme check first and only invokes `spawn` for allowed URLs.
pub fn open_url_with(
    url: &str,
    spawn: impl FnOnce(&str) -> Result<(), String>,
) -> Result<(), String> {
    check_url_scheme(url)?;
    spawn(url.trim())
}

#[cfg(target_os = "linux")]
fn spawn_url(url: &str) -> Result<(), String> {
    let mut command = Command::new("xdg-open");
    command.arg(url);
    run_opener(command, url)
}

#[cfg(target_os = "macos")]
fn spawn_url(url: &str) -> Result<(), String> {
    let mut command = Command::new("open");
    command.arg(url);
    run_opener(command, url)
}

#[cfg(windows)]
fn spawn_url(url: &str) -> Result<(), String> {
    let mut command = Command::new("cmd");
    command.args(["/C", "start", "", url]);
    run_opener(command, url)
}

#[cfg(not(any(target_os = "linux", target_os = "macos", windows)))]
fn spawn_url(url: &str) -> Result<(), String> {
    Err(format!("platform: cannot open URL on this OS: {url}"))
}

fn run_opener(mut command: Command, url: &str) -> Result<(), String> {
    command
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()
        .map(|_| ())
        .map_err(|e| format!("platform: cannot open URL {url}: {e}"))
}
