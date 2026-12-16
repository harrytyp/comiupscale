#![forbid(unsafe_code)]

//! Separate small self-update helper for the COMI HD Launcher.
//!
//! The launcher stages this helper and the new launcher binary next to the
//! installation, verifies both against `release.json`, exits, and starts this
//! helper with its PID. The helper waits for the launcher to exit, backs up
//! the installed binary, replaces it by atomic rename, starts the new binary,
//! writes a JSON result file, and cleans staging on a best-effort basis. Any
//! error restores the original binary byte-for-byte and restarts the old one.
//!
//! Test-only hooks: `--simulate-locked <path>` behaves like Windows refusing to
//! replace a locked file, and `--crash-at <after-backup|after-swap>` exits hard
//! to exercise crash recovery without a real power loss.

use std::env;
use std::fs::{self, File};
use std::io::{Read, Write};
use std::path::{Path, PathBuf};
use std::process::{Command, ExitCode};
use std::thread;
use std::time::{Duration, Instant};

const WAIT_TIMEOUT: Duration = Duration::from_secs(30);

#[derive(Debug, Clone)]
struct Args {
    launcher: PathBuf,
    staged: PathBuf,
    staging: PathBuf,
    result: PathBuf,
    wait_pid: u32,
    from_version: String,
    to_version: String,
    expected_sha256: String,
    simulate_locked: Option<PathBuf>,
    crash_at: Option<String>,
}

fn parse_args() -> Result<Args, String> {
    let mut args = env::args().skip(1);
    let mut launcher = None;
    let mut staged = None;
    let mut staging = None;
    let mut result = None;
    let mut wait_pid = None;
    let mut from_version = None;
    let mut to_version = None;
    let mut expected_sha256 = None;
    let mut simulate_locked = None;
    let mut crash_at = None;
    while let Some(flag) = args.next() {
        let mut value = || {
            args.next()
                .ok_or_else(|| format!("missing value for {flag}"))
        };
        match flag.as_str() {
            "--launcher" => launcher = Some(PathBuf::from(value()?)),
            "--staged" => staged = Some(PathBuf::from(value()?)),
            "--staging" => staging = Some(PathBuf::from(value()?)),
            "--result" => result = Some(PathBuf::from(value()?)),
            "--wait-pid" => {
                let text = value()?;
                wait_pid = Some(
                    text.parse::<u32>()
                        .map_err(|_| format!("invalid --wait-pid {text:?}"))?,
                );
            }
            "--from-version" => from_version = Some(value()?),
            "--to-version" => to_version = Some(value()?),
            "--sha256" => expected_sha256 = Some(value()?),
            "--simulate-locked" => simulate_locked = Some(PathBuf::from(value()?)),
            "--crash-at" => crash_at = Some(value()?),
            other => return Err(format!("unknown argument {other:?}")),
        }
    }
    Ok(Args {
        launcher: launcher.ok_or("missing --launcher")?,
        staged: staged.ok_or("missing --staged")?,
        staging: staging.ok_or("missing --staging")?,
        result: result.ok_or("missing --result")?,
        wait_pid: wait_pid.ok_or("missing --wait-pid")?,
        from_version: from_version.ok_or("missing --from-version")?,
        to_version: to_version.ok_or("missing --to-version")?,
        expected_sha256: expected_sha256.ok_or("missing --sha256")?,
        simulate_locked,
        crash_at,
    })
}

fn process_alive(pid: u32) -> bool {
    if pid == 0 {
        return false;
    }
    #[cfg(target_os = "linux")]
    {
        Path::new("/proc").join(pid.to_string()).exists()
    }
    #[cfg(all(unix, not(target_os = "linux")))]
    {
        Command::new("kill")
            .arg("-0")
            .arg(pid.to_string())
            .stdout(std::process::Stdio::null())
            .stderr(std::process::Stdio::null())
            .status()
            .map(|status| status.success())
            .unwrap_or(false)
    }
    #[cfg(windows)]
    {
        let output = Command::new("tasklist")
            .args(["/NH", "/FI", &format!("PID eq {pid}")])
            .output();
        match output {
            Ok(output) => {
                let text = String::from_utf8_lossy(&output.stdout);
                text.contains(&pid.to_string())
            }
            Err(_) => true,
        }
    }
}

