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
