//! Logquellen sammeln, redigieren, als ZIP verpacken und eine Issue-URL bauen.
//!
//! Der Dienst legt nur feste Logdateien und eine erzeugte Systeminfo ins ZIP,
//! nie Spiel- oder Binaerdateien. Fehlende oder binaere Quellen blockieren den
//! Report nicht, sie werden nur namentlich als fehlend gemeldet.

use std::fmt::Write as _;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

use super::engine::EngineRequest;

/// Maximale Groesse einer einzelnen Logquelle im Report (64 KiB).
pub const MAX_LOG_BYTES: usize = 64 * 1024;
/// Maximale Groesse des fertigen ZIP-Reports (512 KiB).
pub const MAX_REPORT_BYTES: usize = 512 * 1024;
/// GitHub-Repository fuer vorausgefuellte Bug-Reports.
pub const ISSUE_REPO: &str = "harrytyp/comiupscale";

/// Vorlage fuer den Issue-Text. Platzhalter werden einzeilig gefuellt, damit
/// die Zeilenzahl des fertigen Texts gleich bleibt.
pub const ISSUE_BODY_TEMPLATE: &str = "## Beschreibung\n\nBitte beschreibe den Fehler und was du erwartet hast.\n\n## Schritte zur Reproduktion\n\n1. \n2. \n3. \n\n## Umgebung\nLauncher: {launcher_version}\nEngine: {engine_version}\nHD-Paket: {hd_version}\nReport: {report_name}\nFehlende Quellen: {missing}\n";

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct LogSource {
    pub name: &'static str,
    pub entry: &'static str,
    pub path: PathBuf,
    pub optional: bool,
}

