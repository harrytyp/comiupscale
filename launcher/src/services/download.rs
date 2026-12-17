//! Download mit Groessenkontrolle, SHA-256, Resume (.part) und Retry.
//!
//! Bricht nie mit halber Zieldatei ab: Ziel entsteht erst durch Umbenennen der
//! vollstaendig geprueften `.part`-Datei.

use std::fs::{self, OpenOptions};
use std::io::{Read, Write};
use std::path::{Path, PathBuf};
use std::time::Duration;

use sha2::{Digest, Sha256};

use super::pipeline::free_disk_bytes;

#[derive(Clone, Debug)]
pub struct DownloadOptions {
    pub retries: u32,
    pub timeout: Duration,
    pub user_agent: String,
    pub retry_delay: Duration,
}

impl Default for DownloadOptions {
    fn default() -> Self {
        Self {
            retries: 2,
            timeout: Duration::from_secs(60),
            user_agent: "comi-hd-launcher/0.1".to_owned(),
            retry_delay: Duration::from_millis(150),
        }
    }
}

struct Failure {
    message: String,
    retryable: bool,
    remove_part: bool,
}

impl Failure {
    fn fatal(message: impl Into<String>) -> Self {
        Self {
            message: message.into(),
            retryable: false,
            remove_part: true,
        }
    }
    fn retry(message: impl Into<String>, remove_part: bool) -> Self {
        Self {
            message: message.into(),
            retryable: true,
            remove_part,
        }
    }
}

pub fn part_path(dest: &Path) -> PathBuf {
    let name = dest.file_name().and_then(|n| n.to_str()).unwrap_or("download");
    dest.with_file_name(format!("{name}.part"))
}

pub fn sha256_file(path: &Path) -> Result<String, String> {
    let mut file =
        fs::File::open(path).map_err(|e| format!("cannot open {}: {e}", path.display()))?;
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
    let digest = hasher.finalize();
    let mut hex = String::with_capacity(64);
    for byte in digest {
        hex.push_str(&format!("{byte:02x}"));
    }
    Ok(hex)
}

fn make_agent(opts: &DownloadOptions) -> ureq::Agent {
    let _ = rustls::crypto::ring::default_provider().install_default();
    ureq::Agent::config_builder()
        .timeout_global(Some(opts.timeout))
        .http_status_as_error(false)
        .build()
        .new_agent()
}

fn fetch_once(
    agent: &ureq::Agent,
    url: &str,
    part: &Path,
    size: u64,
    opts: &DownloadOptions,
    progress: &mut dyn FnMut(u64, u64) -> bool,
) -> Result<(), Failure> {
    let existing = fs::metadata(part).map(|m| m.len()).unwrap_or(0);
    let mut existing = existing.min(size);
    if fs::metadata(part).map(|m| m.len()).unwrap_or(0) > size {
        let _ = fs::remove_file(part);
        existing = 0;
    }
    let mut request = agent.get(url).header("User-Agent", &opts.user_agent);
    if existing > 0 {
        request = request.header("Range", format!("bytes={existing}-"));
    }
    let mut response = request
        .call()
        .map_err(|e| Failure::retry(format!("request failed: {e}"), false))?;
    let status = response.status().as_u16();
    let append = match status {
        200 => false,
        206 => existing > 0,
        416 if existing == size => return Ok(()),
        416 => return Err(Failure::fatal("server rejected the range request (416)")),
        429 | 500..=599 => {
            return Err(Failure::retry(format!("server answered {status}"), false))
        }
        other => return Err(Failure::fatal(format!("server answered {other}"))),
    };
    let content_length = response
        .headers()
        .get("content-length")
        .and_then(|v| v.to_str().ok())
        .and_then(|s| s.parse::<u64>().ok());
    let expected_body = if append { size - existing } else { size };
    if let Some(len) = content_length {
        if len != expected_body {
            return Err(Failure::fatal(format!(
                "content-length {len} does not match expected {expected_body}"
            )));
        }
    }
    let mut file = if append {
        OpenOptions::new()
            .append(true)
            .open(part)
            .map_err(|e| Failure::retry(format!("cannot open {}: {e}", part.display()), false))?
    } else {
        let _ = fs::remove_file(part);
        OpenOptions::new()
            .create(true)
            .write(true)
            .truncate(true)
            .open(part)
            .map_err(|e| Failure::retry(format!("cannot create {}: {e}", part.display()), false))?
    };
    let mut reader = response.body_mut().as_reader();
    let mut buf = [0u8; 16384];
    let mut written = if append { existing } else { 0 };
    loop {
        let n = reader
            .read(&mut buf)
            .map_err(|e| Failure::retry(format!("read failed: {e}"), false))?;
        if n == 0 {
            break;
        }
        if written + n as u64 > size {
            return Err(Failure::fatal(format!(
                "server sent more than the expected {size} bytes"
            )));
        }
        file.write_all(&buf[..n])
            .map_err(|e| Failure::fatal(format!("cannot write {}: {e}", part.display())))?;
        written += n as u64;
        if !progress(written, size) {
            return Err(Failure {
                message: "cancelled".to_owned(),
                retryable: false,
                remove_part: false,
            });
        }
    }
    file.flush()
        .map_err(|e| Failure::fatal(format!("cannot flush {}: {e}", part.display())))?;
    drop(file);
    if written != size {
        return Err(Failure::retry(
            format!("incomplete download: {written} of {size} bytes"),
            false,
        ));
    }
    Ok(())
}