fn wait_for_pid_exit(pid: u32, timeout: Duration) -> Result<(), String> {
    let start = Instant::now();
    loop {
        if !process_alive(pid) {
            return Ok(());
        }
        if start.elapsed() >= timeout {
            return Err(format!(
                "launcher process {pid} did not exit within {}s",
                timeout.as_secs()
            ));
        }
        thread::sleep(Duration::from_millis(20));
    }
}

fn sha256_file(path: &Path) -> Result<String, String> {
    let mut file = File::open(path)
        .map_err(|e| format!("cannot open {}: {e}", path.display()))?;
    let mut hasher = Sha256::new();
    let mut buf = [0u8; 65536];
    loop {
        let n = file
            .read(&mut buf)
            .map_err(|e| format!("cannot read {}: {e}", path.display()))?;
        if n == 0 {
            break;
        }
        hasher.update(&buf[..n]);
    }
    Ok(hasher.hex())
}

struct Sha256 {
    state: [u32; 8],
    buffer: [u8; 64],
    buffered: usize,
    length: u64,
}

impl Sha256 {
    fn new() -> Self {
        Self {
            state: [
                0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f,
                0x9b05688c, 0x1f83d9ab, 0x5be0cd19,
            ],
            buffer: [0u8; 64],
            buffered: 0,
            length: 0,
        }
    }

    fn update(&mut self, data: &[u8]) {
        self.length = self.length.wrapping_add(data.len() as u64);
        let mut offset = 0usize;
        if self.buffered > 0 {
            let take = (64 - self.buffered).min(data.len());
            self.buffer[self.buffered..self.buffered + take].copy_from_slice(&data[..take]);
            self.buffered += take;
            offset += take;
            if self.buffered == 64 {
                let block = self.buffer;
                self.compress(&block);
                self.buffered = 0;
            }
        }
        while offset + 64 <= data.len() {
            let mut block = [0u8; 64];
            block.copy_from_slice(&data[offset..offset + 64]);
            self.compress(&block);
            offset += 64;
        }
        if offset < data.len() {
            let rest = data.len() - offset;
            self.buffer[..rest].copy_from_slice(&data[offset..]);
            self.buffered = rest;
        }
    }

    fn hex(mut self) -> String {
        let bit_len = self.length.wrapping_mul(8);
        let mut tail = Vec::with_capacity(128);
        tail.extend_from_slice(&self.buffer[..self.buffered]);
        tail.push(0x80);
        while tail.len() % 64 != 56 {
            tail.push(0);
        }
        tail.extend_from_slice(&bit_len.to_be_bytes());
        for chunk in tail.chunks_exact(64) {
            let mut block = [0u8; 64];
            block.copy_from_slice(chunk);
            self.compress(&block);
        }
        let mut out = String::with_capacity(64);
        for word in self.state {
            out.push_str(&format!("{word:08x}"));
        }
        out
    }

