//! Lock-Datei: eine Instanz pro Arbeitsordner, mit Stale-Erkennung.

use std::fs::OpenOptions;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

#[derive(Debug)]
pub struct Lock {
    path: PathBuf,
    held: bool,
}

fn now_secs() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
}

fn read_owner(path: &Path) -> Option<(u32, u64)> {
    let text = std::fs::read_to_string(path).ok()?;
    let mut parts = text.split_whitespace();
    let pid: u32 = parts.next()?.parse().ok()?;
    let ts: u64 = parts.next()?.parse().ok()?;
    Some((pid, ts))
}

fn process_alive(pid: u32) -> bool {
    if pid == 0 {
        return false;
    }
    // /proc is available on Linux; elsewhere treat unknown pids as alive.
    let proc_dir = PathBuf::from("/proc");
    if !proc_dir.is_dir() {
        return true;
    }
    proc_dir.join(pid.to_string()).is_dir()
}

fn is_stale(path: &Path) -> bool {
    match read_owner(path) {
        None => true,
        Some((pid, ts)) => {
            if !process_alive(pid) {
                return true;
            }
            now_secs().saturating_sub(ts) > 3600
        }
    }
}

impl Lock {
    pub fn acquire(path: &Path) -> Result<Self, String> {
        if let Some(parent) = path.parent().filter(|p| !p.as_os_str().is_empty()) {
            std::fs::create_dir_all(parent)
                .map_err(|e| format!("lock: cannot create {}: {e}", parent.display()))?;
        }
        for attempt in 0..2 {
            match OpenOptions::new().write(true).create_new(true).open(path) {
                Ok(mut file) => {
                    let body = format!("{} {}\n", std::process::id(), now_secs());
                    file.write_all(body.as_bytes())
                        .map_err(|e| format!("lock: cannot write {}: {e}", path.display()))?;
                    return Ok(Lock {
                        path: path.to_path_buf(),
                        held: true,
                    });
                }
                Err(err) if err.kind() == std::io::ErrorKind::AlreadyExists => {
                    if attempt == 0 && is_stale(path) {
                        let _ = std::fs::remove_file(path);
                        continue;
                    }
                    return Err(format!(
                        "lock: {} is held by another instance",
                        path.display()
                    ));
                }
                Err(err) => return Err(format!("lock: cannot create {}: {err}", path.display())),
            }
        }
        Err(format!("lock: {} is held by another instance", path.display()))
    }

    pub fn path(&self) -> &Path {
        &self.path
    }
}

impl Drop for Lock {
    fn drop(&mut self) {
        if self.held {
            let _ = std::fs::remove_file(&self.path);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn temp_dir(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("comi-hd-lock-{tag}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        dir
    }

    #[test]
    fn second_acquire_fails_and_drop_releases() {
        let dir = temp_dir("basic");
        let path = dir.join("launcher.lock");
        let first = Lock::acquire(&path).expect("first lock");
        let err = Lock::acquire(&path).unwrap_err();
        assert!(err.contains("held by another instance"), "{err}");
        drop(first);
        assert!(!path.exists());
        let second = Lock::acquire(&path).expect("lock after release");
        drop(second);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn stale_locks_are_taken_over() {
        let dir = temp_dir("stale");
        let path = dir.join("launcher.lock");
        // dead pid (max pid is far below this on Linux) -> stale
        std::fs::write(&path, "999999999 1\n").unwrap();
        let lock = Lock::acquire(&path).expect("stale lock taken over");
        assert!(path.exists());
        drop(lock);

        // garbage content -> stale
        std::fs::write(&path, "not a lock").unwrap();
        let lock = Lock::acquire(&path).expect("garbage lock taken over");
        drop(lock);

        // old timestamp with live pid -> stale
        std::fs::write(&path, format!("{} 1\n", std::process::id())).unwrap();
        let lock = Lock::acquire(&path).expect("old lock taken over");
        drop(lock);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn empty_lock_file_is_taken_over_and_rewritten() {
        let dir = temp_dir("empty");
        let path = dir.join("launcher.lock");
        std::fs::write(&path, "").unwrap();
        let lock = Lock::acquire(&path).expect("empty lock taken over");
        let body = std::fs::read_to_string(&path).unwrap();
        let mut parts = body.split_whitespace();
        assert_eq!(parts.next().unwrap().parse::<u32>().unwrap(), std::process::id());
        assert!(parts.next().unwrap().parse::<u64>().is_ok());
        assert!(parts.next().is_none());
        drop(lock);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn missing_parent_directories_are_created() {
        let dir = temp_dir("missing-parent");
        let path = dir.join("nested").join("deeper").join("launcher.lock");
        let lock = Lock::acquire(&path).expect("lock with missing parents");
        assert!(path.parent().unwrap().is_dir());
        assert!(path.exists());
        drop(lock);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn fresh_lock_with_live_owner_is_rejected() {
        let dir = temp_dir("fresh-live");
        let path = dir.join("launcher.lock");
        std::fs::write(&path, format!("{} {}\n", std::process::id(), now_secs())).unwrap();
        let err = Lock::acquire(&path).unwrap_err();
        assert!(err.contains("held by another instance"), "{err}");
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn old_lock_with_live_owner_is_taken_over() {
        let dir = temp_dir("old-live");
        let path = dir.join("launcher.lock");
        let old_ts = now_secs().saturating_sub(7200);
        std::fs::write(&path, format!("{} {old_ts}\n", std::process::id())).unwrap();
        let lock = Lock::acquire(&path).expect("old lock with live owner taken over");
        assert!(path.exists());
        let body = std::fs::read_to_string(&path).unwrap();
        assert!(body.starts_with(&format!("{} ", std::process::id())), "{body}");
        drop(lock);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn path_returns_the_acquired_path() {
        let dir = temp_dir("path");
        let path = dir.join("launcher.lock");
        let lock = Lock::acquire(&path).expect("lock acquired");
        assert_eq!(lock.path(), path.as_path());
        drop(lock);
        let _ = std::fs::remove_dir_all(&dir);
    }
}
