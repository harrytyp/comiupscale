//! 4K-Cutscenes von archive.org (`COMI_4k`): Liste holen, filtern, einzeln
//! resume-faehig nach `hd/videos` laden.
//!
//! Die archivierte Liste liefert Original-MP4s mit `source=original`, `size`
//! und `md5` (kein SHA-256). Deshalb gilt die Groesse als Pflicht; der
//! MD5-Hash wird mit einer kleinen, abhaengigkeitsfreien
//! Implementierung geprueft, sofern der Listeneintrag einen gueltigen Hash
//! traegt. Vorhandene Zieldateien mit passender Groesse bleiben unberuehrt.

use std::fs::{self, OpenOptions};
use std::io::{Read, Write};
use std::path::{Path, PathBuf};

use super::download::{part_path, DownloadOptions};
use super::json::{self, Json};

pub const METADATA_URL: &str = "https://archive.org/metadata/COMI_4k";
pub const DOWNLOAD_BASE_URL: &str = "https://archive.org/download/COMI_4k";
pub const VIDEOS_SUBDIR: [&str; 2] = ["hd", "videos"];

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct VideoEntry {
    pub name: String,
    pub url: String,
    pub size: u64,
    pub md5: Option<String>,
    pub length: Option<String>,
    pub width: Option<u32>,
    pub height: Option<u32>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct VideoDownload {
    pub path: PathBuf,
    pub skipped: bool,
    pub downloaded_bytes: u64,
}

/// `<SAN>.mp4`: mindestens ein Grossbuchstabe/Ziffer, danach genau `.mp4`.
pub fn valid_video_name(name: &str) -> bool {
    let Some(stem) = name.strip_suffix(".mp4") else {
        return false;
    };
    !stem.is_empty()
        && stem
            .bytes()
            .all(|b| b.is_ascii_uppercase() || b.is_ascii_digit())
}

/// Zielordner `hd/videos` unterhalb des Spiel-/Zielordners.
pub fn videos_dir(target_root: &Path) -> PathBuf {
    target_root.join(VIDEOS_SUBDIR[0]).join(VIDEOS_SUBDIR[1])
}

fn parse_optional_u32(value: &Json, key: &str) -> Option<u32> {
    let parsed = match value.get(key) {
        Some(Json::Num(n)) if n.is_finite() && *n >= 0.0 && n.fract() == 0.0 => Some(*n as u32),
        Some(Json::Str(text)) => text.trim().parse::<u32>().ok(),
        _ => None,
    };
    parsed.filter(|v| *v > 0)
}

fn parse_optional_text(value: &Json, key: &str) -> Option<String> {
    match value.get(key) {
        Some(Json::Str(text)) if !text.trim().is_empty() => Some(text.trim().to_owned()),
        Some(Json::Num(n)) => Some(n.to_string()),
        _ => None,
    }
}

fn parse_size(value: &Json, ctx: &str, name: &str) -> Result<u64, String> {
    let parsed = match value.get("size") {
        Some(Json::Str(text)) => text.trim().parse::<u64>().ok(),
        Some(Json::Num(n))
            if n.is_finite() && *n >= 1.0 && n.fract() == 0.0 && *n <= u64::MAX as f64 =>
        {
            Some(*n as u64)
        }
        _ => None,
    };
    parsed
        .filter(|size| *size > 0)
        .ok_or_else(|| format!("{ctx}: video {name}: missing or invalid size"))
}

fn parse_metadata_with_base(text: &str, download_base: &str) -> Result<Vec<VideoEntry>, String> {
    if !(download_base.starts_with("https://") || download_base.starts_with("http://")) {
        return Err(format!(
            "video list: download base must be http(s): {download_base:?}"
        ));
    }
    let root = json::parse(text).map_err(|e| format!("video list: {e}"))?;
    let files = root
        .get("files")
        .ok_or_else(|| "video list: missing field `files`".to_owned())?
        .arr()
        .map_err(|e| format!("video list: files: {e}"))?;
    let base = download_base.trim_end_matches('/');
    let mut entries = Vec::new();
    for (index, item) in files.iter().enumerate() {
        let ctx = format!("video list: files[{index}]");
        item.fields().map_err(|e| format!("{ctx}: {e}"))?;
        if item.str_field("source") != Some("original") {
            continue;
        }
        let name = item
            .str_field("name")
            .ok_or_else(|| format!("{ctx}: missing field `name`"))?;
        if !valid_video_name(name) {
            continue;
        }
        let size = parse_size(item, &ctx, name)?;
        let md5 = item
            .str_field("md5")
            .map(|value| value.trim().to_ascii_lowercase())
            .filter(|value| {
                value.len() == 32 && value.bytes().all(|b| b.is_ascii_hexdigit())
            });
        entries.push(VideoEntry {
            name: name.to_owned(),
            url: format!("{base}/{name}"),
            size,
            md5,
            length: parse_optional_text(item, "length"),
            width: parse_optional_u32(item, "width"),
            height: parse_optional_u32(item, "height"),
        });
    }
    Ok(entries)
}

/// Parst eine archive.org-Metadatenliste (`files`-Array) und behaelt nur
/// Original-MP4s mit gueltigem `<SAN>.mp4`-Namen. `download_base` wird fuer
/// die Download-URLs verwendet (archiv.org bzw. lokaler Testserver).
pub fn parse_metadata(text: &str, download_base: &str) -> Result<Vec<VideoEntry>, String> {
    parse_metadata_with_base(text, download_base)
}

fn make_agent(opts: &DownloadOptions) -> ureq::Agent {
    let _ = rustls::crypto::ring::default_provider().install_default();
    ureq::Agent::config_builder()
        .timeout_global(Some(opts.timeout))
        .http_status_as_error(false)
        .build()
        .new_agent()
}

/// Holt die Videoliste von `metadata_url` und filtert sie auf Original-MP4s.
pub fn fetch_metadata(
    metadata_url: &str,
    download_base: &str,
    opts: &DownloadOptions,
) -> Result<Vec<VideoEntry>, String> {
    if !(metadata_url.starts_with("https://") || metadata_url.starts_with("http://")) {
        return Err(format!(
            "video list: metadata url must be http(s): {metadata_url:?}"
        ));
    }
    let agent = make_agent(opts);
    let mut response = agent
        .get(metadata_url)
        .header("User-Agent", &opts.user_agent)
        .call()
        .map_err(|e| format!("video list: request failed: {e}"))?;
    let status = response.status().as_u16();
    if status != 200 {
        return Err(format!("video list: server answered {status}"));
    }
    let mut text = String::new();
    response
        .body_mut()
        .as_reader()
        .read_to_string(&mut text)
        .map_err(|e| format!("video list: cannot read response: {e}"))?;
    parse_metadata_with_base(&text, download_base)
}

pub fn fetch_default_list(opts: &DownloadOptions) -> Result<Vec<VideoEntry>, String> {
    fetch_metadata(METADATA_URL, DOWNLOAD_BASE_URL, opts)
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

fn fetch_once(
    agent: &ureq::Agent,
    entry: &VideoEntry,
    part: &Path,
    opts: &DownloadOptions,
    progress: &mut dyn FnMut(u64, u64) -> bool,
) -> Result<u64, Failure> {
    let part_len = fs::metadata(part).map(|m| m.len()).unwrap_or(0);
    let mut existing = part_len.min(entry.size);
    if part_len > entry.size {
        let _ = fs::remove_file(part);
        existing = 0;
    }
    let mut request = agent
        .get(&entry.url)
        .header("User-Agent", &opts.user_agent);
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
        416 if existing == entry.size => return Ok(0),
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
    let start = if append { existing } else { 0 };
    let expected_body = entry.size - start;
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
    let mut written = start;
    let mut fetched = 0u64;
    loop {
        let n = reader
            .read(&mut buf)
            .map_err(|e| Failure::retry(format!("read failed: {e}"), false))?;
        if n == 0 {
            break;
        }
        if written + n as u64 > entry.size {
            return Err(Failure::fatal(format!(
                "server sent more than the expected {} bytes",
                entry.size
            )));
        }
        file.write_all(&buf[..n])
            .map_err(|e| Failure::fatal(format!("cannot write {}: {e}", part.display())))?;
        written += n as u64;
        fetched += n as u64;
        if !progress(written, entry.size) {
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
    if written != entry.size {
        return Err(Failure::retry(
            format!(
                "incomplete download: {written} of {} bytes",
                entry.size
            ),
            false,
        ));
    }
    Ok(fetched)
}

/// Laedt ein einzelnes Video nach `<target_root>/hd/videos/<name>`.
/// Vorhandene Dateien mit passender Groesse werden uebersprungen; eine
/// vorhandene `.part`-Datei wird per Range fortgesetzt. Fehler lassen keine
/// halbe Zieldatei zurueck.
pub fn ensure_video(
    entry: &VideoEntry,
    target_root: &Path,
    opts: &DownloadOptions,
    progress: &mut dyn FnMut(u64, u64) -> bool,
) -> Result<VideoDownload, String> {
    let name = entry.name.as_str();
    if !valid_video_name(name) {
        return Err(format!("video {name}: invalid file name"));
    }
    if entry.size == 0 {
        return Err(format!("video {name}: download size must not be 0"));
    }
    if !(entry.url.starts_with("https://") || entry.url.starts_with("http://")) {
        return Err(format!(
            "video {name}: download url must be http(s): {:?}",
            entry.url
        ));
    }
    if let Some(md5) = &entry.md5 {
        if md5.len() != 32 || !md5.bytes().all(|b| b.is_ascii_hexdigit()) {
            return Err(format!("video {name}: invalid md5 {md5:?}"));
        }
    }
    let dir = videos_dir(target_root);
    let dest = dir.join(name);
    if let Ok(meta) = fs::metadata(&dest) {
        if meta.is_file() && meta.len() == entry.size {
            return Ok(VideoDownload {
                path: dest,
                skipped: true,
                downloaded_bytes: 0,
            });
        }
        return Err(format!(
            "video {name}: existing file {} has size {}, expected {}; leaving it untouched",
            dest.display(),
            meta.len(),
            entry.size
        ));
    }
    fs::create_dir_all(&dir)
        .map_err(|e| format!("video {name}: cannot create {}: {e}", dir.display()))?;
    let part = part_path(&dest);
    let existing_part = fs::metadata(&part).map(|m| m.len()).unwrap_or(0);
    if existing_part == entry.size {
        verify_md5(name, &part, entry.md5.as_deref())?;
        fs::rename(&part, &dest)
            .map_err(|e| format!("video {name}: cannot move into place: {e}"))?;
        return Ok(VideoDownload {
            path: dest,
            skipped: false,
            downloaded_bytes: 0,
        });
    }
    let agent = make_agent(opts);
    let mut attempt = 0u32;
    let mut downloaded_bytes = 0u64;
    loop {
        attempt += 1;
        match fetch_once(&agent, entry, &part, opts, progress) {
            Ok(fetched) => {
                downloaded_bytes += fetched;
                break;
            }
            Err(failure) => {
                if failure.remove_part {
                    let _ = fs::remove_file(&part);
                }
                if failure.retryable && attempt <= opts.retries {
                    std::thread::sleep(opts.retry_delay * attempt);
                    continue;
                }
                return Err(format!("video {name}: {}", failure.message));
            }
        }
    }
    let meta_len = fs::metadata(&part)
        .map_err(|e| format!("video {name}: cannot stat {}: {e}", part.display()))?
        .len();
    if meta_len != entry.size {
        let _ = fs::remove_file(&part);
        return Err(format!(
            "video {name}: downloaded size {meta_len} does not match {}",
            entry.size
        ));
    }
    if let Err(err) = verify_md5(name, &part, entry.md5.as_deref()) {
        let _ = fs::remove_file(&part);
        return Err(err);
    }
    fs::rename(&part, &dest)
        .map_err(|e| format!("video {name}: cannot move into place: {e}"))?;
    Ok(VideoDownload {
        path: dest,
        skipped: false,
        downloaded_bytes,
    })
}

fn verify_md5(name: &str, path: &Path, expected: Option<&str>) -> Result<(), String> {
    let Some(expected) = expected else {
        return Ok(());
    };
    let actual = md5_file(path).map_err(|e| format!("video {name}: {e}"))?;
    if actual != expected {
        return Err(format!(
            "video {name}: md5 mismatch: expected {expected}, got {actual}"
        ));
    }
    Ok(())
}

pub fn md5_file(path: &Path) -> Result<String, String> {
    let mut file =
        fs::File::open(path).map_err(|e| format!("cannot open {}: {e}", path.display()))?;
    let mut hasher = Md5::new();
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
    let mut hex = String::with_capacity(32);
    for byte in digest {
        hex.push_str(&format!("{byte:02x}"));
    }
    Ok(hex)
}

const MD5_SHIFT: [u32; 64] = [
    7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22, 5, 9, 14, 20, 5, 9, 14, 20,
    5, 9, 14, 20, 5, 9, 14, 20, 4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23,
    6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21,
];

const MD5_K: [u32; 64] = [
    0xd76aa478, 0xe8c7b756, 0x242070db, 0xc1bdceee, 0xf57c0faf, 0x4787c62a, 0xa8304613,
    0xfd469501, 0x698098d8, 0x8b44f7af, 0xffff5bb1, 0x895cd7be, 0x6b901122, 0xfd987193,
    0xa679438e, 0x49b40821, 0xf61e2562, 0xc040b340, 0x265e5a51, 0xe9b6c7aa, 0xd62f105d,
    0x02441453, 0xd8a1e681, 0xe7d3fbc8, 0x21e1cde6, 0xc33707d6, 0xf4d50d87, 0x455a14ed,
    0xa9e3e905, 0xfcefa3f8, 0x676f02d9, 0x8d2a4c8a, 0xfffa3942, 0x8771f681, 0x6d9d6122,
    0xfde5380c, 0xa4beea44, 0x4bdecfa9, 0xf6bb4b60, 0xbebfbc70, 0x289b7ec6, 0xeaa127fa,
    0xd4ef3085, 0x04881d05, 0xd9d4d039, 0xe6db99e5, 0x1fa27cf8, 0xc4ac5665, 0xf4292244,
    0x432aff97, 0xab9423a7, 0xfc93a039, 0x655b59c3, 0x8f0ccc92, 0xffeff47d, 0x85845dd1,
    0x6fa87e4f, 0xfe2ce6e0, 0xa3014314, 0x4e0811a1, 0xf7537e82, 0xbd3af235, 0x2ad7d2bb,
    0xeb86d391,
];

struct Md5 {
    state: [u32; 4],
    buf: [u8; 64],
    buf_len: usize,
    total: u64,
}

impl Md5 {
    fn new() -> Self {
        Self {
            state: [0x67452301, 0xefcdab89, 0x98badcfe, 0x10325476],
            buf: [0u8; 64],
            buf_len: 0,
            total: 0,
        }
    }

    fn process(&mut self, block: &[u8; 64]) {
        let mut words = [0u32; 16];
        for (i, word) in words.iter_mut().enumerate() {
            *word = u32::from_le_bytes([
                block[4 * i],
                block[4 * i + 1],
                block[4 * i + 2],
                block[4 * i + 3],
            ]);
        }
        let mut a = self.state[0];
        let mut b = self.state[1];
        let mut c = self.state[2];
        let mut d = self.state[3];
        for i in 0..64 {
            let (f, g) = match i {
                0..=15 => ((b & c) | (!b & d), i),
                16..=31 => ((d & b) | (!d & c), (5 * i + 1) % 16),
                32..=47 => (b ^ c ^ d, (3 * i + 5) % 16),
                _ => (c ^ (b | !d), (7 * i) % 16),
            };
            let temp = d;
            d = c;
            c = b;
            let sum = a
                .wrapping_add(f)
                .wrapping_add(MD5_K[i])
                .wrapping_add(words[g]);
            b = b.wrapping_add(sum.rotate_left(MD5_SHIFT[i]));
            a = temp;
        }
        self.state[0] = self.state[0].wrapping_add(a);
        self.state[1] = self.state[1].wrapping_add(b);
        self.state[2] = self.state[2].wrapping_add(c);
        self.state[3] = self.state[3].wrapping_add(d);
    }

    fn update(&mut self, mut data: &[u8]) {
        self.total = self.total.wrapping_add(data.len() as u64);
        if self.buf_len > 0 {
            let take = (64 - self.buf_len).min(data.len());
            self.buf[self.buf_len..self.buf_len + take].copy_from_slice(&data[..take]);
            self.buf_len += take;
            data = &data[take..];
            if self.buf_len == 64 {
                let block = self.buf;
                self.process(&block);
                self.buf_len = 0;
            }
        }
        while data.len() >= 64 {
            let mut block = [0u8; 64];
            block.copy_from_slice(&data[..64]);
            self.process(&block);
            data = &data[64..];
        }
        if !data.is_empty() {
            self.buf[..data.len()].copy_from_slice(data);
            self.buf_len = data.len();
        }
    }

    fn finalize(mut self) -> [u8; 16] {
        let bit_len = self.total.wrapping_mul(8);
        self.buf[self.buf_len] = 0x80;
        self.buf_len += 1;
        if self.buf_len > 56 {
            for byte in &mut self.buf[self.buf_len..64] {
                *byte = 0;
            }
            let block = self.buf;
            self.process(&block);
            self.buf_len = 0;
        }
        for byte in &mut self.buf[self.buf_len..56] {
            *byte = 0;
        }
        self.buf[56..64].copy_from_slice(&bit_len.to_le_bytes());
        let block = self.buf;
        self.process(&block);
        let mut out = [0u8; 16];
        for (i, word) in self.state.iter().enumerate() {
            out[4 * i..4 * i + 4].copy_from_slice(&word.to_le_bytes());
        }
        out
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn video_name_rule_accepts_san_and_rejects_traversal_or_mov() {
        assert!(valid_video_name("BBSAN.mp4"));
        assert!(valid_video_name("FG010GP.mp4"));
        assert!(valid_video_name("SB010.mp4"));
        assert!(!valid_video_name("../x.mp4"));
        assert!(!valid_video_name("BBSAN.MOV"));
        assert!(!valid_video_name("bbsan.mp4"));
        assert!(!valid_video_name(".mp4"));
        assert!(!valid_video_name("BBSAN.mp4.part"));
    }

    #[test]
    fn md5_matches_rfc_vectors() {
        let dir = std::env::temp_dir().join(format!("comi-videos-md5-{}", std::process::id()));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).unwrap();
        let path = dir.join("data");
        fs::write(&path, b"").unwrap();
        assert_eq!(md5_file(&path).unwrap(), "d41d8cd98f00b204e9800998ecf8427e");
        fs::write(&path, b"abc").unwrap();
        assert_eq!(md5_file(&path).unwrap(), "900150983cd24fb0d6963f7d28e17f72");
        let _ = fs::remove_dir_all(&dir);
    }
}