/// Checks whether `size` bytes fit into the filesystem holding `dest`.
/// Returns `Ok(())` if `df` reports no usable value (0 bytes) to avoid false aborts.
pub fn check_space(dest: &Path, size: u64) -> Result<(), String> {
    let dir = dest
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or_else(|| Path::new("."));
    let free = free_disk_bytes(dir);
    if free > 0 && free < size {
        return Err(format!(
            "not enough disk space: need {size} bytes, {free} bytes free in {}",
            dir.display()
        ));
    }
    Ok(())
}

/// Downloads `url` to `dest`, verifying size and SHA-256 before moving it into place.
pub fn download_to(
    url: &str,
    dest: &Path,
    size: u64,
    sha256: &str,
    opts: &DownloadOptions,
    progress: &mut dyn FnMut(u64, u64) -> bool,
) -> Result<(), String> {
    if !(url.starts_with("https://") || url.starts_with("http://")) {
        return Err(format!("download url must be http(s): {url:?}"));
    }
    if size == 0 {
        return Err("download size must not be 0".to_owned());
    }
    if !crate::services::manifest::is_sha256(sha256) {
        return Err(format!("download sha256 is invalid: {sha256:?}"));
    }
    if let Some(parent) = dest.parent().filter(|p| !p.as_os_str().is_empty()) {
        fs::create_dir_all(parent)
            .map_err(|e| format!("cannot create {}: {e}", parent.display()))?;
    }
    check_space(dest, size)?;
    let part = part_path(dest);
    let agent = make_agent(opts);
    let mut attempt = 0u32;
    loop {
        attempt += 1;
        match fetch_once(&agent, url, &part, size, opts, progress) {
            Ok(()) => break,
            Err(failure) => {
                if failure.remove_part {
                    let _ = fs::remove_file(&part);
                }
                if failure.retryable && attempt <= opts.retries {
                    std::thread::sleep(opts.retry_delay * attempt);
                    continue;
                }
                return Err(failure.message);
            }
        }
    }
    let meta_len = fs::metadata(&part)
        .map_err(|e| format!("cannot stat {}: {e}", part.display()))?
        .len();
    if meta_len != size {
        let _ = fs::remove_file(&part);
        return Err(format!("downloaded size {meta_len} does not match {size}"));
    }
    let actual = sha256_file(&part)?;
    if actual != sha256 {
        let _ = fs::remove_file(&part);
        return Err(format!(
            "sha256 mismatch: expected {sha256}, got {actual}"
        ));
    }
    fs::rename(&part, dest)
        .map_err(|e| format!("cannot move {} to {}: {e}", part.display(), dest.display()))?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::{BufRead, BufReader};
    use std::net::{TcpListener, TcpStream};
    use std::sync::mpsc;
    use std::thread;
    use std::time::Duration;

    struct Reply {
        status: u16,
        headers: Vec<(String, String)>,
        pieces: Vec<Vec<u8>>,
        piece_delay: Duration,
    }

    fn reply(status: u16, body: &[u8]) -> Reply {
        Reply {
            status,
            headers: vec![("Content-Length".to_owned(), body.len().to_string())],
            pieces: vec![body.to_vec()],
            piece_delay: Duration::ZERO,
        }
    }

    /// Starts a local HTTP server; `script` decides each reply from the request text.
    /// Returns (base url, recorded requests, join handle).
    fn start_server(
        script: impl Fn(usize, &str) -> Reply + Send + 'static,
    ) -> (String, mpsc::Receiver<String>, thread::JoinHandle<()>) {
        let listener = TcpListener::bind("127.0.0.1:0").expect("bind");
        let base = format!("http://{}", listener.local_addr().unwrap());
        let (tx, rx) = mpsc::channel();
        let handle = thread::spawn(move || {
            for index in 0..64 {
                let Ok((mut stream, _)) = listener.accept() else {
                    break;
                };
                let request = read_request(&mut stream);
                let _ = tx.send(request.clone());
                let rep = script(index, &request);
                let reason = match rep.status {
                    200 => "OK",
                    206 => "Partial Content",
                    416 => "Range Not Satisfiable",
                    429 => "Too Many Requests",
                    500 => "Internal Server Error",
                    503 => "Service Unavailable",
                    _ => "Error",
                };
                let mut head = format!("HTTP/1.1 {} {reason}\r\nConnection: close\r\n", rep.status);
                for (name, value) in &rep.headers {
                    head.push_str(&format!("{name}: {value}\r\n"));
                }
                head.push_str("\r\n");
                let _ = stream.write_all(head.as_bytes());
                for piece in &rep.pieces {
                    if stream.write_all(piece).is_err() {
                        break;
                    }
                    let _ = stream.flush();
                    if !rep.piece_delay.is_zero() {
                        thread::sleep(rep.piece_delay);
                    }
                }
            }
        });
        (base, rx, handle)
    }

    fn read_request(stream: &mut TcpStream) -> String {
        let mut reader = BufReader::new(stream.try_clone().expect("clone"));
        let mut text = String::new();
        let mut line = String::new();
        while reader.read_line(&mut line).unwrap_or(0) > 0 {
            text.push_str(&line);
            if line == "\r\n" {
                break;
            }
            line.clear();
        }
        text
    }

    fn temp_dir(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("comi-hd-download-{tag}-{}", std::process::id()));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).unwrap();
        dir
    }

    fn payload(len: usize) -> Vec<u8> {
        (0..len).map(|i| (i * 31 % 251) as u8).collect()
    }

    fn digest(data: &[u8]) -> String {
        let mut h = Sha256::new();
        h.update(data);
        let mut out = String::new();
        for b in h.finalize() {
            out.push_str(&format!("{b:02x}"));
        }
        out
    }

    fn opts(retries: u32) -> DownloadOptions {
        DownloadOptions {
            retries,
            timeout: Duration::from_secs(5),
            user_agent: "test-agent".to_owned(),
            retry_delay: Duration::from_millis(5),
        }
    }

    #[test]
    fn success_full_download_moves_file_and_drops_part() {
        let dir = temp_dir("ok");
        let body = payload(5000);
        let sha = digest(&body);
        let (base, requests, handle) = start_server(move |_, _| reply(200, &body));
        let dest = dir.join("asset.zip");
        download_to(&format!("{base}/asset"), &dest, 5000, &sha, &opts(0), &mut |_, _| true)
            .expect("download");
        assert_eq!(fs::read(&dest).unwrap().len(), 5000);
        assert!(!part_path(&dest).exists());
        let req = requests.recv().unwrap();
        assert!(req.starts_with("GET /asset HTTP/1.1"), "{req}");
        assert!(req.to_lowercase().contains("user-agent: test-agent"), "{req}");
        drop(handle);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn wrong_hash_and_oversized_reply_leave_no_target() {
        let dir = temp_dir("hash");
        let body = payload(1000);
        let (base, _requests, handle) = start_server({
            let body = body.clone();
            move |_, _| reply(200, &body)
        });
        let dest = dir.join("bad-hash.zip");
        let err = download_to(
            &format!("{base}/a"),
            &dest,
            1000,
            &"0".repeat(64),
            &opts(0),
            &mut |_, _| true,
        )
        .unwrap_err();
        assert!(err.contains("sha256 mismatch"), "{err}");
        assert!(!dest.exists() && !part_path(&dest).exists());
        drop(handle);

        // server sends more than declared
        let (base, _requests, handle) = start_server(move |_, _| reply(200, &vec![7u8; 2000]));
        let dest = dir.join("too-big.zip");
        let err = download_to(
            &format!("{base}/big"),
            &dest,
            1000,
            &digest(&vec![7u8; 2000]),
            &opts(0),
            &mut |_, _| true,
        )
        .unwrap_err();
        assert!(
            err.contains("more than") || err.contains("does not match expected"),
            "{err}"
        );
        assert!(!dest.exists() && !part_path(&dest).exists());
        drop(handle);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn short_reply_is_reported_as_incomplete() {
        let dir = temp_dir("short");
        let body = payload(1000);
        let sha = digest(&body);
        let (base, _r, handle) = start_server({
            let body = body.clone();
            move |_, _| {
                let mut r = reply(200, &body[..400]);
                r.headers = Vec::new(); // no content-length so only the byte count reveals it
                r
            }
        });
        let dest = dir.join("short.zip");
        let err = download_to(&format!("{base}/s"), &dest, 1000, &sha, &opts(0), &mut |_, _| true)
            .unwrap_err();
        assert!(err.contains("incomplete"), "{err}");
        assert!(!dest.exists());
        drop(handle);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn retries_after_500_then_succeeds() {
        let dir = temp_dir("retry");
        let body = payload(3000);
        let sha = digest(&body);
        let (base, requests, handle) = start_server({
            let body = body.clone();
            move |index, _| {
                if index < 2 {
                    reply(500, b"oops")
                } else {
                    reply(200, &body)
                }
            }
        });
        let dest = dir.join("retry.zip");
        download_to(&format!("{base}/r"), &dest, 3000, &sha, &opts(3), &mut |_, _| true)
            .expect("retry succeeds");
        assert_eq!(fs::read(&dest).unwrap(), body);
        let mut count = 0;
        while requests.try_recv().is_ok() {
            count += 1;
        }
        assert_eq!(count, 3, "expected two 500 replies and then a good one");
        drop(handle);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn abort_keeps_part_and_resume_sends_range() {
        let dir = temp_dir("resume");
        let body = payload(40000);
        let sha = digest(&body);
        // server streams in 4 KB pieces with a short pause so the client can abort mid-way
        let (base, requests, handle) = start_server({
            let body = body.clone();
            move |index, request| {
                if index == 0 {
                    let mut r = reply(200, &body);
                    r.pieces = body.chunks(4096).map(|c| c.to_vec()).collect();
                    r.piece_delay = Duration::from_millis(2);
                    r
                } else {
                    // parse Range: bytes=<n>-
                    let range = request
                        .lines()
                        .find(|l| l.to_ascii_lowercase().starts_with("range:"))
                        .and_then(|l| l.split_once('='))
                        .map(|(_, v)| v.trim())
                        .and_then(|v| v.strip_suffix('-'))
                        .and_then(|v| v.parse::<usize>().ok())
                        .unwrap_or(0);
                    let rest = &body[range.min(body.len())..];
                    let mut r = reply(206, rest);
                    r.headers.push((
                        "Content-Range".to_owned(),
                        format!("bytes {}-{}/{}", range, body.len() - 1, body.len()),
                    ));
                    r
                }
            }
        });
        let dest = dir.join("resume.zip");
        // abort once more than 5000 bytes are written
        let err = download_to(&format!("{base}/res"), &dest, 40000, &sha, &opts(0), &mut |got, _| got <= 5000)
            .unwrap_err();
        assert!(err.contains("cancelled"), "{err}");
        assert!(!dest.exists());
        let part = part_path(&dest);
        let have = fs::metadata(&part).unwrap().len();
        assert!(have > 0 && have < 40000, "partial file size {have}");

        download_to(&format!("{base}/res"), &dest, 40000, &sha, &opts(0), &mut |_, _| true)
            .expect("resume completes");
        assert_eq!(fs::read(&dest).unwrap(), body);
        let first = requests.recv().unwrap();
        let second = requests.recv().unwrap();
        let lower_first = first.to_ascii_lowercase();
        let lower_second = second.to_ascii_lowercase();
        assert!(!lower_first.contains("range:"), "{first}");
        assert!(lower_second.contains("range: bytes="), "{second}");
        drop(handle);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn server_ignoring_range_restarts_cleanly() {
        let dir = temp_dir("norange");
        let body = payload(10000);
        let sha = digest(&body);
        let part = dir.join("r.zip.part");
        fs::create_dir_all(&dir).unwrap();
        // leave a stale partial with wrong content for the same target
        fs::write(&part, vec![0u8; 100]).unwrap();
        let (base, _requests, handle) = start_server({
            let body = body.clone();
            move |_, _| reply(200, &body) // always 200, ignores Range
        });
        let dest = dir.join("r.zip");
        download_to(&format!("{base}/x"), &dest, 10000, &sha, &opts(0), &mut |_, _| true)
            .expect("full restart");
        assert_eq!(fs::read(&dest).unwrap(), body);
        drop(handle);
        let _ = fs::remove_dir_all(&dir);
    }
}