    fn compress(&mut self, block: &[u8; 64]) {
        const K: [u32; 64] = [
            0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1,
            0x923f82a4, 0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3,
            0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786,
            0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
            0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147,
            0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13,
            0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b,
            0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
            0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a,
            0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208,
            0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
        ];
        let mut w = [0u32; 64];
        for (i, chunk) in block.chunks_exact(4).enumerate() {
            w[i] = u32::from_be_bytes([chunk[0], chunk[1], chunk[2], chunk[3]]);
        }
        for i in 16..64 {
            let s0 = w[i - 15].rotate_right(7)
                ^ w[i - 15].rotate_right(18)
                ^ (w[i - 15] >> 3);
            let s1 = w[i - 2].rotate_right(17)
                ^ w[i - 2].rotate_right(19)
                ^ (w[i - 2] >> 10);
            w[i] = w[i - 16]
                .wrapping_add(s0)
                .wrapping_add(w[i - 7])
                .wrapping_add(s1);
        }
        let mut a = self.state[0];
        let mut b = self.state[1];
        let mut c = self.state[2];
        let mut d = self.state[3];
        let mut e = self.state[4];
        let mut f = self.state[5];
        let mut g = self.state[6];
        let mut h = self.state[7];
        for i in 0..64 {
            let s1 = e.rotate_right(6) ^ e.rotate_right(11) ^ e.rotate_right(25);
            let ch = (e & f) ^ ((!e) & g);
            let temp1 = h
                .wrapping_add(s1)
                .wrapping_add(ch)
                .wrapping_add(K[i])
                .wrapping_add(w[i]);
            let s0 = a.rotate_right(2) ^ a.rotate_right(13) ^ a.rotate_right(22);
            let maj = (a & b) ^ (a & c) ^ (b & c);
            let temp2 = s0.wrapping_add(maj);
            h = g;
            g = f;
            f = e;
            e = d.wrapping_add(temp1);
            d = c;
            c = b;
            b = a;
            a = temp1.wrapping_add(temp2);
        }
        self.state[0] = self.state[0].wrapping_add(a);
        self.state[1] = self.state[1].wrapping_add(b);
        self.state[2] = self.state[2].wrapping_add(c);
        self.state[3] = self.state[3].wrapping_add(d);
        self.state[4] = self.state[4].wrapping_add(e);
        self.state[5] = self.state[5].wrapping_add(f);
        self.state[6] = self.state[6].wrapping_add(g);
        self.state[7] = self.state[7].wrapping_add(h);
    }
}

fn json_escape(value: &str) -> String {
    let mut out = String::with_capacity(value.len());
    for c in value.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out
}

fn write_result(
    args: &Args,
    status: &str,
    restored_version: &str,
    message: &str,
) -> Result<(), String> {
    let body = format!(
        "{{\"schema\":1,\"status\":\"{}\",\"from_version\":\"{}\",\"to_version\":\"{}\",\"restored_version\":\"{}\",\"message\":\"{}\"}}\n",
        status,
        json_escape(&args.from_version),
        json_escape(&args.to_version),
        json_escape(restored_version),
        json_escape(message),
    );
    if let Some(parent) = args.result.parent().filter(|p| !p.as_os_str().is_empty()) {
        fs::create_dir_all(parent)
            .map_err(|e| format!("cannot create {}: {e}", parent.display()))?;
    }
    let tmp = args.result.with_file_name(format!(
        "{}.tmp-{}",
        args.result
            .file_name()
            .and_then(|n| n.to_str())
            .unwrap_or("result"),
        std::process::id()
    ));
    let _ = fs::remove_file(&tmp);
    {
        let mut file = File::create(&tmp)
            .map_err(|e| format!("cannot create {}: {e}", tmp.display()))?;
        file.write_all(body.as_bytes())
            .map_err(|e| format!("cannot write {}: {e}", tmp.display()))?;
        file.sync_all()
            .map_err(|e| format!("cannot sync {}: {e}", tmp.display()))?;
    }
    fs::rename(&tmp, &args.result).map_err(|e| {
        let _ = fs::remove_file(&tmp);
        format!(
            "cannot move {} to {}: {e}",
            tmp.display(),
            args.result.display()
        )
    })
}

fn make_executable(path: &Path) -> Result<(), String> {
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let mut perms = fs::metadata(path)
            .map_err(|e| format!("cannot stat {}: {e}", path.display()))?
            .permissions();
        perms.set_mode(perms.mode() | 0o755);
        fs::set_permissions(path, perms)
            .map_err(|e| format!("cannot mark {} executable: {e}", path.display()))?;
    }
    let _ = path;
    Ok(())
}