impl LogSource {
    pub fn file(
        name: &'static str,
        entry: &'static str,
        path: impl Into<PathBuf>,
        optional: bool,
    ) -> Self {
        Self {
            name,
            entry,
            path: path.into(),
            optional,
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Redaction {
    pub username: String,
    pub home: String,
}

impl Redaction {
    pub fn new(username: impl Into<String>, home: impl Into<String>) -> Self {
        Self {
            username: username.into(),
            home: home.into(),
        }
    }
}

/// Quellenliste fuer den Report. Der Engine-Log kommt aus `EngineRequest.log_path`.
pub fn log_sources(
    request: &EngineRequest,
    launcher_log: impl Into<PathBuf>,
    pipeline_log: impl Into<PathBuf>,
    hd_state_log: impl Into<PathBuf>,
) -> Vec<LogSource> {
    vec![
        LogSource::file("Launcher-Log", "logs/launcher.log", launcher_log, true),
        LogSource::file("Pipeline-Log", "logs/pipeline.log", pipeline_log, true),
        LogSource::file("hd_state.log", "logs/hd_state.log", hd_state_log, true),
        LogSource::file("Engine-Log", "logs/engine.log", request.log_path.clone(), true),
    ]
}

fn is_ascii_boundary(text: &str, index: usize) -> bool {
    text.is_char_boundary(index)
}

fn replace_ascii_case_insensitive(haystack: &str, needle: &str, replacement: &str) -> String {
    if needle.is_empty() {
        return haystack.to_owned();
    }
    let hay = haystack.as_bytes();
    let ndl = needle.as_bytes();
    let mut out = String::with_capacity(haystack.len());
    let mut i = 0usize;
    while i < hay.len() {
        if i + ndl.len() <= hay.len()
            && hay[i..i + ndl.len()].eq_ignore_ascii_case(ndl)
            && is_ascii_boundary(haystack, i)
            && is_ascii_boundary(haystack, i + ndl.len())
        {
            out.push_str(replacement);
            i += ndl.len();
        } else {
            let ch = haystack[i..].chars().next().unwrap();
            out.push(ch);
            i += ch.len_utf8();
        }
    }
    out
}

fn replace_unc_paths(text: &str) -> String {
    let bytes = text.as_bytes();
    let mut out = String::with_capacity(text.len());
    let mut i = 0usize;
    while i < bytes.len() {
        if i + 1 < bytes.len() && bytes[i] == b'\\' && bytes[i + 1] == b'\\' {
            let mut end = i + 2;
            while end < bytes.len() {
                let b = bytes[end];
                if b.is_ascii_whitespace() || matches!(b, b'"' | b'\'' | b'<' | b'>' | b'\0') {
                    break;
                }
                end += 1;
            }
            out.push_str("<UNC>");
            i = end;
            continue;
        }
        let ch = text[i..].chars().next().unwrap();
        out.push(ch);
        i += ch.len_utf8();
    }
    out
}

fn is_word_byte(byte: u8) -> bool {
    byte.is_ascii_alphanumeric() || byte == b'_'
}

fn token_run_end(
    bytes: &[u8],
    start: usize,
    min_len: usize,
    allowed: impl Fn(u8) -> bool,
) -> Option<usize> {
    let mut end = start;
    while end < bytes.len() && allowed(bytes[end]) {
        end += 1;
    }
    if end - start >= min_len {
        Some(end)
    } else {
        None
    }
}

fn replace_tokens(text: &str) -> String {
    let bytes = text.as_bytes();
    let mut out = String::with_capacity(text.len());
    let mut i = 0usize;
    while i < bytes.len() {
        let at_boundary =
            is_ascii_boundary(text, i) && (i == 0 || !is_word_byte(bytes[i - 1]));
        if at_boundary {
            if bytes[i..].starts_with(b"Bearer ") {
                let start = i + b"Bearer ".len();
                let mut end = start;
                while end < bytes.len() && !bytes[end].is_ascii_whitespace() {
                    end += 1;
                }
                if end - start >= 16 && is_ascii_boundary(text, end) {
                    out.push_str("Bearer ");
                    out.push_str("<TOKEN>");
                    i = end;
                    continue;
                }
            }
            if bytes[i..].starts_with(b"github_pat_") {
                let start = i + b"github_pat_".len();
                if let Some(end) = token_run_end(bytes, start, 20, |b| {
                    b.is_ascii_alphanumeric() || b == b'_'
                }) {
                    out.push_str("<TOKEN>");
                    i = end;
                    continue;
                }
            }
            let gh_prefix = [
                &b"ghp_"[..],
                &b"gho_"[..],
                &b"ghu_"[..],
                &b"ghs_"[..],
                &b"ghr_"[..],
            ]
            .iter()
            .any(|prefix| bytes[i..].starts_with(*prefix));
            if gh_prefix {
                let start = i + 4;
                if let Some(end) = token_run_end(bytes, start, 20, |b| b.is_ascii_alphanumeric()) {
                    out.push_str("<TOKEN>");
                    i = end;
                    continue;
                }
            }
            if bytes[i..].starts_with(b"sk-") || bytes[i..].starts_with(b"sk_") {
                let start = i + 3;
                if let Some(end) = token_run_end(bytes, start, 16, |b| {
                    b.is_ascii_alphanumeric() || b == b'_' || b == b'-'
                }) {
                    out.push_str("<TOKEN>");
                    i = end;
                    continue;
                }
            }
            if bytes[i..].starts_with(b"AKIA") {
                let start = i + 4;
                if let Some(end) = token_run_end(bytes, start, 16, |b| {
                    b.is_ascii_uppercase() || b.is_ascii_digit()
                }) {
                    out.push_str("<TOKEN>");
                    i = end;
                    continue;
                }
            }
        }
        let ch = text[i..].chars().next().unwrap();
        out.push(ch);
        i += ch.len_utf8();
    }
    out
}

fn replace_windows_homes(text: &str, username: &str) -> String {
    if username.is_empty() {
        return text.to_owned();
    }
    let bytes = text.as_bytes();
    let user = username.as_bytes();
    let mut out = String::with_capacity(text.len());
    let mut i = 0usize;
    while i < bytes.len() {
        let mut matched = None;
        if i + 8 < bytes.len() && bytes[i].is_ascii_alphabetic() && bytes[i + 1] == b':' {
            let sep = bytes[i + 2];
            if sep == b'\\' || sep == b'/' {
                let users_start = i + 3;
                if users_start + 5 <= bytes.len()
                    && bytes[users_start..users_start + 5].eq_ignore_ascii_case(b"Users")
                {
                    let sep2 = bytes[users_start + 5];
                    if sep2 == b'\\' || sep2 == b'/' {
                        let name_start = users_start + 6;
                        let name_end = name_start + user.len();
                        if name_end <= bytes.len()
                            && bytes[name_start..name_end].eq_ignore_ascii_case(user)
                            && is_ascii_boundary(text, name_end)
                        {
                            matched = Some(name_end);
                        }
                    }
                }
            }
        }
        if let Some(end) = matched {
            out.push_str("<HOME>");
            i = end;
        } else {
            let ch = text[i..].chars().next().unwrap();
            out.push(ch);
            i += ch.len_utf8();
        }
    }
    out
}

/// Reine Textfunktion: ersetzt Token-Strings, Benutzername (auch gemischte
/// Schreibweise), Home-Pfade (Unix und Windows-Laufwerk) und UNC-Pfade durch
/// Platzhalter.
pub fn redact_text(text: &str, redaction: &Redaction) -> String {
    let mut out = replace_tokens(text);
    out = replace_unc_paths(&out);
    let username = redaction.username.as_str();
    let home = redaction.home.as_str();
    if !home.is_empty() {
        out = replace_ascii_case_insensitive(&out, home, "<HOME>");
        let alt = if home.contains('\\') {
            home.replace('\\', "/")
        } else {
            home.replace('/', "\\")
        };
        if alt != home {
            out = replace_ascii_case_insensitive(&out, &alt, "<HOME>");
        }
        if !username.is_empty() {
            for prefix in ["/home/", "/Users/"] {
                let needle = format!("{prefix}{username}");
                out = replace_ascii_case_insensitive(&out, &needle, "<HOME>");
            }
        }
    }
    if !username.is_empty() {
        out = replace_windows_homes(&out, username);
        out = replace_ascii_case_insensitive(&out, username, "<USER>");
    }
    out
}

/// Kuerzt einen langen Text auf die letzten `max_bytes` Bytes und behaelt
/// ganze Zeilen am Ende. Die erste angebrochene Zeile faellt weg.
pub fn truncate_tail(text: &str, max_bytes: usize) -> String {
    if text.len() <= max_bytes {
        return text.to_owned();
    }
    const MARKER: &str = "[... gekuerzt: erste Zeilen entfernt ...]\n";
    if max_bytes <= MARKER.len() + 1 {
        let mut start = text.len() - max_bytes;
        while !text.is_char_boundary(start) {
            start += 1;
        }
        return text[start..].to_owned();
    }
    let budget = max_bytes - MARKER.len();
    let mut start = text.len() - budget;
    while !text.is_char_boundary(start) {
        start += 1;
    }
    if start > 0 && !text[..start].ends_with('\n') {
        if let Some(pos) = text[start..].find('\n') {
            start += pos + 1;
        }
    }
    format!("{MARKER}{}", &text[start..])
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ReportEntry {
    pub source: String,
    pub entry_name: String,
    pub content: String,
    pub truncated: bool,
    pub original_len: usize,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Report {
    pub zip_name: String,
    pub zip: Vec<u8>,
    pub entries: Vec<ReportEntry>,
    pub missing: Vec<String>,
    pub skipped: Vec<String>,
    pub present_sources: usize,
    pub launcher_version: String,
    pub engine_version: String,
    pub hd_version: String,
    pub date_stamp: String,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ReportInput {
    pub sources: Vec<LogSource>,
    pub redaction: Redaction,
    pub launcher_version: String,
    pub engine_version: String,
    pub hd_version: String,
}

pub fn crc32(data: &[u8]) -> u32 {
    let mut crc = 0xffff_ffffu32;
    for &b in data {
        crc ^= b as u32;
        for _ in 0..8 {
            crc = if crc & 1 != 0 {
                (crc >> 1) ^ 0xedb8_8320
            } else {
                crc >> 1
            };
        }
    }
    !crc
}

/// Kleiner ZIP-Writer im Stored-Verfahren (ohne neue Abhaengigkeit).
pub fn zip_stored(entries: &[(String, Vec<u8>)]) -> Vec<u8> {
    let mut out = Vec::new();
    let mut central = Vec::new();
    for (name, data) in entries {
        let offset = out.len() as u32;
        let name_bytes = name.as_bytes();
        let crc = crc32(data);
        let size = data.len() as u32;
        out.extend_from_slice(&0x0403_4b50u32.to_le_bytes());
        out.extend_from_slice(&20u16.to_le_bytes());
        out.extend_from_slice(&0x0800u16.to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out.extend_from_slice(&0u32.to_le_bytes());
        out.extend_from_slice(&crc.to_le_bytes());
        out.extend_from_slice(&size.to_le_bytes());
        out.extend_from_slice(&size.to_le_bytes());
        out.extend_from_slice(&(name_bytes.len() as u16).to_le_bytes());
        out.extend_from_slice(&0u16.to_le_bytes());
        out.extend_from_slice(name_bytes);
        out.extend_from_slice(data);

        central.extend_from_slice(&0x0201_4b50u32.to_le_bytes());
        central.extend_from_slice(&((3u16 << 8) | 20).to_le_bytes());
        central.extend_from_slice(&20u16.to_le_bytes());
        central.extend_from_slice(&0x0800u16.to_le_bytes());
        central.extend_from_slice(&0u16.to_le_bytes());
        central.extend_from_slice(&0u32.to_le_bytes());
        central.extend_from_slice(&crc.to_le_bytes());
        central.extend_from_slice(&size.to_le_bytes());
        central.extend_from_slice(&size.to_le_bytes());
        central.extend_from_slice(&(name_bytes.len() as u16).to_le_bytes());
        central.extend_from_slice(&0u16.to_le_bytes());
        central.extend_from_slice(&0u16.to_le_bytes());
        central.extend_from_slice(&0u16.to_le_bytes());
        central.extend_from_slice(&0u16.to_le_bytes());
        central.extend_from_slice(&(0o100644u32 << 16).to_le_bytes());
        central.extend_from_slice(&offset.to_le_bytes());
        central.extend_from_slice(name_bytes);
    }
    let cd_offset = out.len() as u32;
    let count = entries.len() as u16;
    out.extend_from_slice(&central);
    out.extend_from_slice(&0x0605_4b50u32.to_le_bytes());
    out.extend_from_slice(&0u16.to_le_bytes());
    out.extend_from_slice(&0u16.to_le_bytes());
    out.extend_from_slice(&count.to_le_bytes());
    out.extend_from_slice(&count.to_le_bytes());
    out.extend_from_slice(&(central.len() as u32).to_le_bytes());
    out.extend_from_slice(&cd_offset.to_le_bytes());
    out.extend_from_slice(&0u16.to_le_bytes());
    out
}

fn civil_from_days(days: i64) -> (i64, u32, u32) {
    let z = days + 719_468;
    let era = if z >= 0 { z } else { z - 146_096 } / 146_097;
    let doe = z - era * 146_097;
    let yoe = (doe - doe / 1_460 + doe / 36_524 - doe / 146_096) / 365;
    let y = yoe + era * 400;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1;
    let m = if mp < 10 { mp + 3 } else { mp - 9 };
    (if m <= 2 { y + 1 } else { y }, m as u32, d as u32)
}

pub fn date_stamp(time: SystemTime) -> String {
    let secs = time
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs() as i64)
        .unwrap_or(0);
    let days = secs.div_euclid(86_400);
    let (year, month, day) = civil_from_days(days);
    format!("{year:04}{month:02}{day:02}")
}

pub(crate) fn read_text_log(path: &Path) -> Result<String, bool> {
    match fs::read(path) {
        Ok(bytes) => {
            if bytes.contains(&0) {
                return Err(true);
            }
            match std::str::from_utf8(&bytes) {
                Ok(text) => Ok(text.to_owned()),
                Err(_) => Err(true),
            }
        }
        Err(_) => Err(false),
    }
}

fn systeminfo_text(input: &ReportInput, stamp: &str, missing: &[String]) -> String {
    let missing_text = if missing.is_empty() {
        "keine".to_owned()
    } else {
        missing.join(", ")
    };
    let mut out = String::new();
    let _ = writeln!(out, "COMI HD Launcher Report");
    let _ = writeln!(out, "Datum: {stamp}");
    let _ = writeln!(out, "Launcher: {}", input.launcher_version);
    let _ = writeln!(out, "Engine: {}", input.engine_version);
    let _ = writeln!(out, "HD-Paket: {}", input.hd_version);
    let _ = writeln!(
        out,
        "System: {} {}",
        std::env::consts::OS,
        std::env::consts::ARCH
    );
    let _ = writeln!(out, "Fehlende Quellen: {missing_text}");
    let _ = writeln!(out, "Groessenlimit: {MAX_LOG_BYTES} Bytes je Log, {MAX_REPORT_BYTES} Bytes ZIP");
    out
}

fn report_meta_text(report: &Report) -> String {
    let missing = if report.missing.is_empty() {
        "keine".to_owned()
    } else {
        report.missing.join(", ")
    };
    let skipped = if report.skipped.is_empty() {
        "keine".to_owned()
    } else {
        report.skipped.join(", ")
    };
    let mut out = String::new();
    let _ = writeln!(out, "Report: {}", report.zip_name);
    let _ = writeln!(out, "Datum: {}", report.date_stamp);
    let _ = writeln!(out, "Launcher: {}", report.launcher_version);
    let _ = writeln!(out, "Engine: {}", report.engine_version);
    let _ = writeln!(out, "HD-Paket: {}", report.hd_version);
    let _ = writeln!(out, "Vorhandene Quellen: {}", report.present_sources);
    let _ = writeln!(out, "Fehlende Quellen: {missing}");
    let _ = writeln!(out, "Uebersprungene Quellen: {skipped}");
    let _ = writeln!(out, "Groessenlimit: {MAX_LOG_BYTES} Bytes je Log, {MAX_REPORT_BYTES} Bytes ZIP");
    out
}

pub fn build_report(input: &ReportInput) -> Report {
    build_report_at(input, SystemTime::now())
}

pub fn build_report_at(input: &ReportInput, time: SystemTime) -> Report {
    let stamp = date_stamp(time);
    let zip_name = format!("comi-hd-report-{stamp}.zip");
    let mut entries: Vec<ReportEntry> = Vec::new();
    let mut zip_entries: Vec<(String, Vec<u8>)> = Vec::new();
    let mut missing: Vec<String> = Vec::new();
    let mut skipped: Vec<String> = Vec::new();
    let mut present_sources = 0usize;

    for source in &input.sources {
        match read_text_log(&source.path) {
            Ok(raw) => {
                let original_len = raw.len();
                let redacted = redact_text(&raw, &input.redaction);
                let truncated = redacted.len() > MAX_LOG_BYTES;
                let content = truncate_tail(&redacted, MAX_LOG_BYTES);
                present_sources += 1;
                zip_entries.push((
                    source.entry.to_owned(),
                    content.as_bytes().to_vec(),
                ));
                entries.push(ReportEntry {
                    source: source.name.to_owned(),
                    entry_name: source.entry.to_owned(),
                    content,
                    truncated,
                    original_len,
                });
            }
            Err(true) => skipped.push(source.name.to_owned()),
            Err(false) => missing.push(source.name.to_owned()),
        }
    }

    let info = redact_text(&systeminfo_text(input, &stamp, &missing), &input.redaction);
    let info = truncate_tail(&info, MAX_LOG_BYTES);
    zip_entries.push(("systeminfo.txt".to_owned(), info.as_bytes().to_vec()));
    entries.push(ReportEntry {
        source: "Systeminfo".to_owned(),
        entry_name: "systeminfo.txt".to_owned(),
        content: info.clone(),
        truncated: false,
        original_len: info.len(),
    });

    let mut report = Report {
        zip_name: zip_name.clone(),
        zip: Vec::new(),
        entries,
        missing,
        skipped,
        present_sources,
        launcher_version: input.launcher_version.clone(),
        engine_version: input.engine_version.clone(),
        hd_version: input.hd_version.clone(),
        date_stamp: stamp,
    };
    let meta = redact_text(&report_meta_text(&report), &input.redaction);
    zip_entries.insert(0, ("report.txt".to_owned(), meta.as_bytes().to_vec()));
    report.entries.insert(
        0,
        ReportEntry {
            source: "Report".to_owned(),
            entry_name: "report.txt".to_owned(),
            content: meta.clone(),
            truncated: false,
            original_len: meta.len(),
        },
    );
    report.zip = zip_stored(&zip_entries);
    report
}

fn single_line(value: &str) -> String {
    value
        .replace(['\r', '\n'], " ")
        .trim()
        .to_owned()
}

pub fn issue_body(report: &Report) -> String {
    let missing = if report.missing.is_empty() {
        "keine".to_owned()
    } else {
        report.missing.join(", ")
    };
    ISSUE_BODY_TEMPLATE
        .replace("{launcher_version}", &single_line(&report.launcher_version))
        .replace("{engine_version}", &single_line(&report.engine_version))
        .replace("{hd_version}", &single_line(&report.hd_version))
        .replace("{report_name}", &single_line(&report.zip_name))
        .replace("{missing}", &single_line(&missing))
}

pub fn percent_encode(value: &str) -> String {
    let mut out = String::with_capacity(value.len() * 3);
    for &b in value.as_bytes() {
        match b {
            b'A'..=b'Z' | b'a'..=b'z' | b'0'..=b'9' | b'-' | b'.' | b'_' | b'~' => {
                out.push(b as char)
            }
            _ => {
                let _ = write!(out, "%{b:02X}");
            }
        }
    }
    out
}

/// Baut eine vorausgefuellte GitHub-Issue-URL. Es wird nichts gesendet.
pub fn issue_url(report: &Report, title: &str) -> String {
    let body = issue_body(report);
    format!(
        "https://github.com/{ISSUE_REPO}/issues/new?title={}&body={}",
        percent_encode(title),
        percent_encode(&body)
    )
}


#[cfg(test)]
mod tests {
    use super::*;
    use crate::services::archive::{extract_zip, Limits};
    use std::time::Duration;

    fn temp_dir(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!(
            "comi-hd-report-{tag}-{}",
            std::process::id()
        ));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).expect("temp dir");
        dir
    }

    fn request_with_log(log_path: PathBuf) -> EngineRequest {
        EngineRequest {
            engine: PathBuf::from("engine"),
            game_dir: PathBuf::from("game"),
            config_path: None,
            extra_args: Vec::new(),
            log_path,
            status_path: PathBuf::from("status"),
            lock_path: PathBuf::from("lock"),
        }
    }

    fn input(sources: Vec<LogSource>) -> ReportInput {
        ReportInput {
            sources,
            redaction: Redaction::new("Alice", "/home/Alice"),
            launcher_version: "0.1.0".to_owned(),
            engine_version: "v0.0.75".to_owned(),
            hd_version: "1.0.11".to_owned(),
        }
    }

    fn read_extracted_tree(dir: &Path) -> Vec<(String, Vec<u8>)> {
        let mut found = Vec::new();
        let mut stack = vec![dir.to_path_buf()];
        while let Some(current) = stack.pop() {
            for entry in fs::read_dir(&current).expect("read dir") {
                let entry = entry.expect("dir entry");
                let path = entry.path();
                if path.is_dir() {
                    stack.push(path);
                } else {
                    let rel = path
                        .strip_prefix(dir)
                        .unwrap()
                        .to_string_lossy()
                        .replace('\\', "/");
                    found.push((rel, fs::read(&path).expect("read extracted file")));
                }
            }
        }
        found
    }

    fn extract_and_read(report: &Report, dir: &Path) -> Vec<(String, Vec<u8>)> {
        let dest = dir.join("unzipped");
        extract_zip(&report.zip, &dest, Limits::default()).expect("report zip extracts");
        read_extracted_tree(&dest)
    }

    fn count_case_insensitive(hay: &str, needle: &str) -> usize {
        hay.to_ascii_lowercase()
            .match_indices(&needle.to_ascii_lowercase())
            .count()
    }

    fn percent_decode(value: &str) -> String {
        let bytes = value.as_bytes();
        let mut out = Vec::new();
        let mut i = 0;
        while i < bytes.len() {
            if bytes[i] == b'%' && i + 2 < bytes.len() {
                let hex = std::str::from_utf8(&bytes[i + 1..i + 3]).unwrap();
                out.push(u8::from_str_radix(hex, 16).unwrap());
                i += 3;
            } else {
                out.push(bytes[i]);
                i += 1;
            }
        }
        String::from_utf8(out).expect("percent decoded UTF-8")
    }

    #[test]
    fn redacts_username_home_windows_home_and_unc() {
        let redaction = Redaction::new("Alice", "/home/Alice");
        let raw = "alice ALICE AlIcE /home/Alice/Kiste/COMI\n\
                   C:\\Users\\Alice\\Documents\\COMI\n\
                   c:/users/ALICE/save.dat\n\
                   \\\\server\\share\\comi\\save.dat\n";
        let clean = redact_text(raw, &redaction);
        assert!(clean.contains("<HOME>"), "{clean}");
        assert!(clean.contains("<USER>"), "{clean}");
        assert!(clean.contains("<UNC>"), "{clean}");
        assert_eq!(count_case_insensitive(&clean, "alice"), 0, "{clean}");
        assert_eq!(count_case_insensitive(&clean, "/home/alice"), 0, "{clean}");
        assert_eq!(count_case_insensitive(&clean, "c:\\users\\alice"), 0, "{clean}");
        assert_eq!(count_case_insensitive(&clean, "server"), 0, "{clean}");
        assert_eq!(count_case_insensitive(&clean, "share"), 0, "{clean}");
    }

    #[test]
    fn redacts_common_token_shapes() {
        let redaction = Redaction::new("Alice", "/home/Alice");
        let tokens = [
            "ghp_abcdefghijklmnopqrstuvwx",
            "gho_abcdefghijklmnopqrstuvwx",
            "ghu_abcdefghijklmnopqrstuvwx",
            "ghs_abcdefghijklmnopqrstuvwx",
            "ghr_abcdefghijklmnopqrstuvwx",
            "github_pat_abcdefghijklmnopqrstuvwx_0123",
            "sk-abcdefghijklmnop",
            "sk_ze_abcdefghijklmnop",
            "AKIAABCDEFGHIJKLMNOP",
        ];
        for token in tokens {
            let text = format!("prefix {token} suffix");
            let clean = redact_text(&text, &redaction);
            assert_eq!(clean, "prefix <TOKEN> suffix", "{token} -> {clean}");
        }
        let bearer = "Authorization: Bearer abcdefghijklmnop1234";
        assert_eq!(
            redact_text(bearer, &redaction),
            "Authorization: Bearer <TOKEN>"
        );
        let safe = "task-123 class sk-123 ghp_short github_pat_short AKIA123 \
                    xghp_abcdefghijklmnopqrstuvwx";
        assert_eq!(redact_text(safe, &redaction), safe);
    }

    #[test]
    fn token_in_log_is_redacted_in_zip() {
        let dir = temp_dir("token");
        let launcher = dir.join("launcher.log");
        let token = "ghp_abcdefghijklmnopqrstuvwx0123456789";
        fs::write(
            &launcher,
            format!("Start ok\nAuthorization: Bearer abcdefghijklmnop1234\nToken: {token}\n"),
        )
        .unwrap();
        let req = request_with_log(dir.join("engine.log"));
        let sources = log_sources(
            &req,
            launcher,
            dir.join("pipeline.log"),
            dir.join("hd_state.log"),
        );
        let report = build_report_at(&input(sources), UNIX_EPOCH);
        let extracted = extract_and_read(&report, &dir);
        let all: String = extracted
            .iter()
            .map(|(_, bytes)| String::from_utf8_lossy(bytes).into_owned())
            .collect::<Vec<_>>()
            .join("\n");
        assert!(all.contains("<TOKEN>"), "{all}");
        assert!(!all.contains(token), "{all}");
        assert!(!all.contains("abcdefghijklmnop1234"), "{all}");
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn report_zip_redacts_fixture_logs_end_to_end() {
        let dir = temp_dir("redaction");
        let launcher = dir.join("launcher.log");
        let pipeline = dir.join("pipeline.log");
        let hd_state = dir.join("hd_state.log");
        let engine = dir.join("engine.log");
        let home = "/home/Alice";
        let unc = r"\\server\share\comi\save.dat";
        fs::write(
            &launcher,
            format!("alice startet {home}/Kiste/COMI\nALICE nutzt {home}\n"),
        )
        .unwrap();
        fs::write(
            &pipeline,
            format!("Pfad C:\\Users\\Alice\\Dokumente\nALICE schreibt Pfad C:\\Users\\Alice\\out\n"),
        )
        .unwrap();
        fs::write(
            &hd_state,
            format!("AlIcE liest {home}/hd_state.log\nQuelle {unc}\n"),
        )
        .unwrap();
        fs::write(&engine, format!("Engine-Log von alice aus {home}/engine.log\n")).unwrap();

        let req = request_with_log(engine.clone());
        let sources = log_sources(&req, launcher.clone(), pipeline.clone(), hd_state.clone());
        let report = build_report_at(&input(sources), UNIX_EPOCH);
        assert_eq!(report.present_sources, 4);
        assert!(report.missing.is_empty(), "{:?}", report.missing);

        let extracted = extract_and_read(&report, &dir);
        let content: Vec<String> = extracted
            .iter()
            .map(|(_, bytes)| String::from_utf8_lossy(bytes).into_owned())
            .collect();
        let all = content.join("\n");
        assert!(all.contains("<HOME>"), "{all}");
        assert!(all.contains("<USER>"), "{all}");
        assert!(all.contains("<UNC>"), "{all}");
        let hits = count_case_insensitive(&all, "alice")
            + count_case_insensitive(&all, home)
            + count_case_insensitive(&all, "c:\\users\\alice")
            + count_case_insensitive(&all, "server\\share")
            + count_case_insensitive(&all, "server")
            + count_case_insensitive(&all, "share");
        assert_eq!(hits, 0, "original strings leaked: {all}");
        assert!(extracted.iter().any(|(name, _)| name == "logs/engine.log"));
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn missing_sources_do_not_block_and_are_listed() {
        let dir = temp_dir("empty");
        let req = request_with_log(dir.join("engine.log"));
        let sources = log_sources(
            &req,
            dir.join("launcher.log"),
            dir.join("pipeline.log"),
            dir.join("hd_state.log"),
        );
        let report = build_report_at(&input(sources), UNIX_EPOCH);
        assert_eq!(report.present_sources, 0);
        assert_eq!(
            report.missing,
            vec![
                "Launcher-Log".to_owned(),
                "Pipeline-Log".to_owned(),
                "hd_state.log".to_owned(),
                "Engine-Log".to_owned()
            ]
        );
        let extracted = extract_and_read(&report, &dir);
        let meta = extracted
            .iter()
            .find(|(name, _)| name == "report.txt")
            .map(|(_, bytes)| String::from_utf8_lossy(bytes).into_owned())
            .expect("report.txt");
        for name in &report.missing {
            assert!(meta.contains(name), "report.txt missing {name}: {meta}");
        }
        assert!(extracted.iter().any(|(name, _)| name == "systeminfo.txt"));
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn oversized_log_truncates_tail_and_zip_stays_under_limit() {
        let dir = temp_dir("limit");
        let launcher = dir.join("launcher.log");
        let mut text = String::from("ERSTE-ZEILE-DIE-WEGFAELLT\n");
        for i in 0..5000 {
            text.push_str(&format!("mittlere-zeile-{i:04} mit etwas text\n"));
        }
        text.push_str("LETZTE-ZEILE-BLEIBT\n");
        assert!(text.len() > MAX_LOG_BYTES);
        fs::write(&launcher, &text).unwrap();
        let req = request_with_log(dir.join("engine.log"));
        let sources = log_sources(
            &req,
            launcher,
            dir.join("pipeline.log"),
            dir.join("hd_state.log"),
        );
        let report = build_report_at(&input(sources), UNIX_EPOCH);
        let entry = report
            .entries
            .iter()
            .find(|entry| entry.source == "Launcher-Log")
            .expect("launcher entry");
        assert!(entry.truncated);
        assert!(entry.content.len() <= MAX_LOG_BYTES);
        assert!(entry.content.len() < text.len());
        assert!(!entry.content.contains("ERSTE-ZEILE-DIE-WEGFAELLT"), "{}", entry.content);
        assert!(entry.content.contains("LETZTE-ZEILE-BLEIBT"), "{}", entry.content);
        assert!(
            report.zip.len() < MAX_REPORT_BYTES,
            "zip {} >= limit {}",
            report.zip.len(),
            MAX_REPORT_BYTES
        );
        let extracted = extract_and_read(&report, &dir);
        let packed = extracted
            .iter()
            .find(|(name, _)| name == "logs/launcher.log")
            .map(|(_, bytes)| String::from_utf8_lossy(bytes).into_owned())
            .expect("launcher entry in zip");
        assert!(!packed.contains("ERSTE-ZEILE-DIE-WEGFAELLT"));
        assert!(packed.contains("LETZTE-ZEILE-BLEIBT"));
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn binary_source_is_skipped_and_not_packed() {
        let dir = temp_dir("binary");
        let launcher = dir.join("launcher.log");
        let pipeline = dir.join("pipeline.log");
        fs::write(&launcher, b"PNG\0binary-data").unwrap();
        fs::write(&pipeline, "Pipeline ok\n").unwrap();
        let req = request_with_log(dir.join("engine.log"));
        let sources = log_sources(
            &req,
            launcher,
            pipeline,
            dir.join("hd_state.log"),
        );
        let report = build_report_at(&input(sources), UNIX_EPOCH);
        assert!(report.skipped.contains(&"Launcher-Log".to_owned()));
        assert_eq!(report.present_sources, 1);
        let extracted = extract_and_read(&report, &dir);
        assert!(!extracted.iter().any(|(name, _)| name == "logs/launcher.log"));
        assert!(extracted.iter().any(|(name, _)| name == "logs/pipeline.log"));
        let names: Vec<&str> = extracted.iter().map(|(name, _)| name.as_str()).collect();
        assert!(names.iter().all(|name| {
            matches!(*name, "report.txt" | "systeminfo.txt" | "logs/pipeline.log")
        }), "{names:?}");
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn date_stamp_and_zip_name_carry_the_date() {
        assert_eq!(date_stamp(UNIX_EPOCH), "19700101");
        let day = UNIX_EPOCH + Duration::from_secs(86_400);
        assert_eq!(date_stamp(day), "19700102");
        let report = build_report_at(&input(Vec::new()), UNIX_EPOCH);
        assert_eq!(report.date_stamp, "19700101");
        assert_eq!(report.zip_name, "comi-hd-report-19700101.zip");
        assert!(!report.zip.is_empty());
    }

    #[test]
    fn issue_url_percent_encodes_and_roundtrips() {
        let report = build_report_at(&input(Vec::new()), UNIX_EPOCH);
        let title = "Fehler bei Grüßen\nZeile 2 & mehr";
        let url = issue_url(&report, title);
        assert!(
            url.starts_with("https://github.com/harrytyp/comiupscale/issues/new?"),
            "{url}"
        );
        assert!(url.contains("%20"), "{url}");
        assert!(url.contains("%0A"), "{url}");
        assert!(url.contains("%C3%BC"), "{url}");
        let query = url.split_once('?').unwrap().1;
        let mut parts = query.split('&');
        let title_enc = parts.next().unwrap().strip_prefix("title=").unwrap();
        let body_enc = parts.next().unwrap().strip_prefix("body=").unwrap();
        assert_eq!(percent_decode(title_enc), title);
        let body = issue_body(&report);
        assert_eq!(percent_decode(body_enc), body);
        assert!(body.contains("comi-hd-report-19700101.zip"), "{body}");
        assert_eq!(
            body.lines().count(),
            ISSUE_BODY_TEMPLATE.lines().count()
        );
    }

    #[test]
    fn issue_body_keeps_template_line_count_with_newline_values() {
        let mut report = build_report_at(&input(Vec::new()), UNIX_EPOCH);
        report.engine_version = "v0.0.75\nExtra".to_owned();
        report.hd_version = "1.0.11\r\nPatch".to_owned();
        let body = issue_body(&report);
        assert_eq!(body.lines().count(), ISSUE_BODY_TEMPLATE.lines().count());
        assert_eq!(body.matches('\n').count(), ISSUE_BODY_TEMPLATE.matches('\n').count());
        assert!(body.contains("v0.0.75 Extra"), "{body}");
        assert!(body.contains("1.0.11  Patch"), "{body}");
    }

    #[test]
    fn log_sources_read_engine_log_path_from_request() {
        let engine_log = PathBuf::from("/tmp/eigener-engine-pfad.log");
        let req = request_with_log(engine_log.clone());
        let sources = log_sources(&req, "/tmp/l.log", "/tmp/p.log", "/tmp/h.log");
        assert_eq!(sources.len(), 4);
        assert_eq!(
            sources.iter().map(|s| s.name).collect::<Vec<_>>(),
            vec!["Launcher-Log", "Pipeline-Log", "hd_state.log", "Engine-Log"]
        );
        let engine = sources
            .iter()
            .find(|s| s.name == "Engine-Log")
            .expect("engine source");
        assert_eq!(engine.path, engine_log);
        assert!(sources.iter().all(|s| s.optional));
        let mut entries: Vec<&str> = sources.iter().map(|s| s.entry).collect();
        entries.sort_unstable();
        entries.dedup();
        assert_eq!(entries.len(), 4);
    }

    #[test]
    fn zip_stored_extracts_with_archive() {
        let dir = temp_dir("zip");
        let zip = zip_stored(&[
            ("report.txt".to_owned(), b"Bericht mit Umlaut \xc3\xbc".to_vec()),
            ("logs/a.log".to_owned(), b"zeile 1\nzeile 2\n".to_vec()),
        ]);
        let dest = dir.join("out");
        let names = extract_zip(&zip, &dest, Limits::default()).unwrap();
        assert_eq!(names.len(), 2);
        assert_eq!(
            fs::read(dest.join("report.txt")).unwrap(),
            "Bericht mit Umlaut ü".as_bytes()
        );
        assert_eq!(
            fs::read(dest.join("logs/a.log")).unwrap(),
            b"zeile 1\nzeile 2\n"
        );
        let _ = fs::remove_dir_all(&dir);
    }
}