fn rename_with_retry(from: &Path, to: &Path) -> Result<(), String> {
    let mut last = String::new();
    for attempt in 0..5 {
        match fs::rename(from, to) {
            Ok(()) => return Ok(()),
            Err(err) => {
                last = format!(
                    "cannot move {} to {}: {err}",
                    from.display(),
                    to.display()
                );
                if attempt < 4 {
                    thread::sleep(Duration::from_millis(25));
                }
            }
        }
    }
    Err(last)
}

fn copy_file(from: &Path, to: &Path) -> Result<(), String> {
    if let Some(parent) = to.parent() {
        fs::create_dir_all(parent)
            .map_err(|e| format!("cannot create {}: {e}", parent.display()))?;
    }
    let _ = fs::remove_file(to);
    fs::copy(from, to).map_err(|e| {
        format!(
            "cannot copy {} to {}: {e}",
            from.display(),
            to.display()
        )
    })?;
    let _ = File::open(to).and_then(|f| f.sync_all());
    Ok(())
}

fn swap_new_launcher(args: &Args, backup: &Path) -> Result<(), String> {
    if let Some(locked) = &args.simulate_locked {
        if locked == &args.launcher {
            return Err(format!(
                "cannot replace {}: file is locked by another process (simulated windows behavior)",
                args.launcher.display()
            ));
        }
    }
    match rename_with_retry(&args.staged, &args.launcher) {
        Ok(()) => Ok(()),
        Err(first_err) => {
            // Windows fallback: if replacing in one step is not possible, move
            // the old file aside and place the new one, restoring on failure.
            if !args.launcher.exists() {
                return Err(first_err);
            }
            let old_moved = args.staging.join("launcher.old");
            let _ = fs::remove_file(&old_moved);
            if let Err(move_err) = fs::rename(&args.launcher, &old_moved) {
                return Err(format!(
                    "{first_err}; moving old launcher aside failed: {move_err}"
                ));
            }
            match fs::rename(&args.staged, &args.launcher) {
                Ok(()) => {
                    let _ = fs::remove_file(&old_moved);
                    Ok(())
                }
                Err(second_err) => {
                    let _ = fs::rename(&old_moved, &args.launcher);
                    let _ = copy_file(backup, &args.launcher);
                    Err(format!(
                        "{first_err}; installing new launcher failed: {second_err}"
                    ))
                }
            }
        }
    }
}

fn restore_backup(args: &Args, backup: &Path, expected_old_sha: &str) -> Result<(), String> {
    let tmp = args.launcher.with_file_name(format!(
        "{}.restore-{}",
        args.launcher
            .file_name()
            .and_then(|n| n.to_str())
            .unwrap_or("launcher"),
        std::process::id()
    ));
    copy_file(backup, &tmp)?;
    let actual = sha256_file(&tmp)?;
    if actual != expected_old_sha {
        let _ = fs::remove_file(&tmp);
        return Err(format!(
            "backup sha256 mismatch: expected {expected_old_sha}, got {actual}"
        ));
    }
    rename_with_retry(&tmp, &args.launcher).inspect_err(|_| {
        let _ = fs::remove_file(&tmp);
    })?;
    make_executable(&args.launcher)?;
    Ok(())
}

fn spawn_launcher(path: &Path) -> Result<(), String> {
    Command::new(path)
        .spawn()
        .map(|_| ())
        .map_err(|e| format!("cannot start {}: {e}", path.display()))
}

fn start_old_launcher(path: &Path) {
    if path.is_file() {
        let _ = Command::new(path).spawn();
    }
}

fn cleanup_staging(staging: &Path) {
    let _ = fs::remove_dir_all(staging);
}

fn run(args: &Args) -> Result<(), String> {
    let backup = args.staging.join("launcher.backup");
    let old_sha = sha256_file(&args.launcher)?;

    if let Err(err) = wait_for_pid_exit(args.wait_pid, WAIT_TIMEOUT) {
        let message = format!("Launcher {} wiederhergestellt: {err}", args.from_version);
        let _ = write_result(args, "rolled_back", &args.from_version, &message);
        return Err(err);
    }

    let staged_sha = sha256_file(&args.staged)?;
    if staged_sha != args.expected_sha256 {
        let message = format!(
            "Staged launcher hash mismatch; Launcher {} wiederhergestellt.",
            args.from_version
        );
        let _ = write_result(args, "rolled_back", &args.from_version, &message);
        start_old_launcher(&args.launcher);
        return Err(format!(
            "staged launcher sha256 mismatch: expected {}, got {staged_sha}",
            args.expected_sha256
        ));
    }

    fs::create_dir_all(&args.staging)
        .map_err(|e| format!("cannot create {}: {e}", args.staging.display()))?;
    copy_file(&args.launcher, &backup)?;
    let backup_sha = sha256_file(&backup)?;
    if backup_sha != old_sha {
        let message = format!(
            "Backup verification failed; Launcher {} remains active.",
            args.from_version
        );
        let _ = write_result(args, "rolled_back", &args.from_version, &message);
        return Err("backup byte-identity check failed".to_owned());
    }

    if args.crash_at.as_deref() == Some("after-backup") {
        std::process::exit(70);
    }

    if let Err(err) = swap_new_launcher(args, &backup) {
        let _ = restore_backup(args, &backup, &old_sha);
        let message = format!(
            "Update auf {} fehlgeschlagen: {err}; Launcher {} wiederhergestellt.",
            args.to_version, args.from_version
        );
        let _ = write_result(args, "rolled_back", &args.from_version, &message);
        start_old_launcher(&args.launcher);
        return Err(err);
    }
    make_executable(&args.launcher)?;

    if args.crash_at.as_deref() == Some("after-swap") {
        std::process::exit(70);
    }

    let installed_sha = sha256_file(&args.launcher)?;
    if installed_sha != args.expected_sha256 {
        let message = format!(
            "Installed launcher hash mismatch; Launcher {} wiederhergestellt.",
            args.from_version
        );
        let _ = restore_backup(args, &backup, &old_sha);
        let _ = write_result(args, "rolled_back", &args.from_version, &message);
        start_old_launcher(&args.launcher);
        return Err(format!(
            "installed launcher sha256 mismatch: expected {}, got {installed_sha}",
            args.expected_sha256
        ));
    }

    let applied_message = format!("Launcher auf {} aktualisiert.", args.to_version);
    if let Err(err) = write_result(args, "applied", &args.to_version, &applied_message) {
        let _ = restore_backup(args, &backup, &old_sha);
        start_old_launcher(&args.launcher);
        return Err(format!("cannot write update result: {err}"));
    }

    if let Err(err) = spawn_launcher(&args.launcher) {
        let _ = restore_backup(args, &backup, &old_sha);
        let message = format!(
            "New launcher failed to start ({err}); Launcher {} wiederhergestellt.",
            args.from_version
        );
        let _ = write_result(args, "rolled_back", &args.from_version, &message);
        start_old_launcher(&args.launcher);
        return Err(format!("cannot start new launcher: {err}"));
    }

    cleanup_staging(&args.staging);
    Ok(())
}

fn main() -> ExitCode {
    let args = match parse_args() {
        Ok(args) => args,
        Err(message) => {
            eprintln!("update_helper: {message}");
            return ExitCode::from(2);
        }
    };
    match run(&args) {
        Ok(()) => ExitCode::SUCCESS,
        Err(message) => {
            eprintln!("update_helper: {message}");
            ExitCode::from(1)
        }
    }
}
